#!/usr/bin/env python3
"""Mock tests for the trRosettaRNA MCP job/tool layer.

Converted from return-style to assert-based (BUG-Q) so pytest can actually
fail, and renamed from ``mock_tool_tests.py`` so the default test discovery
pattern (``test_*.py``) collects it.
"""
import json
import sys
import uuid
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from jobs.manager import job_manager  # noqa: E402

EXAMPLES = ROOT / "examples" / "data"


def test_validate_input_files():
    """Example inputs exist and are non-empty."""
    input_file = EXAMPLES / "seq.a3m"
    ss_file = EXAMPLES / "seq_fixed.dbn"
    assert input_file.exists(), f"missing {input_file}"
    assert ss_file.exists(), f"missing {ss_file}"
    assert input_file.stat().st_size > 0


def test_get_example_data_info():
    """The example data directory lists the documented files."""
    assert EXAMPLES.is_dir(), f"missing {EXAMPLES}"
    names = {p.name for p in EXAMPLES.iterdir() if p.is_file()}
    assert {"seq.a3m", "seq_fixed.dbn"} <= names, f"unexpected files: {sorted(names)}"


def test_submit_workflow():
    """submit -> status -> result lifecycle over the job manager."""
    job_id = str(uuid.uuid4())[:8]
    job_dir = ROOT / "jobs" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    metadata_file = job_dir / "metadata.json"

    metadata = {
        "job_id": job_id,
        "job_name": "test_job",
        "status": "pending",
        "submitted_at": "2024-01-01T12:00:00",
        "started_at": None,
        "completed_at": None,
        "error": None,
    }
    metadata_file.write_text(json.dumps(metadata, indent=2))

    status_result = job_manager.get_job_status(job_id)
    assert status_result.get("status") == "pending", status_result

    metadata["status"] = "completed"
    metadata["completed_at"] = "2024-01-01T12:05:00"
    metadata_file.write_text(json.dumps(metadata, indent=2))
    np.savez(job_dir / "result.npz", test_data=np.array([1, 2, 3]))

    result_result = job_manager.get_job_result(job_id)
    assert result_result.get("status") == "success", result_result
    assert result_result["result"]["file_size"] > 0


def test_job_management():
    """list_jobs returns a successful payload with a jobs list."""
    jobs_list = job_manager.list_jobs()
    assert jobs_list.get("status") == "success", jobs_list
    assert isinstance(jobs_list.get("jobs"), list)


def test_error_handling():
    """A non-existent job must be reported as an error, not silently pass."""
    result = job_manager.get_job_status("does-not-exist-xyz")
    assert result.get("status") == "error", result


def main():
    """Run the mock checks as a standalone script (kept for compatibility)."""
    checks = [
        test_validate_input_files,
        test_get_example_data_info,
        test_submit_workflow,
        test_job_management,
        test_error_handling,
    ]
    passed = 0
    for check in checks:
        try:
            check()
            passed += 1
            print(f"PASS: {check.__name__}")
        except AssertionError as e:
            print(f"FAIL: {check.__name__} ({e})")
    print(f"Passed: {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
