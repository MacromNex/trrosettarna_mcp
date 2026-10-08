#!/usr/bin/env python3
"""
Script: rna_geometry_prediction.py
Description: Basic RNA geometry prediction from MSA (without 3D folding)

Original Use Case: examples/use_case_1_basic_rna_prediction_no_pyrosetta.py
Dependencies Removed: Direct repo imports - uses lazy loading instead

Usage:
    python scripts/rna_geometry_prediction.py --input <input_file> --output <output_file>

Example:
    python scripts/rna_geometry_prediction.py --input examples/data/seq.a3m --output results/geometries.npz
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import os
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any
import json

# Essential scientific packages
import numpy as np
import torch

# Local shared library
sys.path.insert(0, str(Path(__file__).parent))
from lib.io import save_npz, load_json
from lib.utils import parse_a3m, parse_secondary_structure, merge_cli_config

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "model_dir": "examples/params/model_1",
    "gpu": "-1",
    "cpu": 2,
    "nrows": 1000,
    "contact_threshold": 0.5,
    "device": "cpu"  # Will be updated based on GPU availability
}

# ==============================================================================
# Lazy Loading for Heavy Dependencies
# ==============================================================================
def _get_model_classes():
    """Lazy load model classes to minimize startup time."""
    # Get script directory and repo path
    script_dir = Path(__file__).parent.parent
    repo_dir = script_dir / "repo" / "trRosettaRNA_v1.1"

    # Add repo to path temporarily
    repo_path = str(repo_dir)
    network_path = str(repo_dir / "network")

    if repo_path not in sys.path:
        sys.path.insert(0, repo_path)
    if network_path not in sys.path:
        sys.path.insert(1, network_path)

    try:
        from network.RNAformer import DistPredictor
        from network.config import n_bins, obj
        return DistPredictor, n_bins, obj
    except ImportError as e:
        raise ImportError(f"Failed to import trRosettaRNA components. Make sure repo is available. Error: {e}")

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_rna_geometry_prediction(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Basic RNA geometry prediction from MSA.

    Args:
        input_file: Path to MSA file in A3M format
        output_file: Path to save output NPZ file (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - predictions: Main prediction results dict
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_rna_geometry_prediction("input.a3m", "output.npz")
        >>> print(result['metadata']['contact_stats'])
    """
    # Setup
    input_file = Path(input_file)
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")

    # Setup device and environment
    os.environ["CUDA_VISIBLE_DEVICES"] = str(config["gpu"])
    torch.set_num_threads(config["cpu"])
    device = torch.device('cuda:0') if torch.cuda.is_available() and config["gpu"] != '-1' else torch.device('cpu')
    config["device"] = str(device)

    print(f"Device: {device}")
    print(f"Model directory: {config['model_dir']}")

    # Load MSA
    print("Loading MSA...")
    msa = parse_a3m(input_file, limit=config["nrows"])
    print(f"MSA shape: {msa.shape} (sequences: {msa.shape[0]}, length: {msa.shape[1]})")

    # Parse secondary structure if provided
    ss_matrix = None
    ss_file = kwargs.get('ss_file')
    if ss_file is not None:
        ss_file = Path(ss_file)
        if ss_file.exists():
            print(f"Loading secondary structure from {ss_file}...")
            ss_format = kwargs.get('ss_format', config.get('ss_format', 'dot_bracket'))
            ss_matrix = parse_secondary_structure(ss_file, ss_format, expected_length=msa.shape[1])
            print(f"Secondary structure matrix shape: {ss_matrix.shape}")
        else:
            print(f"Warning: Secondary structure file not found: {ss_file}")

    # Load model (lazy loading)
    print("Loading trRosettaRNA model...")
    DistPredictor, n_bins, obj = _get_model_classes()

    model_dir = Path(config["model_dir"])
    config_path = model_dir / "config" / "model_1.json"
    model_path = model_dir / "models" / "model_1.pth.tar"

    if not config_path.exists():
        raise FileNotFoundError(f"Model config not found: {config_path}")
    if not model_path.exists():
        raise FileNotFoundError(f"Model weights not found: {model_path}")

    model_config = load_json(config_path)
    model = DistPredictor(dim_2d=model_config['channels'], layers_2d=model_config['n_blocks'])
    model.load_state_dict(torch.load(model_path, map_location=device))
    model = model.eval().to(device)

    # Prepare input tensors
    print("Preparing input tensors...")
    L = msa.shape[1]

    # MSA tensor
    feat = torch.from_numpy(msa).to(device)

    # Secondary structure tensor
    if ss_matrix is not None:
        ss_tensor = torch.from_numpy(ss_matrix.astype(np.float32)).to(device)
    else:
        # Create dummy secondary structure tensor
        ss_tensor = torch.zeros(L, L, dtype=torch.float, device=device)
        print("Using dummy secondary structure (no constraints)")

    # Residue ID tensor
    res_id = torch.arange(L, device=device).view(1, L)

    # Run prediction
    print("Predicting geometries...")
    with torch.no_grad():
        pred = model(feat, ss_tensor, res_id=res_id.to(device), msa_cutoff=config["nrows"])['geoms']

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

    # Calculate summary statistics
    contact_stats = {}
    if 'contact' in pred_dict:
        contact_map = pred_dict['contact']
        if len(contact_map.shape) == 3:
            contact_map = contact_map[0]  # Remove batch dimension

        contact_stats = {
            "shape": contact_map.shape,
            "min_prob": float(contact_map.min()),
            "max_prob": float(contact_map.max()),
            "threshold": config["contact_threshold"]
        }

        # Count significant contacts
        significant = contact_map > config["contact_threshold"]
        total_pairs = contact_map.shape[0] * (contact_map.shape[0] - 1) / 2
        num_significant = np.sum(np.triu(significant, k=1))
        contact_stats["significant_contacts"] = int(num_significant)
        contact_stats["total_pairs"] = int(total_pairs)
        contact_stats["significance_percent"] = float(100 * num_significant / total_pairs)

    distance_keys = []
    if 'distance' in pred_dict:
        distance_keys = list(pred_dict['distance'].keys())

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        save_npz(pred_dict, output_path)
        print(f"Predictions saved to {output_path}")

    # Print summary
    print("\n=== Prediction Summary ===")
    if contact_stats:
        print(f"Contact map shape: {contact_stats['shape']}")
        print(f"Contact probability range: {contact_stats['min_prob']:.4f} - {contact_stats['max_prob']:.4f}")
        print(f"Significant contacts (>{config['contact_threshold']}): {contact_stats['significant_contacts']}/{contact_stats['total_pairs']} ({contact_stats['significance_percent']:.1f}%)")

    if distance_keys:
        print(f"Distance predictions available for: {distance_keys}")

    print("\nNOTE: This output contains predicted geometries that would normally")
    print("be used for 3D folding with PyRosetta. The folding step was skipped")
    print("as PyRosetta requires academic licensing.")

    return {
        "predictions": pred_dict,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_file": str(input_file),
            "ss_file": str(ss_file) if ss_file else None,
            "config": config,
            "msa_shape": msa.shape,
            "ss_shape": ss_matrix.shape if ss_matrix is not None else None,
            "contact_stats": contact_stats,
            "distance_keys": distance_keys
        }
    }

# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--input', '-i', required=True, help='Input MSA file in A3M format')
    parser.add_argument('--output', '-o', help='Output NPZ file for geometries')
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--ss_file', help='Secondary structure file (optional)')
    parser.add_argument('--ss_format', default=None,
                       choices=['dot_bracket', 'ct', 'spot_prob'],
                       help='Secondary structure format (default: dot_bracket)')
    parser.add_argument('--model_dir', default=None,
                       help='Model directory (default: examples/params/model_1)')
    parser.add_argument('--gpu', default=None, help='GPU ID (-1 for CPU)')
    parser.add_argument('--cpu', type=int, default=None, help='Number of CPU cores')
    parser.add_argument('--nrows', type=int, default=None, help='Maximum MSA rows')
    parser.add_argument('--contact_threshold', type=float, default=None,
                       help='Contact probability threshold (default: 0.5)')

    args = parser.parse_args()

    # Config precedence (BUG-X): defaults < --config file < explicit CLI flags.
    # Only flags the user actually passed override the file, so the documented
    # nested configs/*.json now take effect.
    file_config = load_json(args.config) if args.config else {}
    config = merge_cli_config(file_config, {
        "model_dir": args.model_dir,
        "gpu": args.gpu,
        "cpu": args.cpu,
        "nrows": args.nrows,
        "contact_threshold": args.contact_threshold,
    }, defaults=DEFAULT_CONFIG)

    print("=== Basic RNA Geometry Prediction ===")
    print(f"Input MSA: {args.input}")
    if args.ss_file:
        print(f"Secondary structure: {args.ss_file} (format: {args.ss_format or config.get('ss_format', 'dot_bracket')})")
    print(f"Output: {args.output}")
    print(f"Model directory: {config.get('model_dir', DEFAULT_CONFIG['model_dir'])}")
    print()

    inputs = [p for p in args.input.split(",") if p]
    ss_files = [p for p in (args.ss_file or "").split(",") if p]

    # Single input: keep the historical "output is a file" behaviour and
    # actually honour --ss_file (BUG-U: it was previously dropped because it
    # was placed in `config` while run_* reads it from **kwargs).
    if len(inputs) <= 1 and len(ss_files) <= 1:
        kwargs = {"ss_file": ss_files[0] if ss_files else None}
        if args.ss_format is not None:
            kwargs["ss_format"] = args.ss_format
        result = run_rna_geometry_prediction(
            input_file=inputs[0],
            output_file=args.output,
            config=config,
            **kwargs,
        )
        print(f"✅ Success: {result.get('output_file', 'Completed')}")
        return 0

    # Multi-input mode (BUG-R): --output is a directory holding one <stem>.npz
    # per input; a trailing .npz suffix is stripped.
    out_dir = Path(args.output) if args.output else Path("results")
    if out_dir.suffix.lower() == ".npz":
        out_dir = out_dir.with_suffix("")
    out_dir.mkdir(parents=True, exist_ok=True)

    failures = 0
    for i, inp in enumerate(inputs):
        ss = ss_files[i] if i < len(ss_files) else (ss_files[0] if len(ss_files) == 1 else None)
        target = out_dir / f"{Path(inp).stem}.npz"
        try:
            bkwargs = {"ss_file": ss}
            if args.ss_format is not None:
                bkwargs["ss_format"] = args.ss_format
            run_rna_geometry_prediction(
                input_file=inp,
                output_file=str(target),
                config=config,
                **bkwargs,
            )
            print(f"✅ Success: {target}")
        except Exception as e:
            print(f"❌ FAILED {inp}: {type(e).__name__}: {e}")
            failures += 1
    return 1 if failures else 0

if __name__ == '__main__':
    sys.exit(main())