"""Shared utilities for trRosettaRNA MCP server."""

from pathlib import Path
from typing import Dict, Any, List, Optional
import os
import sys

def get_package_manager() -> str:
    """Determine whether to use mamba or conda."""
    if os.system("command -v mamba >/dev/null 2>&1") == 0:
        return "mamba"
    else:
        return "conda"

def get_conda_env_path() -> Path:
    """Get path to the conda environment."""
    return Path(__file__).parent.parent / "env_py3.8"

def validate_file_format(file_path: str, expected_extensions: List[str]) -> Dict[str, Any]:
    """Validate file exists and has expected format."""
    path = Path(file_path)

    if not path.exists():
        return {"valid": False, "error": f"File not found: {file_path}"}

    if path.suffix not in expected_extensions:
        return {
            "valid": False,
            "error": f"Expected {', '.join(expected_extensions)} format, got {path.suffix}"
        }

    try:
        size = path.stat().st_size
        if size == 0:
            return {"valid": False, "error": "File is empty"}

        return {"valid": True, "size": size, "format": path.suffix}
    except Exception as e:
        return {"valid": False, "error": str(e)}

def format_error_response(error: Exception) -> Dict[str, Any]:
    """Format exception as standardized error response."""
    if isinstance(error, FileNotFoundError):
        return {"status": "error", "error": f"File not found: {error}"}
    elif isinstance(error, ValueError):
        return {"status": "error", "error": f"Invalid input: {error}"}
    else:
        return {"status": "error", "error": str(error)}

def get_script_path(script_name: str) -> str:
    """Get full path to script in scripts directory."""
    scripts_dir = Path(__file__).parent.parent / "scripts"
    return str(scripts_dir / f"{script_name}.py")