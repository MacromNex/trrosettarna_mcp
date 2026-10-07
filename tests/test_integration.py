#!/usr/bin/env python3
"""Integration tests for the trRosettaRNA scripts.

Requires the legacy environment (env_py3.8: torch + numpy). Each ``test_*``
function asserts its condition so pytest can actually fail (BUG-Q).
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

EXAMPLE = ROOT / "examples" / "data"


def test_verify_setup():
    """The verification entry point returns a summary."""
    from rna_setup_verification import run_rna_setup_verification

    result = run_rna_setup_verification(config={"verbose": False})
    assert result and "summary" in result, "no summary returned"


def test_geometry_prediction():
    """Geometry prediction runs on the example MSA and returns predictions."""
    from rna_geometry_prediction import run_rna_geometry_prediction

    input_file = str(EXAMPLE / "seq.a3m")
    assert Path(input_file).exists(), "example data missing"

    with tempfile.NamedTemporaryFile(suffix=".npz", delete=False) as tmp:
        result = run_rna_geometry_prediction(input_file=input_file, output_file=tmp.name)
    assert result and "predictions" in result, "no predictions returned"


def test_msa_prediction():
    """MSA prediction with the example DBN returns predictions."""
    from rna_msa_prediction import run_rna_msa_prediction

    input_file = str(EXAMPLE / "seq.a3m")
    ss_file = str(EXAMPLE / "seq_fixed.dbn")
    assert Path(input_file).exists() and Path(ss_file).exists(), "example data missing"

    with tempfile.NamedTemporaryFile(suffix=".npz", delete=False) as tmp:
        result = run_rna_msa_prediction(
            input_file=input_file, ss_file=ss_file, output_file=tmp.name
        )
    assert result and "predictions" in result, "no predictions returned"


def main():
    """Run integration tests as a standalone script."""
    print("Running trRosettaRNA Integration Tests")
    print("=" * 50)

    checks = [test_verify_setup, test_geometry_prediction, test_msa_prediction]
    passed = 0
    for check in checks:
        try:
            check()
            print(f"PASS: {check.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {check.__name__} ({e})")
        except Exception as e:  # noqa: BLE001 - report, don't crash the runner
            print(f"FAIL: {check.__name__} ({type(e).__name__}: {e})")

    print("=" * 50)
    print(f"Results: {passed}/{len(checks)} integration tests passed")
    if passed == len(checks):
        print("All integration tests passed!")
        return 0
    print("Some tests failed.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
