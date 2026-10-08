#!/usr/bin/env python3
"""
Use Case 3: RNA Structure Modeling with Different Secondary Structure Formats

This script demonstrates how to work with different secondary structure formats
(CT, dot-bracket, SPOT-RNA probability) and perform 3D structure modeling.
It includes utilities for format conversion and structure validation.

Environment: env_py3.8 (requires PyTorch 1.13.1 CPU, Python 3.8)
"""

import os
import sys
import json
import tempfile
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
from folding.arguments import get_args as get_fold_args
from folding.utils_cst import npz2cst
from folding.utils_ros import fold_from_cst

def parse_secondary_structure(ss_file, ss_format, sequence_length):
    """
    Parse secondary structure from different formats

    Args:
        ss_file: Path to secondary structure file
        ss_format: Format (dot_bracket, ct, spot_prob)
        sequence_length: Expected sequence length for validation

    Returns:
        numpy.ndarray: Secondary structure matrix (symmetric)
    """
    print(f"Parsing secondary structure: {ss_file} (format: {ss_format})")

    if ss_format == 'dot_bracket':
        with open(ss_file, 'r') as f:
            content = f.read().strip()
            lines = content.split('\n')

        # Find structure line
        structure = None
        for line in lines:
            line = line.strip()
            if line and line[0] in '().[]<>{}':
                structure = line
                break

        if not structure:
            # Last line might be structure
            structure = lines[-1].strip()

        if not structure:
            raise ValueError("Could not find dot-bracket structure in file")

        print(f"Dot-bracket notation: {structure}")
        ss_matrix = ss2mat(structure)

    elif ss_format == 'ct':
        print("Parsing CT format...")
        ss_matrix = parse_ct(ss_file, length=sequence_length)

    elif ss_format == 'spot_prob':
        print("Loading SPOT-RNA probability matrix...")
        ss_matrix = np.loadtxt(ss_file)
        # Ensure symmetry
        if not np.allclose(ss_matrix, ss_matrix.T):
            print("Making probability matrix symmetric...")
            ss_matrix = (ss_matrix + ss_matrix.T) / 2

    else:
        raise ValueError(f"Unsupported format: {ss_format}")

    print(f"Secondary structure matrix shape: {ss_matrix.shape}")

    # Validate dimensions
    if ss_matrix.shape[0] != sequence_length:
        raise ValueError(f"Structure length {ss_matrix.shape[0]} != sequence length {sequence_length}")

    return ss_matrix

def convert_structure_format(input_file, input_format, output_file, output_format, sequence=None):
    """
    Convert between secondary structure formats

    Args:
        input_file: Input structure file
        input_format: Input format (dot_bracket, ct, spot_prob)
        output_file: Output structure file
        output_format: Output format (dot_bracket, ct, spot_prob)
        sequence: RNA sequence (needed for some conversions)
    """
    print(f"Converting {input_format} -> {output_format}")

    # Parse input
    if sequence:
        seq_length = len(sequence)
    else:
        # Try to determine length from input
        if input_format == 'spot_prob':
            ss_matrix = np.loadtxt(input_file)
            seq_length = ss_matrix.shape[0]
        else:
            raise ValueError("Sequence required for this conversion")

    ss_matrix = parse_secondary_structure(input_file, input_format, seq_length)

    # Convert to output format
    if output_format == 'dot_bracket':
        # Convert matrix to dot-bracket notation
        dot_bracket = mat2ss(ss_matrix)
        with open(output_file, 'w') as f:
            if sequence:
                f.write(f">{os.path.basename(input_file)}\n")
                f.write(f"{sequence}\n")
            f.write(dot_bracket + '\n')
        print(f"Saved dot-bracket notation to {output_file}")

    elif output_format == 'spot_prob':
        # Save as probability matrix
        np.savetxt(output_file, ss_matrix, fmt='%.6f')
        print(f"Saved probability matrix to {output_file}")

    elif output_format == 'ct':
        # Convert to CT format
        if not sequence:
            raise ValueError("Sequence required for CT format conversion")
        write_ct(ss_matrix, sequence, output_file)
        print(f"Saved CT format to {output_file}")

def analyze_secondary_structure(ss_matrix, sequence=None):
    """
    Analyze secondary structure properties

    Args:
        ss_matrix: Secondary structure matrix
        sequence: RNA sequence (optional)

    Returns:
        dict: Analysis results
    """
    results = {}

    # Basic statistics
    results['length'] = ss_matrix.shape[0]
    results['total_pairs'] = np.sum(ss_matrix > 0.5) // 2  # Divide by 2 for symmetry

    # Identify stems and loops
    pairs = []
    for i in range(ss_matrix.shape[0]):
        for j in range(i + 1, ss_matrix.shape[1]):
            if ss_matrix[i, j] > 0.5:
                pairs.append((i, j))

    results['base_pairs'] = pairs
    results['pairing_probability_mean'] = np.mean(ss_matrix)
    results['pairing_probability_std'] = np.std(ss_matrix)

    # Stem analysis
    stems = []
    if pairs:
        current_stem = [pairs[0]]
        for pair in pairs[1:]:
            last_pair = current_stem[-1]
            if (pair[0] == last_pair[0] + 1 and pair[1] == last_pair[1] - 1):
                current_stem.append(pair)
            else:
                if len(current_stem) > 1:
                    stems.append(current_stem)
                current_stem = [pair]
        if len(current_stem) > 1:
            stems.append(current_stem)

    results['num_stems'] = len(stems)
    results['stem_lengths'] = [len(stem) for stem in stems]

    return results

def predict_and_fold(msa_file, ss_file, ss_format, output_pdb,
                    model_dir='params/model_1', gpu='-1', cpu=2,
                    nrows=1000, num_decoys=5, dcut=0.45):
    """
    Complete workflow: predict geometries and fold structure

    Args:
        msa_file: Input MSA file
        ss_file: Secondary structure file
        ss_format: Structure format
        output_pdb: Output PDB file
        model_dir: Model directory
        gpu: GPU ID
        cpu: CPU cores
        nrows: Max MSA rows
        num_decoys: Number of decoys
        dcut: Distance cutoff
    """
    # Setup
    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
    torch.set_num_threads(cpu)
    device = torch.device('cuda:0') if torch.cuda.is_available() and gpu != '-1' else torch.device('cpu')

    print("=== Step 1: Loading and Processing Input ===")

    # Parse MSA
    msa = parse_a3m(msa_file, limit=20000)
    print(f"MSA shape: {msa.shape}")

    # Parse secondary structure
    ss_matrix = parse_secondary_structure(ss_file, ss_format, msa.shape[1])

    # Analyze structure
    print("\n=== Secondary Structure Analysis ===")
    analysis = analyze_secondary_structure(ss_matrix)
    for key, value in analysis.items():
        print(f"{key}: {value}")

    print("\n=== Step 2: Loading Model ===")

    # Load model
    config_path = os.path.join(model_dir, 'config/model_1.json')
    model_path = os.path.join(model_dir, 'models/model_1.pth.tar')

    config = json.load(open(config_path, 'r'))
    model = DistPredictor(dim_2d=config['channels'], layers_2d=config['n_blocks'])

    model_ckpt = torch.load(model_path, map_location=device)
    model.load_state_dict(model_ckpt)
    model.eval()
    model.to(device)

    print("\n=== Step 3: Predicting Geometries ===")

    # Predict geometries
    with torch.no_grad():
        feat = torch.from_numpy(msa).to(device)
        ss_tensor = torch.from_numpy(ss_matrix.astype(np.float32)).to(device)
        L = msa.shape[-1]
        res_id = torch.arange(L, device=device).view(1, L)

        pred_dict = model(feat, ss_tensor, res_id=res_id.to(device), msa_cutoff=nrows)['geoms']

    # Convert to numpy
    for l in pred_dict:
        if isinstance(pred_dict[l], dict):
            for k in pred_dict[l]:
                pred_dict[l][k] = pred_dict[l][k].cpu().detach().numpy()
        else:
            pred_dict[l] = pred_dict[l].cpu().detach().numpy()

    # Save intermediate NPZ
    npz_file = output_pdb.replace('.pdb', '.npz')
    np.savez_compressed(npz_file, **pred_dict)
    print(f"Geometries saved to {npz_file}")

    print("\n=== Step 4: Folding 3D Structure ===")

    # Create FASTA file
    fasta_file = output_pdb.replace('.pdb', '.fasta')
    os.system(f'head -n 2 {msa_file} > {fasta_file}')

    # Setup folding arguments
    class FoldArgs:
        def __init__(self):
            self.NPZ = npz_file
            self.FASTA = fasta_file
            self.OUT = output_pdb
            self.TMPDIR = '/tmp'
            self.nm = num_decoys
            self.dcut = dcut
            self.orient = False
            self.no_orient = True
            self.use_1d = False
            self.cpu = cpu

    args = FoldArgs()

    # Create temporary directory
    temp_folder = tempfile.TemporaryDirectory(prefix='/tmp/')
    args.tmpdir = temp_folder.name

    try:
        # Convert to restraints and fold
        npz2cst(args)
        fold_from_cst(args)
        print(f"3D structure saved to {output_pdb}")

    finally:
        temp_folder.cleanup()

    return pred_dict, analysis

def main():
    parser = argparse.ArgumentParser(description='RNA Structure Modeling with Multiple Formats')

    # Input/output
    parser.add_argument('-i', '--input', required=True,
                       help='Input MSA file')
    parser.add_argument('-ss', '--ss_file', required=True,
                       help='Secondary structure file')
    parser.add_argument('-ss_fmt', '--ss_format', required=True,
                       choices=['dot_bracket', 'ct', 'spot_prob'],
                       help='Secondary structure format')
    parser.add_argument('-o', '--output', required=True,
                       help='Output PDB file')

    # Optional conversions
    parser.add_argument('--convert_to',
                       choices=['dot_bracket', 'ct', 'spot_prob'],
                       help='Convert structure to different format')
    parser.add_argument('--converted_output',
                       help='Output file for converted structure')

    # Model parameters
    parser.add_argument('-mdir', '--model_dir', default='examples/params/model_1',
                       help='Model directory')
    parser.add_argument('-gpu', '--gpu', default='-1',
                       help='GPU ID')
    parser.add_argument('-cpu', '--cpu', type=int, default=2,
                       help='CPU cores')
    parser.add_argument('--nrows', type=int, default=1000,
                       help='Max MSA rows')

    # Folding parameters
    parser.add_argument('--num_decoys', type=int, default=5,
                       help='Number of decoys')
    parser.add_argument('--dcut', type=float, default=0.45,
                       help='Distance cutoff')

    # Analysis options
    parser.add_argument('--analyze_only', action='store_true',
                       help='Only analyze structure, skip prediction')

    args = parser.parse_args()

    print("=== RNA Structure Modeling ===")
    print(f"Input MSA: {args.input}")
    print(f"Secondary structure: {args.ss_file} ({args.ss_format})")
    print(f"Output PDB: {args.output}")

    if args.analyze_only:
        # Just analyze the secondary structure
        print("\n=== Structure Analysis Only ===")
        # Need to get sequence length from MSA
        msa = parse_a3m(args.input, limit=1)
        ss_matrix = parse_secondary_structure(args.ss_file, args.ss_format, msa.shape[1])
        analysis = analyze_secondary_structure(ss_matrix)

        print("\n=== Analysis Results ===")
        for key, value in analysis.items():
            print(f"{key}: {value}")

    else:
        # Full prediction workflow
        predictions, analysis = predict_and_fold(
            msa_file=args.input,
            ss_file=args.ss_file,
            ss_format=args.ss_format,
            output_pdb=args.output,
            model_dir=args.model_dir,
            gpu=args.gpu,
            cpu=args.cpu,
            nrows=args.nrows,
            num_decoys=args.num_decoys,
            dcut=args.dcut
        )

    # Optional format conversion
    if args.convert_to:
        if not args.converted_output:
            base_name = os.path.splitext(args.ss_file)[0]
            ext = {'dot_bracket': '.dbn', 'ct': '.ct', 'spot_prob': '.prob'}
            args.converted_output = base_name + '_converted' + ext[args.convert_to]

        # Need sequence for some conversions
        msa = parse_a3m(args.input, limit=1)
        sequence = ''.join([['A', 'C', 'G', 'U'][i] for i in msa[0] if i < 4])

        convert_structure_format(
            args.ss_file, args.ss_format,
            args.converted_output, args.convert_to,
            sequence
        )

    print("\n=== Modeling completed! ===")

if __name__ == '__main__':
    main()