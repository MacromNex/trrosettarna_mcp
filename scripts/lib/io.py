"""
Shared I/O functions for trRosettaRNA MCP scripts.

These functions are extracted and simplified from the trRosettaRNA repository
to provide file loading/saving capabilities with minimal dependencies.
"""

import json
import numpy as np
from pathlib import Path
from typing import Union, Any, Dict


def load_json(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Load JSON configuration file."""
    with open(file_path, 'r') as f:
        return json.load(f)


def save_json(data: Dict[str, Any], file_path: Union[str, Path]) -> None:
    """Save data to JSON file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)


def save_npz(data: Dict[str, Any], file_path: Union[str, Path]) -> None:
    """Save data to compressed NPZ file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(file_path, **data)


def load_npz(file_path: Union[str, Path]) -> Dict[str, np.ndarray]:
    """Load NPZ file."""
    npz_file = np.load(file_path)
    return dict(npz_file)


def read_text_file(file_path: Union[str, Path]) -> str:
    """Read text file contents."""
    with open(file_path, 'r') as f:
        return f.read()


def write_text_file(content: str, file_path: Union[str, Path]) -> None:
    """Write content to text file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        f.write(content)