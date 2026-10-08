"""Regression test for sync tool payload serialisation (BUG-W).

With torch present in ./env, predict_rna_geometry returned numpy arrays.
FastMCP requires structured (JSON-serialisable) content for a tool that has
an output schema, so the call failed with:
  RuntimeError: Tool predict_rna_geometry has an output schema but did not
  return structured content
"""
import json
import sys
import types
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


def test_jsonable_converts_numpy():
    out = server._jsonable({"a": np.array([1, 2]), "b": np.float32(1.5),
                            "c": {"d": np.int64(3)}, "e": [np.array([9])]})
    json.dumps(out)  # must not raise
    assert out["a"] == [1, 2]
    assert out["b"] == 1.5
    assert out["c"]["d"] == 3


def test_predict_geometry_payload_is_serialisable(monkeypatch):
    fake = types.ModuleType("rna_geometry_prediction")
    fake.run_rna_geometry_prediction = lambda **kw: {
        "predictions": {"contact": np.zeros((3, 3), dtype="float32"),
                        "distance": {"P": np.ones((3, 3), dtype="float32")}},
        "output_file": "x.npz",
        "metadata": {"n": np.int64(3)},
    }
    monkeypatch.setitem(sys.modules, "rna_geometry_prediction", fake)

    out = server.predict_rna_geometry("examples/data/seq.a3m", "x.npz")
    assert out["status"] == "success"
    blob = json.dumps(out)  # must not raise
    assert len(blob) < 500_000, f"payload too large: {len(blob)} bytes"
    assert sorted(out["distance_keys"]) == ["P"]


def test_predict_msa_payload_is_serialisable(monkeypatch):
    fake = types.ModuleType("rna_msa_prediction")
    fake.run_rna_msa_prediction = lambda **kw: {
        "predictions": {"contact": np.zeros((2, 2), dtype="float32")},
        "output_file": "y.npz",
        "metadata": {},
    }
    monkeypatch.setitem(sys.modules, "rna_msa_prediction", fake)

    out = server.predict_rna_with_msa("examples/data/seq.a3m", "examples/data/seq_fixed.dbn", "y.npz")
    assert out["status"] == "success"
    blob = json.dumps(out)
    assert len(blob) < 500_000, f"payload too large: {len(blob)} bytes"


def test_predict_rejects_non_a3m_input():
    """BUG-Y: predict tools must enforce the same .a3m contract as validate_*."""
    out = server.predict_rna_geometry("examples/data/seq.fasta", None)
    assert out["status"] == "error" and ".a3m" in out["error"], out


def test_predict_msa_rejects_bad_ss_extension():
    out = server.predict_rna_with_msa("examples/data/seq.a3m", "examples/data/seq.pdb", None)
    assert out["status"] == "error" and ".dbn" in out["error"], out
