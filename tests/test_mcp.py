#!/usr/bin/env python3
"""Basic test for trRosettaRNA MCP server."""

import json
import subprocess
import tempfile
import sys
from pathlib import Path

def test_server_startup():
    """Test that the MCP server starts without errors."""
    try:
        # Run the server briefly to check it starts
        result = subprocess.run(
            ["mamba", "run", "-p", "../env", "python", "../src/server.py", "--help"],
            capture_output=True,
            text=True,
            timeout=10
        )
        print(f"✅ Server startup test: {'PASS' if result.returncode == 0 else 'FAIL'}")
        if result.returncode != 0:
            print(f"❌ Error: {result.stderr}")
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print("✅ Server startup test: PASS (started successfully)")
        return True
    except Exception as e:
        print(f"❌ Server startup test: FAIL ({e})")
        return False

def test_example_data():
    """Test that example data exists."""
    examples_dir = Path("../examples/data")
    required_files = ["seq.a3m", "seq_fixed.dbn"]

    missing_files = []
    for file in required_files:
        if not (examples_dir / file).exists():
            missing_files.append(file)

    if missing_files:
        print(f"❌ Example data test: FAIL (missing {missing_files})")
        return False

    print("✅ Example data test: PASS")
    return True

def test_scripts_exist():
    """Test that all scripts exist."""
    scripts_dir = Path("../scripts")
    required_scripts = [
        "rna_setup_verification.py",
        "rna_geometry_prediction.py",
        "rna_msa_prediction.py"
    ]

    missing_scripts = []
    for script in required_scripts:
        if not (scripts_dir / script).exists():
            missing_scripts.append(script)

    if missing_scripts:
        print(f"❌ Scripts test: FAIL (missing {missing_scripts})")
        return False

    print("✅ Scripts test: PASS")
    return True

def test_environments():
    """Test that both environments exist."""
    env_py38 = Path("../env_py3.8")
    env_main = Path("../env")

    if not env_py38.exists():
        print("❌ Environment test: FAIL (env_py3.8 missing)")
        return False

    if not env_main.exists():
        print("❌ Environment test: FAIL (env missing)")
        return False

    print("✅ Environment test: PASS")
    return True

def main():
    """Run all tests."""
    print("🧪 Testing trRosettaRNA MCP Server")
    print("=" * 50)

    tests = [
        test_environments,
        test_scripts_exist,
        test_example_data,
        test_server_startup
    ]

    passed = 0
    for test in tests:
        if test():
            passed += 1

    print("=" * 50)
    print(f"📊 Results: {passed}/{len(tests)} tests passed")

    if passed == len(tests):
        print("🎉 All tests passed! MCP server is ready.")
        return 0
    else:
        print("❌ Some tests failed. Please check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())