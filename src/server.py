"""MCP Server for trRosettaRNA_v1.1

Provides both synchronous and asynchronous (submit) APIs for RNA structure prediction tools.
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List, Union, Dict, Any
import sys
import os

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager

# Create MCP server
mcp = FastMCP("trRosettaRNA_v1.1")

def _jsonable(obj):
    """Recursively convert numpy arrays/scalars to JSON-serialisable types.

    FastMCP 4.x requires a tool that declares an output schema to return
    structured (JSON-serialisable) content (BUG-W).
    """
    import numpy as _np

    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, _np.ndarray):
        return obj.tolist()
    if isinstance(obj, _np.generic):
        return obj.item()
    return obj


def _prediction_payload(result: dict) -> dict:
    """Compact, JSON-serialisable payload for sync prediction tools (BUG-W).

    The full per-atom distance distributions (49x49x38 per key, ~15 MB as
    JSON) stay in the output NPZ; inline we return the contact map plus
    metadata, and list the available distance keys.
    """
    import numpy as _np

    preds = result.get("predictions", {}) or {}
    contact = preds.get("contact")
    distance = preds.get("distance") or {}
    return {
        "status": "success",
        "output_file": result.get("output_file"),
        "metadata": _jsonable(result.get("metadata", {})),
        "predictions": {
            "contact": _np.round(_np.asarray(contact), 4).tolist()
            if contact is not None else None,
        },
        "distance_keys": sorted(distance.keys()) if isinstance(distance, dict) else [],
        "note": "Full distance distributions are stored in output_file (.npz).",
    }


# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Synchronous Tools (for fast operations < 10 min)
# ==============================================================================

@mcp.tool()
def verify_rna_setup(
    test_model_loading: bool = False,
    verbose: bool = False
) -> dict:
    """
    Verify trRosettaRNA setup and environment compatibility (fast operation).

    This tool checks if the trRosettaRNA environment is properly configured,
    validates required files, and optionally tests model loading.

    Args:
        test_model_loading: Whether to test loading ML models
        verbose: Enable detailed output

    Returns:
        Dictionary with verification results and test summary

    Example:
        verify_rna_setup(test_model_loading=True, verbose=True)
    """
    try:
        from rna_setup_verification import run_rna_setup_verification

        # `test_model_loading` is a signal for run_rna_setup_verification's
        # **kwargs gate, not a config field (BUG-V: it was ignored when placed
        # in `config`, so the model-loading test never ran).
        result = run_rna_setup_verification(
            config={"verbose": verbose},
            test_model_loading=test_model_loading,
        )
        # R17: distinguish "the check ran" from "the check succeeded".
        summary = result.get("summary", {}) if isinstance(result, dict) else {}
        ok = bool(summary.get("success"))
        payload = {"status": "success" if ok else "error", **result}
        if not ok:
            payload["error"] = (
                f"setup verification failed: {summary.get('passed')}/"
                f"{summary.get('total')} checks passed"
            )
        return payload
    except Exception as e:
        return {"status": "error", "error": str(e)}

@mcp.tool()
def predict_rna_geometry(
    input_file: str,
    output_file: Optional[str] = None
) -> dict:
    """
    Predict RNA geometry from multiple sequence alignment (fast operation).

    This tool performs basic RNA geometry prediction from MSA without 3D folding.
    Suitable for generating input for downstream 3D folding pipelines.

    Args:
        input_file: Path to input MSA file (.a3m format)
        output_file: Optional path to save predictions (.npz format)

    Returns:
        Dictionary with geometry predictions and output file path

    Example:
        predict_rna_geometry("examples/data/seq.a3m", "results/geometries.npz")
    """
    try:
        from rna_geometry_prediction import run_rna_geometry_prediction

        # Validate input file exists
        input_path = Path(input_file)
        if not input_path.exists():
            return {"status": "error", "error": f"Input file not found: {input_file}"}
        if input_path.suffix != ".a3m":
            return {"status": "error", "error": "Expected .a3m format"}

        result = run_rna_geometry_prediction(
            input_file=input_file,
            output_file=output_file
        )
        return _prediction_payload(result)
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

@mcp.tool()
def predict_rna_with_msa(
    input_file: str,
    ss_file: str,
    output_file: Optional[str] = None
) -> dict:
    """
    Predict RNA structure using MSA and secondary structure constraints (fast operation).

    This tool performs MSA-based RNA structure prediction with custom secondary
    structure constraints, providing enhanced accuracy through evolutionary information.

    Args:
        input_file: Path to input MSA file (.a3m format)
        ss_file: Path to secondary structure file (.dbn, .ct, or .prob format)
        output_file: Optional path to save predictions (.npz format)

    Returns:
        Dictionary with structure predictions and output file path

    Example:
        predict_rna_with_msa("examples/data/seq.a3m", "examples/data/seq_fixed.dbn", "results/predictions.npz")
    """
    try:
        from rna_msa_prediction import run_rna_msa_prediction

        # Validate input files exist
        input_path = Path(input_file)
        ss_path = Path(ss_file)

        if not input_path.exists():
            return {"status": "error", "error": f"Input file not found: {input_file}"}
        if input_path.suffix != ".a3m":
            return {"status": "error", "error": "Expected .a3m format"}
        if not ss_path.exists():
            return {"status": "error", "error": f"Secondary structure file not found: {ss_file}"}
        if ss_path.suffix not in (".dbn", ".ct", ".prob"):
            return {"status": "error", "error": "Expected .dbn, .ct, or .prob format"}

        result = run_rna_msa_prediction(
            input_file=input_file,
            ss_file=ss_file,
            output_file=output_file
        )
        return _prediction_payload(result)
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Submit Tools (for long-running operations or batch processing)
# ==============================================================================

@mcp.tool()
def submit_rna_geometry_prediction(
    input_file: str,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit RNA geometry prediction for background processing.

    Use this for batch processing or when you want to run predictions in the background.
    Returns a job_id for tracking. Use get_job_status() to monitor progress.

    Args:
        input_file: Path to input MSA file (.a3m format)
        output_dir: Directory to save outputs
        job_name: Optional name for the job (for easier tracking)

    Returns:
        Dictionary with job_id for tracking. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results when completed
        - get_job_log(job_id) to see execution logs

    Example:
        submit_rna_geometry_prediction("examples/data/seq.a3m", "results/", "geometry_job")
    """
    script_path = str(SCRIPTS_DIR / "rna_geometry_prediction.py")

    # Validate input file exists
    if not Path(input_file).exists():
        return {"status": "error", "error": f"Input file not found: {input_file}"}

    return job_manager.submit_job(
        script_path=script_path,
        args={
            "input": input_file,
            "output_dir": output_dir
        },
        job_name=job_name or f"geometry_{Path(input_file).stem}"
    )

@mcp.tool()
def submit_rna_msa_prediction(
    input_file: str,
    ss_file: str,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit MSA-based RNA prediction for background processing.

    Use this for batch processing or when you want to run predictions in the background.
    Returns a job_id for tracking.

    Args:
        input_file: Path to input MSA file (.a3m format)
        ss_file: Path to secondary structure file (.dbn, .ct, or .prob format)
        output_dir: Directory to save outputs
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the prediction job

    Example:
        submit_rna_msa_prediction("examples/data/seq.a3m", "examples/data/seq_fixed.dbn", "results/", "msa_job")
    """
    script_path = str(SCRIPTS_DIR / "rna_msa_prediction.py")

    # Validate input files exist
    if not Path(input_file).exists():
        return {"status": "error", "error": f"Input file not found: {input_file}"}
    if not Path(ss_file).exists():
        return {"status": "error", "error": f"Secondary structure file not found: {ss_file}"}

    return job_manager.submit_job(
        script_path=script_path,
        args={
            "input": input_file,
            "ss_file": ss_file,
            "output_dir": output_dir
        },
        job_name=job_name or f"msa_{Path(input_file).stem}"
    )

@mcp.tool()
def submit_batch_rna_prediction(
    input_files: List[str],
    prediction_type: str = "geometry",
    ss_files: Optional[List[str]] = None,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch RNA prediction for multiple files.

    Processes multiple RNA sequence files in a single job. Suitable for:
    - Processing many MSA files at once
    - Large-scale RNA structure prediction
    - Parallel processing of independent sequences

    Args:
        input_files: List of MSA file paths (.a3m format) to process
        prediction_type: Type of prediction ("geometry" or "msa")
        ss_files: List of secondary structure files (required if prediction_type="msa")
        output_dir: Directory to save all outputs
        job_name: Optional name for the batch job

    Returns:
        Dictionary with job_id for tracking the batch job

    Example:
        submit_batch_rna_prediction(["file1.a3m", "file2.a3m"], "geometry", output_dir="results/batch/")
        submit_batch_rna_prediction(["file1.a3m", "file2.a3m"], "msa", ["file1.dbn", "file2.dbn"])
    """
    # Validate inputs
    if prediction_type not in ["geometry", "msa"]:
        return {"status": "error", "error": "prediction_type must be 'geometry' or 'msa'"}

    if prediction_type == "msa" and not ss_files:
        return {"status": "error", "error": "ss_files required when prediction_type='msa'"}

    if prediction_type == "msa" and len(input_files) != len(ss_files):
        return {"status": "error", "error": "Number of input_files must match ss_files for MSA prediction"}

    # Validate files exist
    for file in input_files:
        if not Path(file).exists():
            return {"status": "error", "error": f"Input file not found: {file}"}

    if ss_files:
        for file in ss_files:
            if not Path(file).exists():
                return {"status": "error", "error": f"Secondary structure file not found: {file}"}

    # Create batch script arguments
    if prediction_type == "geometry":
        script_path = str(SCRIPTS_DIR / "rna_geometry_prediction.py")
        args = {
            "batch_inputs": ",".join(input_files),
            "output_dir": output_dir
        }
    else:  # msa
        script_path = str(SCRIPTS_DIR / "rna_msa_prediction.py")
        args = {
            "batch_inputs": ",".join(input_files),
            "batch_ss_files": ",".join(ss_files),
            "output_dir": output_dir
        }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"batch_{prediction_type}_{len(input_files)}_files"
    )

# ==============================================================================
# Utility Tools
# ==============================================================================

@mcp.tool()
def validate_rna_input_files(
    input_file: str,
    ss_file: Optional[str] = None
) -> dict:
    """
    Validate RNA input files for format and content.

    Args:
        input_file: Path to MSA file to validate
        ss_file: Optional path to secondary structure file to validate

    Returns:
        Dictionary with validation results for each file
    """
    results = {}

    # Validate MSA file
    input_path = Path(input_file)
    if not input_path.exists():
        results["input_file"] = {"valid": False, "error": "File not found"}
    elif input_path.suffix != ".a3m":
        results["input_file"] = {"valid": False, "error": "Expected .a3m format"}
    else:
        try:
            # Basic format check
            with open(input_path) as f:
                content = f.read()
                if not content.strip():
                    results["input_file"] = {"valid": False, "error": "File is empty"}
                elif not content.startswith(">"):
                    results["input_file"] = {"valid": False, "error": "Not a valid FASTA/A3M format"}
                else:
                    results["input_file"] = {"valid": True, "size": len(content)}
        except Exception as e:
            results["input_file"] = {"valid": False, "error": str(e)}

    # Validate SS file if provided
    if ss_file:
        ss_path = Path(ss_file)
        if not ss_path.exists():
            results["ss_file"] = {"valid": False, "error": "File not found"}
        elif ss_path.suffix not in [".dbn", ".ct", ".prob"]:
            results["ss_file"] = {"valid": False, "error": "Expected .dbn, .ct, or .prob format"}
        else:
            try:
                with open(ss_path) as f:
                    content = f.read()
                    if not content.strip():
                        results["ss_file"] = {"valid": False, "error": "File is empty"}
                    else:
                        results["ss_file"] = {"valid": True, "size": len(content), "format": ss_path.suffix}
            except Exception as e:
                results["ss_file"] = {"valid": False, "error": str(e)}

    return {"status": "success", "validation": results}

@mcp.tool()
def get_example_data_info() -> dict:
    """
    Get information about available example datasets for testing.

    Returns:
        Dictionary with example files and their descriptions
    """
    examples_dir = MCP_ROOT / "examples" / "data"

    if not examples_dir.exists():
        return {"status": "error", "error": "Examples directory not found"}

    examples = {}
    for file_path in examples_dir.iterdir():
        if file_path.is_file():
            examples[file_path.name] = {
                "path": str(file_path),
                "size": file_path.stat().st_size,
                "extension": file_path.suffix,
                "description": _get_file_description(file_path.name)
            }

    return {
        "status": "success",
        "examples_dir": str(examples_dir),
        "available_files": examples,
        "usage_examples": {
            "basic_geometry": "predict_rna_geometry('examples/data/seq.a3m')",
            "msa_with_structure": "predict_rna_with_msa('examples/data/seq.a3m', 'examples/data/seq_fixed.dbn')",
            "setup_check": "verify_rna_setup(test_model_loading=True)"
        }
    }

def _get_file_description(filename: str) -> str:
    """Get description for example data files."""
    descriptions = {
        "seq.a3m": "Multiple sequence alignment for RNA sequence",
        "seq.fasta": "Single RNA sequence in FASTA format",
        "seq.dbn": "Secondary structure in dot-bracket notation",
        "seq_fixed.dbn": "Fixed secondary structure constraints",
        "seq.ct": "Secondary structure in CT format",
        "seq.prob": "Base-pair probabilities"
    }
    return descriptions.get(filename, "Example data file")

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    mcp.run()