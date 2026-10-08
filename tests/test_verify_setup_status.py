"""Regression test for verify_rna_setup's aggregate status (BUG-T).

The tool returned {"status": "success"} even when the verification summary
said success=false, so a client checking `status` treated a failed setup as
healthy (R17: an aggregator must distinguish "ran" from "succeeded").
"""
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


def _fake_module(summary):
    mod = types.ModuleType("rna_setup_verification")
    mod.run_rna_setup_verification = lambda **kwargs: {"summary": summary, "results": {}}
    return mod


def test_status_error_when_summary_fails(monkeypatch):
    monkeypatch.setitem(sys.modules, "rna_setup_verification",
                        _fake_module({"success": False, "passed": 3, "total": 5}))
    out = server.verify_rna_setup(test_model_loading=False)
    assert out["status"] == "error", out
    assert "error" in out


def test_status_success_when_summary_passes(monkeypatch):
    monkeypatch.setitem(sys.modules, "rna_setup_verification",
                        _fake_module({"success": True, "passed": 6, "total": 6}))
    out = server.verify_rna_setup(test_model_loading=True)
    assert out["status"] == "success", out
    assert "summary" in out


def test_test_model_loading_is_forwarded(monkeypatch):
    """BUG-V: the flag must be passed as a kwarg, not buried in config."""
    captured = {}

    def fake_runner(config=None, **kwargs):
        captured["config"] = config
        captured["kwargs"] = kwargs
        return {"summary": {"success": True, "passed": 6, "total": 6}, "results": {}}

    mod = types.ModuleType("rna_setup_verification")
    mod.run_rna_setup_verification = fake_runner
    monkeypatch.setitem(sys.modules, "rna_setup_verification", mod)

    server.verify_rna_setup(test_model_loading=True, verbose=True)
    assert captured["kwargs"].get("test_model_loading") is True, captured
