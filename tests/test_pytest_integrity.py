"""Guard against pytest suites that cannot fail (BUG-Q).

The legacy suites used ``return <bool>`` instead of ``assert``, so pytest
reported PASSED no matter what. This test builds a deliberately broken
copy of the repo (missing env_py3.8, scripts and example data) and checks
that collecting tests/test_mcp.py there FAILS.
"""
import shutil
import subprocess
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent


def test_mcp_suite_fails_on_broken_repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "env").mkdir(parents=True)
    (repo / "scripts").mkdir()
    (repo / "examples" / "data").mkdir(parents=True)
    # Intentionally do NOT create env_py3.8 or the documented scripts/data.
    shutil.copytree(TESTS, repo / "tests")

    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(repo / "tests" / "test_mcp.py"), "-q",
         "-p", "no:cacheprovider"],
        cwd=str(repo), capture_output=True, text=True, timeout=180,
    )
    assert proc.returncode != 0, (
        "test_mcp.py reported success on a broken repo (false positive).\n"
        f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
