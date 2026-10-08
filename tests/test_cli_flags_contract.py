"""CLI flag contract tests (BUG-AA: --ss_format, BUG-AB: --verbose).

- rna_msa_prediction.py must honour --ss_format (it was silently ignored,
  so a .prob file was always parsed as dot-bracket).
- rna_setup_verification.py --verbose must actually change the output.
"""
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")  # the ss_format case runs a real prediction

ROOT = Path(__file__).resolve().parent.parent
MSA = ROOT / "scripts" / "rna_msa_prediction.py"
SETUP = ROOT / "scripts" / "rna_setup_verification.py"


def _run(args, timeout=300):
    return subprocess.run([sys.executable, *args], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=timeout)


@pytest.mark.slow
def test_msa_ss_format_is_honoured(tmp_path):
    # seq.prob is a SPOT-RNA probability matrix: parsing it as dot-bracket fails.
    default = _run([str(MSA), "--input", "examples/data/seq.a3m",
                    "--ss_file", "examples/data/seq.prob",
                    "--output", str(tmp_path / "d.npz")])
    assert default.returncode != 0, default.stdout

    explicit = _run([str(MSA), "--input", "examples/data/seq.a3m",
                     "--ss_file", "examples/data/seq.prob", "--ss_format", "spot_prob",
                     "--output", str(tmp_path / "s.npz")])
    assert explicit.returncode == 0, explicit.stdout + explicit.stderr


def test_setup_verbose_changes_output():
    quiet = _run([str(SETUP)])
    loud = _run([str(SETUP), "--verbose"])
    assert quiet.returncode == 0 and loud.returncode == 0
    assert "TEST:" not in quiet.stdout
    assert loud.stdout.count("TEST:") >= 5
    assert len(loud.stdout) > len(quiet.stdout)
