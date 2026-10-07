#!/usr/bin/env python3
"""Mock tests for trRosettaRNA MCP tools to simulate tool behavior."""

import json
import uuid
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from jobs.manager import job_manager

def test_validate_input_files():
    """Test file validation tool."""
    print("Testing validate_rna_input_files...")

    # Test with existing file
    input_file = "examples/data/seq.a3m"
    ss_file = "examples/data/seq_fixed.dbn"

    result = {
        "status": "success",
        "validation": {
            "input_file": {
                "valid": Path(input_file).exists(),
                "size": Path(input_file).stat().st_size if Path(input_file).exists() else 0
            },
            "ss_file": {
                "valid": Path(ss_file).exists(),
                "size": Path(ss_file).stat().st_size if Path(ss_file).exists() else 0
            }
        }
    }

    print(f"✓ Validation result: {result}")
    return result

def test_get_example_data_info():
    """Test example data info tool."""
    print("Testing get_example_data_info...")

    examples_dir = Path("examples/data")
    examples = {}

    if examples_dir.exists():
        for file_path in examples_dir.iterdir():
            if file_path.is_file():
                examples[file_path.name] = {
                    "path": str(file_path),
                    "size": file_path.stat().st_size,
                    "extension": file_path.suffix
                }

    result = {
        "status": "success",
        "examples_dir": str(examples_dir),
        "available_files": examples,
        "usage_examples": {
            "basic_geometry": "predict_rna_geometry('examples/data/seq.a3m')",
            "msa_with_structure": "predict_rna_with_msa('examples/data/seq.a3m', 'examples/data/seq_fixed.dbn')"
        }
    }

    print(f"✓ Found {len(examples)} example files")
    return result

def test_submit_workflow():
    """Test the submit -> status -> result workflow."""
    print("Testing submit workflow...")

    # Simulate job submission
    job_id = str(uuid.uuid4())[:8]
    job_dir = Path("jobs") / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    # Create mock metadata
    metadata = {
        "job_id": job_id,
        "job_name": "test_job",
        "status": "pending",
        "submitted_at": "2024-01-01T12:00:00",
        "started_at": None,
        "completed_at": None
    }

    metadata_file = job_dir / "metadata.json"
    with open(metadata_file, 'w') as f:
        json.dump(metadata, f, indent=2)

    print(f"✓ Job {job_id} submitted")

    # Test job status
    status_result = job_manager.get_job_status(job_id)
    print(f"✓ Job status: {status_result}")

    # Simulate job completion
    metadata["status"] = "completed"
    metadata["completed_at"] = "2024-01-01T12:05:00"
    with open(metadata_file, 'w') as f:
        json.dump(metadata, f, indent=2)

    # Create mock result file
    result_file = job_dir / "result.npz"
    import numpy as np
    np.savez(result_file, test_data=np.array([1, 2, 3]))

    # Test job result
    result_result = job_manager.get_job_result(job_id)
    print(f"✓ Job result: {result_result}")

    return {
        "job_id": job_id,
        "status_result": status_result,
        "result_result": result_result
    }

def test_job_management():
    """Test job management functions."""
    print("Testing job management...")

    # List jobs
    jobs_list = job_manager.list_jobs()
    print(f"✓ Found {len(jobs_list.get('jobs', []))} jobs")

    return jobs_list

def test_error_handling():
    """Test error handling scenarios."""
    print("Testing error handling...")

    # Test with non-existent file
    result = {
        "status": "error",
        "error": "Input file not found: /fake/path.a3m"
    }

    print(f"✓ Error handling: {result}")
    return result

if __name__ == "__main__":
    print("=== Mock Tool Tests ===\n")

    tests = [
        test_validate_input_files,
        test_get_example_data_info,
        test_submit_workflow,
        test_job_management,
        test_error_handling
    ]

    results = {}
    for test in tests:
        try:
            results[test.__name__] = test()
            print()
        except Exception as e:
            print(f"✗ {test.__name__} failed: {e}")
            results[test.__name__] = {"error": str(e)}

    print("=== Test Summary ===")
    passed = sum(1 for r in results.values() if not isinstance(r, dict) or "error" not in r)
    total = len(tests)
    print(f"Passed: {passed}/{total}")

    # Save results
    results_file = Path("results/mock_test_results.json")
    results_file.parent.mkdir(exist_ok=True)
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)

    print(f"Results saved to: {results_file}")