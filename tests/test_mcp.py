#!/usr/bin/env python3
"""Basic checks for the trRosettaRNA MCP server.

Each ``test_*`` function asserts its condition so the suite is meaningful
under pytest (BUG-Q: they previously ``return``ed a bool, which pytest
ignored, so every test reported PASSED unconditionally).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _env_python(env_name: str) -> str:
    return str(ROOT / env_name / "bin" / "python")


def test_environments():
    """Both the main and the legacy environments must exist."""
    assert (ROOT / "env").exists(), "env/ missing"
    assert (ROOT / "env_py3.8").exists(), "env_py3.8/ missing"


def test_scripts_exist():
    """All documented scripts must be present."""
    required = [
        "rna_setup_verification.py",
        "rna_geometry_prediction.py",
        "rna_msa_prediction.py",
    ]
    missing = [s for s in required if not (ROOT / "scripts" / s).exists()]
    assert not missing, f"missing scripts: {missing}"


def test_example_data():
    """Required example data files must be present."""
    required = ["seq.a3m", "seq_fixed.dbn"]
    missing = [f for f in required if not (ROOT / "examples" / "data" / f).exists()]
    assert not missing, f"missing example data: {missing}"


def test_server_startup():
    """The MCP server module must import cleanly with the main interpreter."""
    result = subprocess.run(
        [_env_python("env"), "-c",
         "import sys; sys.path.insert(0, 'src'); import server; print('OK:', server.mcp.name)"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, f"server import failed:\n{result.stdout}\n{result.stderr}"


def main():
    """Run all checks as a standalone script (kept for compatibility)."""
    print("Testing trRosettaRNA MCP Server")
    print("=" * 50)

    checks = [test_environments, test_scripts_exist, test_example_data, test_server_startup]
    passed = 0
    for check in checks:
        try:
            check()
            print(f"PASS: {check.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {check.__name__} ({e})")

    print("=" * 50)
    print(f"Results: {passed}/{len(checks)} tests passed")
    if passed == len(checks):
        print("All tests passed! MCP server is ready.")
        return 0
    print("Some tests failed. Please check the issues above.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
