"""Contract tests that --config files actually take effect (BUG-X).

The documented nested layout (``configs/*.json``: model/processing/prediction/
paths/...) must be flattened and merged with precedence
    defaults < config file < explicit CLI flags
Mirrors paperscraper_mcp/tests/test_config_contract.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")  # the CLI contract test runs a real prediction

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from lib.utils import flatten_config, merge_cli_config  # noqa: E402

GEOM = ROOT / "scripts" / "rna_geometry_prediction.py"
SETUP = ROOT / "scripts" / "rna_setup_verification.py"


def _run(args, timeout=300):
    return subprocess.run([sys.executable, *args], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=timeout)


def test_flatten_config_maps_nested_keys():
    flat = flatten_config({
        "_description": "ignored",
        "model": {"dir": "X"},
        "processing": {"max_msa_rows": 7, "cpu_cores": 3, "gpu_id": "-1"},
        "prediction": {"contact_threshold": 0.9},
        "secondary_structure": {"format": "ct"},
        "paths": {"data_dir": "D"},
        "required_files": {"data": ["a"], "model": ["b"]},
        "tests": {"model_loading": {"enabled": True}},
    })
    assert flat == {
        "model_dir": "X", "nrows": 7, "cpu": 3, "gpu": "-1",
        "contact_threshold": 0.9, "ss_format": "ct", "data_dir": "D",
        "required_data_files": ["a"], "required_model_files": ["b"],
        "test_model_loading": True,
    }


def test_merge_precedence_default_config_cli():
    defaults = {"contact_threshold": 0.5, "nrows": 1000}
    file_cfg = {"prediction": {"contact_threshold": 0.9}, "processing": {"max_msa_rows": 7}}
    assert merge_cli_config(file_cfg, {"nrows": None}, defaults=defaults) == {
        "contact_threshold": 0.9, "nrows": 7}
    assert merge_cli_config(file_cfg, {"contact_threshold": 0.1}, defaults=defaults)["contact_threshold"] == 0.1


@pytest.mark.slow
def test_config_threshold_is_applied_end_to_end(tmp_path):
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"prediction": {"contact_threshold": 0.99}}))
    out = tmp_path / "o.npz"
    p = _run([str(GEOM), "--input", "examples/data/seq.a3m",
              "--output", str(out), "--config", str(cfg)])
    assert p.returncode == 0, p.stdout + p.stderr
    assert "Significant contacts (>0.99)" in p.stdout, p.stdout


@pytest.mark.slow
def test_explicit_cli_overrides_config(tmp_path):
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"prediction": {"contact_threshold": 0.99}}))
    out = tmp_path / "o.npz"
    p = _run([str(GEOM), "--input", "examples/data/seq.a3m", "--output", str(out),
              "--config", str(cfg), "--contact_threshold", "0.1"])
    assert p.returncode == 0, p.stdout + p.stderr
    assert "Significant contacts (>0.1)" in p.stdout, p.stdout


def test_setup_config_data_dir_is_applied(tmp_path):
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"paths": {"data_dir": "/nonexistent-dir-xyz"}}))
    p = _run([str(SETUP), "--config", str(cfg)])
    assert "Demo Data Files" in p.stdout
    assert p.returncode == 1, p.stdout + p.stderr
