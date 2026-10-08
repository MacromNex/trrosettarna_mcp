#!/usr/bin/env python3
"""
Script: rna_setup_verification.py
Description: Verify trRosettaRNA setup and environment compatibility

Original Use Case: examples/test_examples.py
Dependencies Removed: Direct repo imports - uses lazy loading instead

Usage:
    python scripts/rna_setup_verification.py

Example:
    python scripts/rna_setup_verification.py --verbose --test_model_loading
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import os
import sys
import tempfile
from pathlib import Path
from typing import Union, Optional, Dict, Any, List

# Essential scientific packages
import numpy as np

# Local shared library
sys.path.insert(0, str(Path(__file__).parent))
from lib.io import load_json
from lib.utils import merge_cli_config

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "data_dir": "examples/data",
    "model_dir": "examples/params/model_1",
    "required_data_files": [
        "seq.fasta",
        "seq.a3m",
        "seq.dbn",
        "seq.ct",
        "seq.prob"
    ],
    "required_model_files": [
        "config/model_1.json",
        "models/model_1.pth.tar"
    ]
}

# ==============================================================================
# Verification Functions (extracted from test_examples.py)
# ==============================================================================
def test_environment_setup() -> bool:
    """Test environment setup."""
    print("\nTesting environment setup...")

    # Check Python version
    python_version = sys.version_info
    print(f"Python version: {python_version.major}.{python_version.minor}.{python_version.micro}")

    if python_version.major != 3 or python_version.minor != 8:
        print("⚠ Warning: Expected Python 3.8 for legacy environment")
    else:
        print("✓ Python 3.8")

    # Check CUDA availability
    try:
        import torch
        cuda_available = torch.cuda.is_available()
        if cuda_available:
            print(f"✓ CUDA available: {torch.version.cuda}")
            print(f"✓ GPU devices: {torch.cuda.device_count()}")
        else:
            print("✓ CUDA not available (CPU only)")
    except ImportError:
        print("✗ PyTorch not available")
        return False

    return True


def test_imports() -> bool:
    """Test that all required imports work."""
    print("\nTesting imports...")

    try:
        import torch
        print(f"✓ PyTorch {torch.__version__}")
    except ImportError as e:
        print(f"✗ PyTorch import failed: {e}")
        return False

    # Test local shared library
    try:
        from lib.utils import parse_a3m, ss2mat
        from lib.io import load_json, save_npz
        print("✓ Local shared library")
    except ImportError as e:
        print(f"✗ Local library import failed: {e}")
        return False

    # Test repo imports (lazy loading)
    try:
        script_dir = Path(__file__).parent.parent
        repo_dir = script_dir / "repo" / "trRosettaRNA_v1.1"

        if not repo_dir.exists():
            print(f"✗ Repository not found: {repo_dir}")
            return False

        repo_path = str(repo_dir)
        network_path = str(repo_dir / "network")

        if repo_path not in sys.path:
            sys.path.insert(0, repo_path)
        if network_path not in sys.path:
            sys.path.insert(1, network_path)

        from utils import parse_a3m as repo_parse_a3m, ss2mat as repo_ss2mat
        print("✓ Repository utils")

        from network.RNAformer import DistPredictor
        from network.config import n_bins, obj
        print("✓ RNAformer model")

        try:
            import einops
            print(f"✓ einops")
        except ImportError as e:
            print(f"✗ einops import failed: {e}")
            return False

    except ImportError as e:
        print(f"✗ Repository imports failed: {e}")
        return False

    return True


def test_data_files(config: Dict[str, Any]) -> bool:
    """Test that demo data files exist."""
    print("\nTesting demo data files...")

    script_dir = Path(__file__).parent.parent
    data_dir = script_dir / config["data_dir"]
    required_files = config["required_data_files"]

    missing_files = []
    for filename in required_files:
        filepath = data_dir / filename
        if filepath.exists():
            print(f"✓ {filename}")
        else:
            print(f"✗ {filename}")
            missing_files.append(filename)

    return len(missing_files) == 0


def test_model_files(config: Dict[str, Any]) -> bool:
    """Test that model files exist."""
    print("\nTesting model files...")

    script_dir = Path(__file__).parent.parent
    model_dir = script_dir / config["model_dir"]
    required_files = config["required_model_files"]

    missing_files = []
    for filename in required_files:
        filepath = model_dir / filename
        if filepath.exists():
            print(f"✓ {filename}")
        else:
            print(f"✗ {filename}")
            missing_files.append(filename)

    return len(missing_files) == 0


def test_basic_functionality(config: Dict[str, Any]) -> bool:
    """Test basic parsing functionality."""
    print("\nTesting basic functionality...")

    try:
        # Test MSA parsing (using local library)
        script_dir = Path(__file__).parent.parent
        msa_file = script_dir / config["data_dir"] / "seq.a3m"
        if msa_file.exists():
            from lib.utils import parse_a3m
            msa = parse_a3m(msa_file, limit=10)
            print(f"✓ MSA parsing: shape {msa.shape}")
        else:
            print("✗ MSA file not found")
            return False

        # Test secondary structure parsing
        ss_file = script_dir / config["data_dir"] / "seq.dbn"
        if ss_file.exists():
            from lib.utils import ss2mat
            with open(ss_file, 'r') as f:
                lines = f.read().strip().split('\n')
                structure = lines[-1].strip()
            ss_matrix = ss2mat(structure)
            print(f"✓ Secondary structure parsing: shape {ss_matrix.shape}")
        else:
            print("✗ Secondary structure file not found")
            return False

        return True

    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        return False


def test_model_loading(config: Dict[str, Any]) -> bool:
    """Test model loading (if model files exist)."""
    print("\nTesting model loading...")

    try:
        import torch

        script_dir = Path(__file__).parent.parent
        model_dir = script_dir / config["model_dir"]
        config_path = model_dir / "config" / "model_1.json"
        model_path = model_dir / "models" / "model_1.pth.tar"

        if not config_path.exists() or not model_path.exists():
            print("✗ Model files not found, skipping model loading test")
            return True  # Not a failure if files don't exist

        # Load config
        model_config = load_json(config_path)
        print(f"✓ Config loaded: {model_config['channels']} channels, {model_config['n_blocks']} blocks")

        # Import model class
        repo_dir = script_dir / "repo" / "trRosettaRNA_v1.1"
        repo_path = str(repo_dir)
        network_path = str(repo_dir / "network")

        if repo_path not in sys.path:
            sys.path.insert(0, repo_path)
        if network_path not in sys.path:
            sys.path.insert(1, network_path)

        from network.RNAformer import DistPredictor

        # Create model
        model = DistPredictor(dim_2d=model_config['channels'], layers_2d=model_config['n_blocks'])
        print("✓ Model created")

        # Load weights (CPU only for testing)
        device = torch.device('cpu')
        model_ckpt = torch.load(model_path, map_location=device)
        model.load_state_dict(model_ckpt)
        model.eval()
        print("✓ Model weights loaded")

        return True

    except Exception as e:
        print(f"✗ Model loading failed: {e}")
        return False

# ==============================================================================
# Core Function
# ==============================================================================
def run_rna_setup_verification(
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Verify trRosettaRNA setup and environment compatibility.

    Args:
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - results: Test results dict
            - summary: Overall summary
            - metadata: Test metadata

    Example:
        >>> result = run_rna_setup_verification()
        >>> print(result['summary']['passed'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    print("=== trRosettaRNA Setup Verification ===")

    tests = [
        ("Environment Setup", lambda: test_environment_setup()),
        ("Imports", lambda: test_imports()),
        ("Demo Data Files", lambda: test_data_files(config)),
        ("Model Files", lambda: test_model_files(config)),
        ("Basic Functionality", lambda: test_basic_functionality(config)),
    ]

    # Add model loading test if requested
    if config.get('test_model_loading', False) or kwargs.get('test_model_loading', False):
        tests.append(("Model Loading", lambda: test_model_loading(config)))

    verbose = bool(config.get("verbose", False))

    results = {}
    for test_name, test_func in tests:
        if verbose:
            print(f"\n{'='*50}")
            print(f"TEST: {test_name}")
            print('='*50)
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            results[test_name] = False

    # Summary
    print(f"\n{'='*50}")
    print("TEST SUMMARY")
    print('='*50)
    passed = 0
    total = len(tests)

    for test_name, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"{test_name:20} : {status}")
        if result:
            passed += 1

    print(f"\nOverall: {passed}/{total} tests passed")

    success = passed == total
    if success:
        print("🎉 All tests passed! Setup is ready for use.")
    else:
        print("⚠ Some tests failed. Check the output above for details.")

    return {
        "results": results,
        "summary": {
            "passed": passed,
            "total": total,
            "success": success,
            "success_rate": passed / total
        },
        "metadata": {
            "config": config,
            "tests_run": list(results.keys())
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
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--data_dir', default=None,
                       help='Data directory (default: examples/data)')
    parser.add_argument('--model_dir', default=None,
                       help='Model directory (default: examples/params/model_1)')
    parser.add_argument('--test_model_loading', action='store_true', default=None,
                       help='Include model loading test')
    parser.add_argument('--verbose', '-v', action='store_true', default=None,
                       help='Verbose output')

    args = parser.parse_args()

    # Config precedence (BUG-X): defaults < --config file < explicit CLI flags.
    file_config = load_json(args.config) if args.config else {}
    config = merge_cli_config(file_config, {
        "data_dir": args.data_dir,
        "model_dir": args.model_dir,
        "test_model_loading": args.test_model_loading,
        "verbose": args.verbose,
    }, defaults=DEFAULT_CONFIG)

    run_kwargs = {}
    if args.test_model_loading is not None:
        run_kwargs["test_model_loading"] = args.test_model_loading
    if args.verbose is not None:
        run_kwargs["verbose"] = args.verbose

    # Run verification
    result = run_rna_setup_verification(config=config, **run_kwargs)

    # Return appropriate exit code
    return 0 if result['summary']['success'] else 1

if __name__ == '__main__':
    exit(main())