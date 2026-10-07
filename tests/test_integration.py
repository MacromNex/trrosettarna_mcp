#!/usr/bin/env python3
"""Integration test for trRosettaRNA MCP server."""

import sys
import tempfile
from pathlib import Path

# Add scripts to path for direct testing
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

def test_verify_setup():
    """Test the verification script directly."""
    try:
        from rna_setup_verification import run_rna_setup_verification

        result = run_rna_setup_verification(config={"verbose": False})

        if result and "summary" in result:
            print(f"✅ Setup verification: PASS ({result['summary']})")
            return True
        else:
            print("❌ Setup verification: FAIL (no summary returned)")
            return False

    except Exception as e:
        print(f"❌ Setup verification: FAIL ({e})")
        return False

def test_geometry_prediction():
    """Test geometry prediction with example data."""
    try:
        from rna_geometry_prediction import run_rna_geometry_prediction

        input_file = str(Path(__file__).parent.parent / "examples/data/seq.a3m")

        if not Path(input_file).exists():
            print("❌ Geometry prediction: SKIP (no example data)")
            return True

        with tempfile.NamedTemporaryFile(suffix=".npz", delete=False) as tmp:
            result = run_rna_geometry_prediction(
                input_file=input_file,
                output_file=tmp.name
            )

            if result and "predictions" in result:
                print("✅ Geometry prediction: PASS")
                return True
            else:
                print("❌ Geometry prediction: FAIL (no predictions returned)")
                return False

    except Exception as e:
        print(f"❌ Geometry prediction: FAIL ({e})")
        return False

def test_msa_prediction():
    """Test MSA prediction with example data."""
    try:
        from rna_msa_prediction import run_rna_msa_prediction

        input_file = str(Path(__file__).parent.parent / "examples/data/seq.a3m")
        ss_file = str(Path(__file__).parent.parent / "examples/data/seq_fixed.dbn")

        if not Path(input_file).exists() or not Path(ss_file).exists():
            print("❌ MSA prediction: SKIP (no example data)")
            return True

        with tempfile.NamedTemporaryFile(suffix=".npz", delete=False) as tmp:
            result = run_rna_msa_prediction(
                input_file=input_file,
                ss_file=ss_file,
                output_file=tmp.name
            )

            if result and "predictions" in result:
                print("✅ MSA prediction: PASS")
                return True
            else:
                print("❌ MSA prediction: FAIL (no predictions returned)")
                return False

    except Exception as e:
        print(f"❌ MSA prediction: FAIL ({e})")
        return False

def main():
    """Run integration tests."""
    print("🧪 Running trRosettaRNA Integration Tests")
    print("=" * 50)

    tests = [
        test_verify_setup,
        test_geometry_prediction,
        test_msa_prediction
    ]

    passed = 0
    for test in tests:
        if test():
            passed += 1

    print("=" * 50)
    print(f"📊 Results: {passed}/{len(tests)} integration tests passed")

    if passed == len(tests):
        print("🎉 All integration tests passed!")
        return 0
    else:
        print("❌ Some tests failed.")
        return 1

if __name__ == "__main__":
    sys.exit(main())