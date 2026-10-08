#!/usr/bin/env python3
"""
Use Case 2: MSA-based RNA Structure Prediction with Custom Secondary Structure

This script demonstrates RNA structure prediction using custom secondary structure
in dot-bracket notation. It focuses on the geometry prediction step and shows
how to work with different secondary structure formats.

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

def predict_with_custom_ss(msa_file, ss_file, output_npz, ss_format='dot_bracket',
                          model_dir='params/model_1', gpu='-1', cpu=2, nrows=1000):
    """
    Predict RNA geometries using MSA and custom secondary structure

    Args:
        msa_file: Input MSA file in A3M format
        ss_file: Secondary structure file
        output_npz: Output NPZ file for predictions
        ss_format: Format of secondary structure (dot_bracket, ct, spot_prob)
        model_dir: Directory containing pretrained models
        gpu: GPU ID to use (-1 for CPU)
        cpu: Number of CPU cores
        nrows: Maximum MSA rows to use
    """
    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
    torch.set_num_threads(cpu)
    device = torch.device('cuda:0') if torch.cuda.is_available() and gpu != '-1' else torch.device('cpu')

    print(f"Device: {device}")
    print(f"Secondary structure format: {ss_format}")

    # Parse input files
    print("Loading MSA...")
    msa = parse_a3m(msa_file, limit=20000)
    print(f"MSA shape: {msa.shape} (sequences: {msa.shape[0]}, length: {msa.shape[1]})")

    print(f"Loading secondary structure from {ss_file}...")
    if ss_format == 'dot_bracket':
        # Read dot-bracket notation
        with open(ss_file, 'r') as f:
            lines = f.read().strip().split('\n')
            # Find the structure line (usually the last line or after sequence)
            structure_line = None
            for line in lines:
                if line.startswith(('(', ')', '.', '<', '>', '[')):
                    structure_line = line.strip()
                    break
            if not structure_line:
                structure_line = lines[-1].strip()

        print(f"Dot-bracket structure: {structure_line}")
        ss = ss2mat(structure_line)

    elif ss_format == 'ct':
        # Parse CT format
        ss = parse_ct(ss_file, length=len(msa[0]))

    elif ss_format == 'spot_prob':
        # Load probability matrix from SPOT-RNA
        ss = np.loadtxt(ss_file)
        # Make symmetric if needed
        if (np.tril(ss) == 0).all() or (np.triu(ss) == 0).all():
            ss += ss.T
    else:
        raise ValueError(f"Unsupported secondary structure format: {ss_format}")

    print(f"Secondary structure matrix shape: {ss.shape}")

    # Validate dimensions
    if len(ss) != len(msa[0]):
        raise ValueError(f'Secondary structure length {len(ss)} != MSA length {len(msa[0])}')

    # Load model
    print("Loading trRosettaRNA model...")
    config_path = os.path.join(model_dir, 'config/model_1.json')
    model_path = os.path.join(model_dir, 'models/model_1.pth.tar')

    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Model config not found: {config_path}")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model weights not found: {model_path}")

    config = json.load(open(config_path, 'r'))
    model = DistPredictor(dim_2d=config['channels'], layers_2d=config['n_blocks'])

    model_ckpt = torch.load(model_path, map_location=device)
    model.load_state_dict(model_ckpt)
    model.eval()
    model.to(device)

    # Prepare input tensors
    print("Preparing input tensors...")
    feat = torch.from_numpy(msa).to(device)
    ss_tensor = torch.from_numpy(ss.astype(np.float32)).to(device)
    L = msa.shape[-1]
    res_id = torch.arange(L, device=device).view(1, L)

    # Predict geometries
    print("Predicting geometries...")
    with torch.no_grad():
        pred_dict = model(feat, ss_tensor, res_id=res_id.to(device), msa_cutoff=nrows)['geoms']

    # Convert predictions to numpy
    print("Converting predictions to numpy arrays...")
    for l in pred_dict:
        if isinstance(pred_dict[l], dict):
            for k in pred_dict[l]:
                pred_dict[l][k] = pred_dict[l][k].cpu().detach().numpy()
        else:
            pred_dict[l] = pred_dict[l].cpu().detach().numpy()

    # Create output directory
    os.makedirs(os.path.dirname(os.path.abspath(output_npz)), exist_ok=True)

    # Save predictions
    print(f"Saving predictions to {output_npz}...")
    np.savez_compressed(output_npz, **pred_dict)

    # Print summary statistics
    print("\n=== Prediction Summary ===")
    print(f"Contact map shape: {pred_dict['contact'].shape}")
    print(f"Contact probability range: {pred_dict['contact'].min():.4f} - {pred_dict['contact'].max():.4f}")

    # Count significant contacts
    contact_threshold = 0.5
    significant_contacts = np.sum(pred_dict['contact'] > contact_threshold)
    total_contacts = np.sum(np.triu(np.ones_like(pred_dict['contact']), k=1))
    print(f"Significant contacts (>0.5): {significant_contacts}/{total_contacts} ({100*significant_contacts/total_contacts:.1f}%)")

    if 'distance' in pred_dict:
        print(f"Distance predictions available for: {list(pred_dict['distance'].keys())}")

    return pred_dict

def visualize_contact_map(contact_map, output_image=None, title="Contact Map"):
    """
    Simple visualization of contact map (requires matplotlib)
    """
    try:
        import matplotlib.pyplot as plt

        plt.figure(figsize=(10, 8))
        plt.imshow(contact_map, cmap='Blues', origin='lower')
        plt.colorbar(label='Contact Probability')
        plt.title(title)
        plt.xlabel('Residue Index')
        plt.ylabel('Residue Index')

        if output_image:
            plt.savefig(output_image, dpi=300, bbox_inches='tight')
            print(f"Contact map saved to {output_image}")
        else:
            plt.show()

        plt.close()

    except ImportError:
        print("Matplotlib not available. Skipping contact map visualization.")

def main():
    parser = argparse.ArgumentParser(description='RNA Structure Prediction with Custom Secondary Structure')
    parser.add_argument('-i', '--input', required=True,
                       help='Input MSA file in A3M format')
    parser.add_argument('-ss', '--ss_file', required=True,
                       help='Secondary structure file')
    parser.add_argument('-ss_fmt', '--ss_format', default='dot_bracket',
                       choices=['dot_bracket', 'ct', 'spot_prob'],
                       help='Secondary structure format')
    parser.add_argument('-o', '--output', required=True,
                       help='Output NPZ file for predictions')
    parser.add_argument('-mdir', '--model_dir', default='examples/params/model_1',
                       help='Model directory')
    parser.add_argument('-gpu', '--gpu', default='-1',
                       help='GPU ID (-1 for CPU)')
    parser.add_argument('-cpu', '--cpu', type=int, default=2,
                       help='Number of CPU cores')
    parser.add_argument('--nrows', type=int, default=1000,
                       help='Maximum MSA rows')
    parser.add_argument('--visualize', action='store_true',
                       help='Create contact map visualization')
    parser.add_argument('--plot_output',
                       help='Output file for contact map plot')

    args = parser.parse_args()

    print("=== MSA-based RNA Structure Prediction with Custom Secondary Structure ===")
    print(f"Input MSA: {args.input}")
    print(f"Secondary structure file: {args.ss_file} (format: {args.ss_format})")
    print(f"Output predictions: {args.output}")
    print(f"Model directory: {args.model_dir}")
    print()

    # Run prediction
    predictions = predict_with_custom_ss(
        msa_file=args.input,
        ss_file=args.ss_file,
        output_npz=args.output,
        ss_format=args.ss_format,
        model_dir=args.model_dir,
        gpu=args.gpu,
        cpu=args.cpu,
        nrows=args.nrows
    )

    # Optional visualization
    if args.visualize:
        plot_file = args.plot_output or args.output.replace('.npz', '_contact_map.png')
        visualize_contact_map(predictions['contact'], plot_file,
                            f"Contact Map - {os.path.basename(args.input)}")

    print("\n=== Prediction completed! ===")
    print(f"Predictions saved to: {args.output}")
    if args.visualize:
        print(f"Contact map visualization: {plot_file}")

if __name__ == '__main__':
    main()