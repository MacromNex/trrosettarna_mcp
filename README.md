# trRosettaRNA v1.1 MCP

> RNA 3D structure prediction from multiple sequence alignments using transformer networks and Rosetta energy minimization

## Table of Contents
- [Overview](#overview)
- [Installation](#installation)
- [Local Usage (Scripts)](#local-usage-scripts)
- [MCP Server Installation](#mcp-server-installation)
- [Using with Claude Code](#using-with-claude-code)
- [Using with Gemini CLI](#using-with-gemini-cli)
- [Available Tools](#available-tools)
- [Examples](#examples)
- [Demo Data](#demo-data)
- [Configuration Files](#configuration-files)
- [Troubleshooting](#troubleshooting)

## Overview

trRosettaRNA v1.1 MCP provides RNA structure prediction capabilities through both standalone scripts and Model Control Protocol (MCP) tools. This implementation combines transformer-based neural networks for contact prediction with Rosetta energy minimization for 3D structure generation.

### Features
- **MSA-based prediction**: Leverages multiple sequence alignments for enhanced accuracy
- **Secondary structure constraints**: Supports dot-bracket, CT, and SPOT-RNA probability formats
- **Geometry prediction**: Fast contact map and distance prediction without 3D folding
- **Background processing**: Long-running jobs with progress tracking
- **Batch processing**: Handle multiple RNA sequences in parallel
- **Dual environment**: Optimized for both MCP integration and legacy dependencies

### Directory Structure
```
./
├── README.md               # This file
├── env/                    # Main conda environment (Python 3.10, MCP server)
├── env_py3.8/             # Legacy environment (Python 3.8, PyTorch 1.13.1 CPU)
├── src/
│   └── server.py           # MCP server with 13 tools
├── scripts/
│   ├── rna_geometry_prediction.py      # Basic RNA geometry prediction
│   ├── rna_msa_prediction.py          # MSA-based prediction with constraints
│   ├── rna_setup_verification.py      # Environment verification
│   └── lib/                           # Shared utilities
├── examples/
│   └── data/               # Demo data (seq.a3m, seq.dbn, etc.)
├── configs/                # Configuration templates
├── jobs/                   # Background job execution
└── repo/                   # Original trRosettaRNA repository
```

---

## Installation

### Prerequisites
- Conda or Mamba (mamba recommended for faster installation)
- Python 3.10+ (for MCP server)
- Python 3.8 (for trRosettaRNA scripts)
- CUDA-capable GPU + a CUDA build of PyTorch (optional; the shipped `env_py3.8` is CPU-only)

### Quick Setup

The easiest way to set up the environment is using the provided setup script:

```bash
cd trrosettarna_mcp
bash quick_setup.sh
```

This will automatically create both environments and install all dependencies.

### Manual Installation (Alternative)

If you prefer manual installation (dual environment setup required):

```bash
# Create main MCP environment (Python 3.10)
mamba create -p ./env python=3.10 pip -y
mamba activate ./env
# numpy<2 is required by the CPU PyTorch 1.13 runtime
pip install fastmcp loguru click pandas "numpy<2" tqdm
# CPU-only PyTorch + einops so the synchronous MCP tools work in-process
pip install --index-url https://download.pytorch.org/whl/cpu "torch==1.13.1"
pip install "einops==0.8.0"

# Create legacy environment for trRosettaRNA (Python 3.8)
mamba env create -f repo/trRosettaRNA_v1.1/linux.yml -p ./env_py3.8
mamba run -p ./env_py3.8 pip install einops
```

---

## External Dependencies (not tracked in this repository)

The trRosettaRNA source tree and model weights are intentionally **not**
tracked here (they are gitignored and excluded from the private mirror):

- `repo/trRosettaRNA_v1.1/` — upstream source; required for `network.*` imports
- `examples/params/model_1/` — model weights (`model_1.pth.tar`, ~40 MB)

After a fresh clone, provide those paths before running the scripts. Locally
they are wired up with `examples/params -> ../repo/trRosettaRNA_v1.1/params`.

## Local Usage (Scripts)

You can use the scripts directly without MCP for local processing.

### Available Scripts

| Script | Description | Example |
|--------|-------------|---------|
| `scripts/rna_geometry_prediction.py` | Basic RNA geometry prediction from MSA | See below |
| `scripts/rna_msa_prediction.py` | MSA-based prediction with secondary structure constraints | See below |
| `scripts/rna_setup_verification.py` | Environment and setup verification | See below |

### Script Examples

#### RNA Geometry Prediction

```bash
# Activate legacy environment
mamba activate ./env_py3.8

# Run geometry prediction
python scripts/rna_geometry_prediction.py \
  --input examples/data/seq.a3m \
  --output results/geometries.npz
```

**Parameters:**
- `--input, -i`: Path to MSA file (.a3m format) (required)
- `--output, -o`: Output file path (.npz format) (optional)

#### MSA-based Prediction with Constraints

```bash
python scripts/rna_msa_prediction.py \
  --input examples/data/seq.a3m \
  --ss_file examples/data/seq_fixed.dbn \
  --output results/predictions.npz
```

**Parameters:**
- `--input, -i`: Path to MSA file (.a3m format) (required)
- `--ss_file, -ss`: Path to secondary structure file (.dbn/.ct/.prob) (required)
- `--output, -o`: Output file path (.npz format) (optional)

#### Setup Verification

```bash
python scripts/rna_setup_verification.py \
  --test_model_loading \
  --verbose
```

**Parameters:**
- `--test_model_loading`: Whether to test loading ML models (optional)
- `--verbose`: Enable detailed output (optional)

---

## MCP Server Installation

### Option 1: Using fastmcp (Recommended)

```bash
# Install MCP server for Claude Code
fastmcp install claude-code src/server.py --name trRosettaRNA_v1_1
```

> `fastmcp install` requires `uv`. If `uv` is unavailable, use Option 2
> (`claude mcp add`) with the project environment.

### Option 2: Manual Installation for Claude Code

```bash
# Add MCP server to Claude Code
claude mcp add trRosettaRNA_v1_1 -- $(pwd)/env/bin/python $(pwd)/src/server.py

# Verify installation
claude mcp list
```

### Option 3: Configure via project `.mcp.json`

Claude Code does not read `mcpServers` from `~/.claude/settings.json`. Add the
entry to `.mcp.json` at the repository root, then approve the server once in
Claude Code:

```json
{
  "mcpServers": {
    "trRosettaRNA_v1_1": {
      "command": "/path/to/trrosettarna_mcp/env/bin/python",
      "args": ["/path/to/trrosettarna_mcp/src/server.py"]
    }
  }
}
```

---

## Using with Claude Code

After installing the MCP server, you can use it directly in Claude Code.

### Quick Start

```bash
# Start Claude Code
claude
```

### Example Prompts

#### Tool Discovery
```
What tools are available from trRosettaRNA_v1_1?
```

#### Basic Usage
```
Use predict_rna_geometry with input file @examples/data/seq.a3m
```

#### With Secondary Structure Constraints
```
Run predict_rna_with_msa on @examples/data/seq.a3m using structure @examples/data/seq_fixed.dbn
```

#### Long-Running Tasks (Submit API)
```
Submit rna_geometry_prediction for @examples/data/seq.a3m
Then check the job status
```

#### Batch Processing
```
Process these files in batch:
- @examples/data/seq.a3m (with geometry prediction)
```

### Using @ References

In Claude Code, use `@` to reference files and directories:

| Reference | Description |
|-----------|-------------|
| `@examples/data/seq.a3m` | Reference a specific MSA file |
| `@examples/data/seq_fixed.dbn` | Reference a secondary structure file |
| `@configs/default_config.json` | Reference a config file |
| `@results/` | Reference output directory |

---

## Using with Gemini CLI

### Configuration

Add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "trRosettaRNA_v1_1": {
      "command": "/path/to/trrosettarna_mcp/env/bin/python",
      "args": ["/path/to/trrosettarna_mcp/src/server.py"]
    }
  }
}
```

### Example Prompts

```bash
# Start Gemini CLI
gemini

# Example prompts (same as Claude Code)
> What tools are available?
> Use predict_rna_geometry with file examples/data/seq.a3m
```

---

## Available Tools

### Quick Operations (Sync API)

These tools return results immediately (< 10 minutes):

| Tool | Description | Parameters |
|------|-------------|------------|
| `verify_rna_setup` | Environment and setup verification | `test_model_loading`, `verbose` |
| `predict_rna_geometry` | Basic RNA geometry prediction from MSA | `input_file`, `output_file` |
| `predict_rna_with_msa` | MSA-based prediction with structure constraints | `input_file`, `ss_file`, `output_file` |

### Long-Running Tasks (Submit API)

These tools return a job_id for tracking (> 10 minutes):

| Tool | Description | Parameters |
|------|-------------|------------|
| `submit_rna_geometry_prediction` | Background geometry prediction | `input_file`, `output_dir`, `job_name` |
| `submit_rna_msa_prediction` | Background MSA-based prediction | `input_file`, `ss_file`, `output_dir`, `job_name` |
| `submit_batch_rna_prediction` | Batch processing multiple files | `input_files`, `prediction_type`, `output_dir`, `job_name` |

### Job Management Tools

| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress |
| `get_job_result` | Get results when completed |
| `get_job_log` | View execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs |

### Utility Tools

| Tool | Description |
|------|-------------|
| `validate_rna_input_files` | Validate file formats and content |
| `get_example_data_info` | List available example datasets |

---

### Synchronous tools

`verify_rna_setup`, `predict_rna_geometry` and `predict_rna_with_msa` run
**in-process** in the main environment, so `./env` needs a CPU-only PyTorch
build (installed by `quick_setup.sh` and the manual steps above). These tools
return a compact payload (contact map + metadata); the full per-atom distance
distributions are written to `output_file` (`.npz`).

## Examples

### Example 1: Basic RNA Geometry Prediction

**Goal:** Predict RNA contact maps and distance geometries from MSA

**Using Script:**
```bash
python scripts/rna_geometry_prediction.py \
  --input examples/data/seq.a3m \
  --output results/geometry.npz
```

**Using MCP (in Claude Code):**
```
Use predict_rna_geometry to process @examples/data/seq.a3m and save results to results/geometry.npz
```

**Expected Output:**
- NPZ file (~2.3MB) containing contact maps and distance predictions
- Console summary with contact statistics (the NPZ holds `distance` and `contact`)

### Example 2: MSA-based Prediction with Structure Constraints

**Goal:** Enhanced prediction using evolutionary information and secondary structure

**Using Script:**
```bash
python scripts/rna_msa_prediction.py \
  --input examples/data/seq.a3m \
  --ss_file examples/data/seq_fixed.dbn \
  --output results/constrained.npz
```

**Using MCP (in Claude Code):**
```
Run predict_rna_with_msa on @examples/data/seq.a3m with structure @examples/data/seq_fixed.dbn
```

**Expected Output:**
- NPZ file with enhanced contact predictions
- Console summary with contact statistics for the constrained prediction

### Example 3: Batch Processing

**Goal:** Process multiple RNA sequences at once

**Using Script:**
```bash
mkdir -p results/batch
for f in examples/data/*.a3m; do
  python scripts/rna_geometry_prediction.py --input "$f" --output "results/batch/$(basename "$f" .a3m).npz"
done
```

The scripts also accept a comma-separated list (used by the MCP batch tool):
with more than one input, `--output` is a directory and one `<stem>.npz` is
written per input.

**Using MCP (in Claude Code):**
```
Submit batch processing for geometry prediction on these files:
- @examples/data/seq.a3m
```

### Example 4: Setup Verification

**Goal:** Verify environment and model loading

**Using Script:**
```bash
python scripts/rna_setup_verification.py --test_model_loading --verbose
```

**Using MCP (in Claude Code):**
```
Use verify_rna_setup with test_model_loading=true and verbose=true
```

**Expected Output:**
- Environment status (Python version, CUDA, packages)
- Model loading test results
- Pass/fail summary for all components

---

### Standalone Example Scripts (`examples/`)

`examples/` also ships ready-made scripts from the original trRosettaRNA repo:

| Script | Purpose | Usage |
|--------|---------|-------|
| `test_examples.py` | Environment / data / model sanity check | no arguments (6/6 on the shipped setup) |
| `use_case_1_basic_rna_prediction_no_pyrosetta.py` | Geometry prediction without 3D folding | `-i <a3m> -o <npz>` |
| `use_case_2_msa_with_custom_ss.py` | MSA + secondary-structure prediction | `-i <a3m> -ss <dbn> -o <npz>` |
| `use_case_1_basic_rna_prediction.py` | Full pipeline incl. 3D folding | requires PyRosetta (excluded) |
| `use_case_3_structure_modeling.py` | Full structure modelling | requires PyRosetta (excluded) |

Run them with the legacy interpreter, for example:

```bash
./env_py3.8/bin/python examples/use_case_2_msa_with_custom_ss.py \
  -i examples/data/seq.a3m -ss examples/data/seq_fixed.dbn -o results/uc2.npz
```

## Demo Data

The `examples/data/` directory contains sample data for testing:

| File | Description | Use With |
|------|-------------|----------|
| `seq.a3m` | Multiple sequence alignment (49 nucleotides, 19 sequences) | `predict_rna_geometry`, `predict_rna_with_msa` |
| `seq_fixed.dbn` | Secondary structure in dot-bracket notation | `predict_rna_with_msa` |
| `seq.dbn` | Secondary structure in dot-bracket notation (FASTA-style `>query` header) | `predict_rna_with_msa` |
| `seq.fasta` | RNA sequence in FASTA format | Reference sequence |
| `seq.ct` | Secondary structure in CT format | Alternative structure format |
| `seq.prob` | SPOT-RNA probability matrix | Probabilistic structure constraints |
| `seq.pdb` | Reference 3D structure | Validation and comparison |
| `seq.npz` | Pre-computed geometries | Example output format |

---

## Configuration Files

The `configs/` directory contains configuration templates:

| Config | Description | Parameters |
|--------|-------------|------------|
| `default_config.json` | Default settings for all scripts | Model paths, device settings, processing limits |
| `rna_geometry_prediction_config.json` | Geometry prediction specific | Contact thresholds, output formats |
| `rna_msa_prediction_config.json` | MSA prediction specific | SS format options, visualization settings |
| `rna_setup_verification_config.json` | Verification test settings | Test flags, file paths, parameters |

### Config Example

```json
{
  "model": {
    "dir": "examples/params/model_1",
    "architecture": "DistPredictor"
  },
  "processing": {
    "max_msa_rows": 1000,
    "gpu_id": "-1",
    "batch_size": 1
  },
  "prediction": {
    "contact_threshold": 0.5,
    "geometry_only": true
  }
}
```

---

## Troubleshooting

### Environment Issues

**Problem:** Environment not found
```bash
# Recreate environments
mamba create -p ./env python=3.10 -y
mamba create -p ./env_py3.8 python=3.8 -y
mamba activate ./env
pip install fastmcp loguru
```

**Problem:** PyTorch import errors in scripts
```bash
# Verify legacy environment
mamba activate ./env_py3.8
python -c "import torch; print(torch.__version__)"
# Should print: 1.13.1 (CPU build)
```

### MCP Issues

**Problem:** Server not found in Claude Code
```bash
# Check MCP registration
claude mcp list

# Re-add if needed
claude mcp remove trRosettaRNA_v1_1
claude mcp add trRosettaRNA_v1_1 -- $(pwd)/env/bin/python $(pwd)/src/server.py
```

**Problem:** Tools not working
```bash
# Test server directly
./env/bin/fastmcp inspect src/server.py
```

### Job Issues

**Problem:** Job stuck in pending
```bash
# Check job directory
ls -la jobs/

# View job metadata
cat jobs/<job_id>/metadata.json
```

**Problem:** Job failed
```
Use get_job_log with job_id "<job_id>" and tail 100 to see error details
```

### Script Issues

**Problem:** Model loading errors
```bash
# Verify model files exist
ls -la examples/params/model_1/models/model_1.pth.tar
ls -la examples/params/model_1/config/model_1.json

# Test model loading
mamba run -p ./env_py3.8 python scripts/rna_setup_verification.py --test_model_loading
```

**Problem:** File format errors
```bash
# Validate input files
python -c "
from scripts.lib.utils import parse_a3m
msa = parse_a3m('examples/data/seq.a3m')
print('MSA shape:', msa.shape)
"
```

---

## Development

### Running Tests

```bash
# Activate main environment for MCP tests
# (pytest is installed by quick_setup.sh; otherwise: pip install pytest)
mamba activate ./env
pytest tests/ -v

# Tests that run real model inference / spawn the CLI are marked "slow" and
# are skipped by default (pytest.ini). Run them explicitly:
pytest -m slow

# Activate legacy environment for script tests
mamba activate ./env_py3.8
python tests/test_integration.py
```

### Starting Dev Server

```bash
# Run MCP server in development mode
mamba run -p ./env fastmcp dev inspector src/server.py
```

### Testing with MCP Inspector

```bash
# Launch the MCP Inspector (bundled with FastMCP 4.x)
mamba run -p ./env fastmcp dev inspector src/server.py
```

---

## Performance Characteristics

### Sync Tools Performance
| Tool | Cold Start | Warm Start | Memory Peak | Output Size |
|------|------------|------------|-------------|-------------|
| verify_rna_setup | ~1 sec | ~0.5 sec | <500MB | Console only |
| predict_rna_geometry | ~2-3 sec | ~1 sec | <2GB | ~2.3MB NPZ |
| predict_rna_with_msa | ~2-3 sec | ~1 sec | <2GB | ~2.3MB NPZ |

### Expected Runtimes by Sequence Length
- **Small (< 50 nucleotides)**: 1-3 seconds
- **Medium (50-200 nucleotides)**: 5-15 seconds
- **Large (> 200 nucleotides)**: 10-60 seconds

*Note: Times assume CPU processing. GPU acceleration can reduce times by 2-5x.*

---

## License

Based on [trRosettaRNA v1.1](https://github.com/uw-ipd/trRosettaRNA) - Please refer to original repository for license information.

## Credits

- **Original Software**: trRosettaRNA v1.1 by Institute for Protein Design, University of Washington
- **MCP Integration**: Created for NucleicMCP project
- **Dependencies**: PyTorch, NumPy, einops, FastMCP

## Citation

If you use this MCP implementation, please cite the original trRosettaRNA paper:
```
@article{trrosettarna2021,
  title={Improved RNA secondary structure and tertiary base-pairing prediction using evolutionary profile, mutational coupling and two-dimensional transfer learning},
  journal={Bioinformatics},
  year={2021}
}
```
