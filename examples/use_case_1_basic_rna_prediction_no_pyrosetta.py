#!/usr/bin/env python3
"""
Use Case 1: Basic RNA 3D Structure Prediction (Geometry Prediction Only)

This script demonstrates the first part of the trRosettaRNA workflow:
1. Predict 1D and 2D geometries from MSA using transformer network

NOTE: This version does NOT include the folding step as it requires PyRosetta
which needs academic licensing. The output is the predicted geometries
that would be used for 3D folding.

Environment: env_py3.8 (requires PyTorch 1.13.1 CPU, Python 3.8)
"""

import os
import sys
import json
import numpy as np
import torch
import argparse
from pathlib import Path

# Add the repository paths to import custom modules
repo_dir = os.path.join(os.path.dirname(__file__), '../repo/trRosettaRNA_v1.1')
sys.path.insert(0, repo_dir)
sys.path.insert(1, os.path.join(repo_dir, 'network'))

from utils import *
from network.RNAformer import DistPredictor
from network.config import n_bins, obj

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
        nrows: Maximum number of MSA sequences to use
    """

    # Setup device and threading
    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
    torch.set_num_threads(cpu)
    device = torch.device('cuda:0') if torch.cuda.is_available() and gpu != '-1' else torch.device('cpu')

    print(f"Device: {device}")
    print(f"Model directory: {model_dir}")

    # Parse MSA
    print("Loading MSA...")
    msa = parse_a3m(msa_file, limit=nrows)
    print(f"MSA shape: {msa.shape} (sequences: {msa.shape[0]}, length: {msa.shape[1]})")

    # Parse secondary structure if provided
    ss_mat = None
    if ss_file is not None:
        print(f"Loading secondary structure from {ss_file} (format: {ss_fmt})...")

        if ss_fmt == 'dot_bracket':
            with open(ss_file, 'r') as f:
                lines = f.read().strip().split('\n')
                structure_line = None
                for line in lines:
                    if line.startswith(('(', ')', '.', '<', '>', '[')):
                        structure_line = line.strip()
                        break
                if structure_line is None:
                    # Look for any line with structure symbols
                    for line in lines:
                        if any(c in line for c in '().<>[]'):
                            structure_line = line.strip()
                            break

            if structure_line:
                print(f"Dot-bracket structure: {structure_line}")
                ss_mat = ss2mat(structure_line)
                print(f"Secondary structure matrix shape: {ss_mat.shape}")
            else:
                print("No valid dot-bracket structure found in file")

        elif ss_fmt == 'ct':
            ss_mat = parse_ct(ss_file, length=msa.shape[1])
            print(f"CT secondary structure loaded, shape: {ss_mat.shape}")

        elif ss_fmt == 'spot_prob':
            ss_mat = np.load(ss_file)
            print(f"SPOT probability matrix loaded, shape: {ss_mat.shape}")

    # Load model
    print("Loading trRosettaRNA model...")
    config_file = os.path.join(model_dir, "config", "model_1.json")
    model_file = os.path.join(model_dir, "models", "model_1.pth.tar")

    with open(config_file, 'r') as f:
        config = json.load(f)

    # Create model with correct parameter names
    model = DistPredictor(dim_2d=config['channels'], layers_2d=config['n_blocks'])
    model.load_state_dict(torch.load(model_file, map_location=device))
    model = model.eval().to(device)

    # Prepare input tensors
    print("Preparing input tensors...")
    L = msa.shape[1]

    # MSA tensor
    feat = torch.from_numpy(msa).to(device)

    # Secondary structure tensor
    if ss_mat is not None:
        ss_tensor = torch.from_numpy(ss_mat.astype(np.float32)).to(device)
    else:
        # Create dummy secondary structure tensor
        ss_tensor = torch.zeros(L, L, dtype=torch.float, device=device)

    # Residue ID tensor
    res_id = torch.arange(L, device=device).view(1, L)

    # Run prediction
    print("Predicting geometries...")
    with torch.no_grad():
        pred = model(feat, ss_tensor, res_id=res_id.to(device), msa_cutoff=nrows)['geoms']

    # Convert predictions to numpy and save
    print("Converting predictions to numpy arrays...")
    pred_dict = {}

    for key in pred:
        if isinstance(pred[key], dict):
            pred_dict[key] = {}
            for subkey in pred[key]:
                if isinstance(pred[key][subkey], torch.Tensor):
                    pred_dict[key][subkey] = pred[key][subkey].cpu().detach().numpy()
                else:
                    pred_dict[key][subkey] = pred[key][subkey]
        else:
            if isinstance(pred[key], torch.Tensor):
                pred_dict[key] = pred[key].cpu().detach().numpy()
            else:
                pred_dict[key] = pred[key]

    print(f"Saving predictions to {output_npz}...")
    np.savez_compressed(output_npz, **pred_dict)

    # Print summary
    print("\n=== Prediction Summary ===")
    if 'contact' in pred_dict:
        contact_map = pred_dict['contact']
        if len(contact_map.shape) == 3:
            contact_map = contact_map[0]  # Remove batch dimension
        print(f"Contact map shape: {contact_map.shape}")
        print(f"Contact probability range: {contact_map.min():.4f} - {contact_map.max():.4f}")

        # Count significant contacts
        significant = contact_map > 0.5
        total_pairs = contact_map.shape[0] * (contact_map.shape[0] - 1) / 2
        num_significant = np.sum(np.triu(significant, k=1))
        print(f"Significant contacts (>0.5): {num_significant}/{total_pairs} ({100*num_significant/total_pairs:.1f}%)")

    if 'distance' in pred_dict:
        print(f"Distance predictions available for: {list(pred_dict['distance'].keys())}")

    print("\nNOTE: This output contains predicted geometries that would normally")
    print("be used for 3D folding with PyRosetta. The folding step was skipped")
    print("as PyRosetta requires academic licensing.")

    return pred_dict

def main():
    parser = argparse.ArgumentParser(description='Basic RNA 3D Structure Prediction (Geometry Only)')
    parser.add_argument('-i', '--input', required=True,
                       help='Input MSA file in A3M format')
    parser.add_argument('-f', '--fasta',
                       help='RNA sequence in FASTA format (optional)')
    parser.add_argument('-ss', '--ss_file',
                       help='Secondary structure file (optional)')
    parser.add_argument('-ss_fmt', '--ss_fmt', default='dot_bracket',
                       choices=['dot_bracket', 'ct', 'spot_prob'],
                       help='Secondary structure format')
    parser.add_argument('-o', '--output', required=True,
                       help='Output NPZ file for geometries')
    parser.add_argument('-mdir', '--model_dir', default='examples/params/model_1',
                       help='Pretrained model directory')
    parser.add_argument('-gpu', '--gpu', default='-1',
                       help='GPU ID (-1 for CPU)')
    parser.add_argument('-cpu', '--cpu', type=int, default=2,
                       help='Number of CPU cores')
    parser.add_argument('--nrows', type=int, default=1000,
                       help='Maximum MSA rows')

    args = parser.parse_args()

    print("=== Basic RNA Structure Prediction (Geometry Prediction) ===")
    print(f"Input MSA: {args.input}")
    if args.ss_file:
        print(f"Secondary structure: {args.ss_file} (format: {args.ss_fmt})")
    print(f"Output geometries: {args.output}")
    print(f"Model directory: {args.model_dir}")
    print()

    # Run prediction
    predictions = predict_geometries(
        msa_file=args.input,
        output_npz=args.output,
        model_dir=args.model_dir,
        ss_file=args.ss_file,
        ss_fmt=args.ss_fmt,
        gpu=args.gpu,
        cpu=args.cpu,
        nrows=args.nrows
    )

    print("\n=== Prediction completed! ===")
    print(f"Geometries saved to: {args.output}")

if __name__ == '__main__':
    main()