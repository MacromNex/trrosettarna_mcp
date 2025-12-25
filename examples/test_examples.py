#!/usr/bin/env python3
"""
Test script to verify the example use cases work correctly

This script tests the import functionality and basic setup of the use case scripts.
It does not run full predictions (which require GPU/significant time) but verifies
that all imports work and basic functionality is accessible.

Environment: env_py3.8
"""

import sys
import os
import tempfile
import numpy as np

# Add repo to path for imports
repo_dir = os.path.join(os.path.dirname(__file__), '../repo/trRosettaRNA_v1.1')
sys.path.insert(0, repo_dir)
sys.path.insert(1, os.path.join(repo_dir, 'network'))

def test_imports():
    """Test that all required imports work"""
    print("Testing imports...")

    try:
        import torch
        print(f"✓ PyTorch {torch.__version__}")
    except ImportError as e:
        print(f"✗ PyTorch import failed: {e}")
        return False

    try:
        from utils import parse_a3m, ss2mat
        print("✓ trRosettaRNA utils")
    except ImportError as e:
        print(f"✗ Utils import failed: {e}")
        return False

    try:
        from network.RNAformer import DistPredictor
        from network.config import n_bins, obj
        print("✓ RNAformer model")
    except ImportError as e:
        print(f"✗ RNAformer import failed: {e}")
        return False

    try:
        import einops
        print(f"✓ einops")
    except ImportError as e:
        print(f"✗ einops import failed: {e}")
        return False

    return True

def test_data_files():
    """Test that demo data files exist"""
    print("\nTesting demo data files...")

    data_dir = os.path.join(os.path.dirname(__file__), 'data')
    required_files = [
        'seq.fasta',
        'seq.a3m',
        'seq.dbn',
        'seq.ct',
        'seq.prob'
    ]

    missing_files = []
    for filename in required_files:
        filepath = os.path.join(data_dir, filename)
        if os.path.exists(filepath):
            print(f"✓ {filename}")
        else:
            print(f"✗ {filename}")
            missing_files.append(filename)

    return len(missing_files) == 0

def test_model_files():
    """Test that model files exist"""
    print("\nTesting model files...")

    params_dir = os.path.join(os.path.dirname(__file__), 'params/model_1')
    required_files = [
        'config/model_1.json',
        'models/model_1.pth.tar'
    ]

    missing_files = []
    for filename in required_files:
        filepath = os.path.join(params_dir, filename)
        if os.path.exists(filepath):
            print(f"✓ {filename}")
        else:
            print(f"✗ {filename}")
            missing_files.append(filename)

    return len(missing_files) == 0

def test_basic_functionality():
    """Test basic parsing functionality"""
    print("\nTesting basic functionality...")

    try:
        # Test MSA parsing
        msa_file = os.path.join(os.path.dirname(__file__), 'data/seq.a3m')
        if os.path.exists(msa_file):
            from utils import parse_a3m
            msa = parse_a3m(msa_file, limit=10)
            print(f"✓ MSA parsing: shape {msa.shape}")
        else:
            print("✗ MSA file not found")
            return False

        # Test secondary structure parsing
        ss_file = os.path.join(os.path.dirname(__file__), 'data/seq.dbn')
        if os.path.exists(ss_file):
            from utils import ss2mat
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

def test_model_loading():
    """Test model loading (if model files exist)"""
    print("\nTesting model loading...")

    try:
        import torch
        import json
        from network.RNAformer import DistPredictor

        params_dir = os.path.join(os.path.dirname(__file__), 'params/model_1')
        config_path = os.path.join(params_dir, 'config/model_1.json')
        model_path = os.path.join(params_dir, 'models/model_1.pth.tar')

        if not os.path.exists(config_path) or not os.path.exists(model_path):
            print("✗ Model files not found, skipping model loading test")
            return True  # Not a failure if files don't exist

        # Load config
        config = json.load(open(config_path, 'r'))
        print(f"✓ Config loaded: {config['channels']} channels, {config['n_blocks']} blocks")

        # Create model
        model = DistPredictor(dim_2d=config['channels'], layers_2d=config['n_blocks'])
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

def test_environment_setup():
    """Test environment setup"""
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
    except:
        print("✗ Could not check CUDA availability")

    return True

def main():
    print("=== trRosettaRNA Example Tests ===")

    tests = [
        ("Environment Setup", test_environment_setup),
        ("Imports", test_imports),
        ("Demo Data Files", test_data_files),
        ("Model Files", test_model_files),
        ("Basic Functionality", test_basic_functionality),
        ("Model Loading", test_model_loading)
    ]

    results = {}
    for test_name, test_func in tests:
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

    if passed == total:
        print("🎉 All tests passed! Examples are ready to use.")
        return 0
    else:
        print("⚠ Some tests failed. Check the output above for details.")
        return 1

if __name__ == '__main__':
    exit(main())