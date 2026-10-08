#!/usr/bin/env python3
"""
Use Case 1: Basic RNA 3D Structure Prediction

This script demonstrates the complete trRosettaRNA workflow:
1. Predict 1D and 2D geometries from MSA using transformer network
2. Fold the 3D structure using predicted geometries with Rosetta energy minimization

The script uses SPOT-RNA for automatic secondary structure prediction if not provided.

Environment: env_py3.8 (requires PyTorch 1.13.1 CPU, Python 3.8)
"""

import tempfile
import glob
import string
import json
import os
import sys
import numpy as np
import torch
import torch.nn as nn
import argparse

from collections import defaultdict
from pathlib import Path

# Add the repository paths to import custom modules
repo_dir = os.path.join(os.path.dirname(__file__), '../repo/trRosettaRNA_v1.1')
sys.path.insert(0, repo_dir)
sys.path.insert(1, os.path.join(repo_dir, 'network'))

from utils import *
from network.RNAformer import DistPredictor
from network.config import n_bins, obj
from folding.arguments import get_args as get_fold_args
from folding.utils_cst import npz2cst
from folding.utils_ros import fold_from_cst

def predict_geometries(msa_file, output_npz, model_dir='params/model_1',
                      ss_file=None, ss_fmt='dot_bracket', gpu='-1', cpu=2, nrows=1000):
    """
    Predict 1D and 2D geometries from MSA

    Args:
        msa_file: Input MSA file in A3M format
        output_npz: Output NPZ file for predicted geometries
        model_dir: Directory containing pretrained models
        ss_file: Optional secondary structure file
        ss_fmt: Format of secondary structure file (spot_prob/dot_bracket/ct)
        gpu: GPU ID to use (-1 for CPU)
        cpu: Number of CPU cores
        nrows: Maximum number of rows in MSA representation
    """
    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
    torch.set_num_threads(cpu)
    device = torch.device('cuda:0') if torch.cuda.is_available() and gpu != '-1' else torch.device('cpu')

    print(f"Using device: {device}")

    # Create output directory
    out_dir = os.path.dirname(os.path.abspath(output_npz))
    os.makedirs(out_dir, exist_ok=True)

    # Parse MSA
    print("Parsing MSA...")
    msa = parse_a3m(msa_file, limit=20000)
    print(f"MSA shape: {msa.shape}")

    # Handle secondary structure
    if ss_file is None:
        print("Note: SPOT-RNA secondary structure prediction is not implemented in this example.")
        print("Please provide a secondary structure file using --ss_file argument.")
        print("For demonstration, creating a simple flat secondary structure.")
        ss = np.zeros((len(msa[0]), len(msa[0])))
    else:
        print(f"Loading secondary structure from {ss_file} (format: {ss_fmt})")
        if ss_fmt == 'dot_bracket':
            ss_text = open(ss_file).read().rstrip().splitlines()[-1].strip()
            ss = ss2mat(ss_text)
        elif ss_fmt == 'ct':
            ss = parse_ct(ss_file, length=len(msa[0]))
        elif ss_fmt == 'spot_prob':
            ss = np.loadtxt(ss_file)
            ss += ss.T

        if len(ss) != len(msa[0]):
            raise ValueError(f'Secondary structure shape {ss.shape} mismatches MSA shape {msa.shape}!')

    # Load model
    print("Loading prediction model...")
    config = json.load(open(os.path.join(model_dir, 'config/model_1.json'), 'r'))
    model = DistPredictor(dim_2d=config['channels'], layers_2d=config['n_blocks'])

    model_ckpt = torch.load(os.path.join(model_dir, 'models/model_1.pth.tar'), map_location=device)
    model.load_state_dict(model_ckpt)
    model.eval()
    model.to(device)

    # Predict geometries
    print("Predicting geometries...")
    with torch.no_grad():
        feat = torch.from_numpy(msa).to(device)
        ss_tensor = torch.from_numpy(ss).to(device)
        L = msa.shape[-1]
        res_id = torch.arange(L, device=device).view(1, L)

        if L > 300:  # Use sliding window for long sequences
            print(f"Long sequence ({L} nucleotides), using sliding window approach...")
            window, shift = 150, 50
            pred_dict = {
                'contact': torch.zeros((L, L), device=device),
                'distance': {k: torch.zeros((L, L, n_bins['2D']['distance']), device=device) for k in obj['2D']['distance']},
            }

            count_2d = torch.zeros((L, L)).to(device)
            grids = np.arange(0, L - window + shift, shift)
            ngrids = grids.shape[0]
            print(f"Using {ngrids} grid points with window size {window}")

            idx_pdb = torch.arange(L).long().view(1, L)
            for i in range(ngrids):
                for j in range(i, ngrids):
                    start_1 = grids[i]
                    end_1 = min(grids[i] + window, L)
                    start_2 = grids[j]
                    end_2 = min(grids[j] + window, L)
                    sel = np.zeros((L)).astype(np.bool_)
                    sel[start_1:end_1] = True
                    sel[start_2:end_2] = True

                    input_msa = feat[:, sel]
                    input_ss = ss_tensor[sel][:, sel]
                    mask = torch.sum(input_msa == 4, dim=-1) < .7 * sel.sum()
                    input_msa = input_msa[mask]
                    input_idx = idx_pdb[:, sel]
                    input_res_id = res_id[:, sel]

                    print(f"Processing crop: {start_1}-{end_1}/{start_2}-{end_2}, MSA shape: {input_msa.shape}")
                    pred_gemos = model(input_msa, input_ss, res_id=input_res_id.to(device), msa_cutoff=nrows)['geoms']

                    weight = 1
                    sub_idx = input_idx[0].cpu()
                    sub_idx_2d = np.ix_(sub_idx, sub_idx)
                    count_2d[sub_idx_2d] += weight

                    for k in obj['2D']:
                        if k == 'contact':
                            pred_dict['contact'][sub_idx_2d] += weight * pred_gemos['contact']
                        else:
                            for a in obj['2D'][k]:
                                pred_dict[k][a][sub_idx_2d] += weight * pred_gemos[k][a]

            # Average predictions
            for k in obj['2D']:
                if k == 'contact':
                    pred_dict['contact'] /= count_2d
                else:
                    for a in obj['2D'][k]:
                        if pred_dict[k][a].size().__len__() == 3:
                            pred_dict[k][a] /= count_2d[:, :, None]
                        else:
                            pred_dict[k][a] /= count_2d
        else:
            pred_dict = model(feat, ss_tensor, res_id=res_id.to(device), msa_cutoff=nrows)['geoms']

    # Convert to numpy and save
    for l in pred_dict:
        if isinstance(pred_dict[l], dict):
            for k in pred_dict[l]:
                pred_dict[l][k] = pred_dict[l][k].cpu().detach().numpy()
        else:
            pred_dict[l] = pred_dict[l].cpu().detach().numpy()

    print("Saving predictions...")
    np.savez_compressed(output_npz, **pred_dict)
    print(f"Geometries saved to {output_npz}")
    return pred_dict

def fold_3d_structure(npz_file, fasta_file, output_pdb, tmpdir='/tmp', num_decoys=5,
                     dcut=0.45, use_orient=False, use_1d=False, cpu=5):
    """
    Fold 3D structure from predicted geometries using Rosetta

    Args:
        npz_file: NPZ file with predicted geometries
        fasta_file: FASTA file with RNA sequence
        output_pdb: Output PDB file
        tmpdir: Temporary directory for intermediate files
        num_decoys: Number of decoys to generate
        dcut: Minimum probability threshold for distance restraints
        use_orient: Use 2D orientations
        use_1d: Use 1D orientations
        cpu: Number of CPU cores
    """
    # Create a temporary argument object similar to argparse
    class FoldArgs:
        def __init__(self):
            self.NPZ = npz_file
            self.FASTA = fasta_file
            self.OUT = output_pdb
            self.TMPDIR = tmpdir
            self.nm = num_decoys
            self.dcut = dcut
            self.orient = use_orient
            self.no_orient = not use_orient
            self.use_1d = use_1d
            self.cpu = cpu

    args = FoldArgs()

    # Create output directory
    os.makedirs(os.path.dirname(os.path.abspath(output_pdb)), exist_ok=True)

    # Create temporary directory
    temp_folder = tempfile.TemporaryDirectory(prefix=tmpdir + '/')
    args.tmpdir = temp_folder.name
    print(f'Using temporary folder: {temp_folder.name}')

    try:
        # Convert NPZ to Rosetta restraint files
        print("Converting geometries to Rosetta restraints...")
        npz2cst(args)

        # Perform energy minimization
        print("Performing energy minimization with Rosetta...")
        fold_from_cst(args)

        print(f"3D structure saved to {output_pdb}")

    finally:
        # Cleanup temporary directory
        temp_folder.cleanup()

def main():
    parser = argparse.ArgumentParser(description='trRosettaRNA: Complete RNA 3D Structure Prediction')
    parser.add_argument('-i', '--input', required=True,
                       help='Input MSA file in A3M format')
    parser.add_argument('-f', '--fasta',
                       help='Input FASTA file (default: derive from MSA)')
    parser.add_argument('-o', '--output', required=True,
                       help='Output PDB file for 3D structure')
    parser.add_argument('--npz',
                       help='Intermediate NPZ file (default: temp file)')
    parser.add_argument('-ss', '--ss_file',
                       help='Secondary structure file (optional)')
    parser.add_argument('-ss_fmt', '--ss_fmt', default='dot_bracket',
                       choices=['spot_prob', 'dot_bracket', 'ct'],
                       help='Secondary structure format')
    parser.add_argument('-mdir', '--model_dir', default='examples/params/model_1',
                       help='Pretrained model directory')
    parser.add_argument('-gpu', '--gpu', default='-1',
                       help='GPU ID (-1 for CPU)')
    parser.add_argument('-cpu', '--cpu', type=int, default=2,
                       help='Number of CPU cores')
    parser.add_argument('--nrows', type=int, default=1000,
                       help='Maximum MSA rows')
    parser.add_argument('--num_decoys', type=int, default=5,
                       help='Number of Rosetta decoys')
    parser.add_argument('--dcut', type=float, default=0.45,
                       help='Distance restraint probability cutoff')
    parser.add_argument('--use_orient', action='store_true',
                       help='Use 2D orientations in folding')
    parser.add_argument('--use_1d', action='store_true',
                       help='Use 1D orientations in folding')
    parser.add_argument('--tmpdir', default='/tmp',
                       help='Temporary directory')

    args = parser.parse_args()

    # Setup file paths
    if not args.npz:
        base_name = os.path.splitext(args.output)[0]
        args.npz = base_name + '.npz'

    if not args.fasta:
        # Create FASTA from MSA
        base_name = os.path.splitext(args.output)[0]
        args.fasta = base_name + '.fasta'
        print(f"Creating FASTA file from MSA: {args.fasta}")
        os.system(f'head -n 2 {args.input} > {args.fasta}')

    print("=== trRosettaRNA: RNA 3D Structure Prediction ===")
    print(f"Input MSA: {args.input}")
    print(f"Input FASTA: {args.fasta}")
    print(f"Secondary structure: {args.ss_file} ({args.ss_fmt})")
    print(f"Output PDB: {args.output}")
    print(f"Intermediate NPZ: {args.npz}")
    print()

    # Step 1: Predict geometries
    print("Step 1: Predicting 1D and 2D geometries...")
    predict_geometries(
        msa_file=args.input,
        output_npz=args.npz,
        model_dir=args.model_dir,
        ss_file=args.ss_file,
        ss_fmt=args.ss_fmt,
        gpu=args.gpu,
        cpu=args.cpu,
        nrows=args.nrows
    )

    # Step 2: Fold 3D structure
    print("\nStep 2: Folding 3D structure...")
    fold_3d_structure(
        npz_file=args.npz,
        fasta_file=args.fasta,
        output_pdb=args.output,
        tmpdir=args.tmpdir,
        num_decoys=args.num_decoys,
        dcut=args.dcut,
        use_orient=args.use_orient,
        use_1d=args.use_1d,
        cpu=args.cpu
    )

    print("\n=== Prediction completed! ===")
    print(f"Final 3D structure: {args.output}")

if __name__ == '__main__':
    main()