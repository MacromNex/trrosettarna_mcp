"""Regression tests for tests/run_integration_tests.py (BUG-K).

BUG-K: the runner always exited 0 (even when every check failed) and its
Claude-connection assertion hard-coded U+2713 "✓ Connected", so a real
U+2714 "✔ Connected" line was reported as a failure.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

RUNNER = Path(__file__).resolve().parent / "run_integration_tests.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("run_integration_tests", RUNNER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_server_connected_accepts_both_marks():
    mod = _load_runner()
    assert mod.server_is_connected("trRosettaRNA_v1_1: python x - ✓ Connected") is True
    assert mod.server_is_connected("trRosettaRNA_v1_1: python x - ✔ Connected") is True


def test_server_connected_rejects_failure_and_missing():
    mod = _load_runner()
    assert mod.server_is_connected("trRosettaRNA_v1_1: python x - Failed to connect") is False
    assert mod.server_is_connected("other_server: python x - ✔ Connected") is False
    assert mod.server_is_connected("") is False


def test_runner_exits_nonzero_when_all_checks_fail(tmp_path):
    """Run the runner from an empty dir so every check fails; exit must be != 0."""
    proc = subprocess.run(
        [sys.executable, str(RUNNER)],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode != 0, (
        f"runner exited 0 despite all checks failing.\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
