# MCP Scripts

Clean, self-contained scripts extracted from use cases for MCP tool wrapping.

## Design Principles

1. **Minimal Dependencies**: Only essential packages imported
2. **Self-Contained**: Functions inlined where possible
3. **Configurable**: Parameters in config files, not hardcoded
4. **MCP-Ready**: Each script has a main function ready for MCP wrapping

## Scripts

| Script | Description | Repo Dependent | Config |
|--------|-------------|----------------|--------|
| `rna_msa_prediction.py` | MSA-based RNA structure prediction | Yes (lazy) | `configs/rna_msa_prediction_config.json` |
| `rna_geometry_prediction.py` | Basic RNA geometry prediction | Yes (lazy) | `configs/rna_geometry_prediction_config.json` |
| `rna_setup_verification.py` | Setup and environment verification | Yes (lazy) | `configs/rna_setup_verification_config.json` |

## Usage

```bash
# Activate environment (prefer mamba over conda)
mamba activate ./env_py3.8  # or: conda activate ./env_py3.8

# Run MSA-based prediction
python scripts/rna_msa_prediction.py \
    --input examples/data/seq.a3m \
    --ss_file examples/data/seq_fixed.dbn \
    --output results/predictions.npz

# Run geometry prediction only
python scripts/rna_geometry_prediction.py \
    --input examples/data/seq.a3m \
    --output results/geometries.npz

# Verify setup
python scripts/rna_setup_verification.py --test_model_loading

# With custom config
python scripts/rna_msa_prediction.py \
    --input examples/data/seq.a3m \
    --ss_file examples/data/seq_fixed.dbn \
    --output results/predictions.npz \
    --config configs/rna_msa_prediction_config.json
```

### Multiple inputs (comma-separated)

`--input` (and `--ss_file` for MSA) accept a comma-separated list. With more
than one input, `--output` is treated as a **directory** (a trailing `.npz`
is stripped) and the script writes one `<stem>.npz` per input:

```bash
python scripts/rna_geometry_prediction.py \
    --input examples/data/seq.a3m,examples/data/seq.dbn.a3m \
    --output results/batch/
```

This is the form used by the MCP `submit_batch_rna_prediction` tool.

## Shared Library

Common functions are in `scripts/lib/`:
- `io.py`: File loading/saving (JSON, NPZ, text)
- `utils.py`: trRosettaRNA utilities (MSA parsing, secondary structure)
- `__init__.py`: Library initialization

## Dependencies

### Essential Packages (must be installed)
- `torch` (PyTorch 1.13.1, CPU build, for model loading)
- `numpy` (scientific computing)
- `einops` (tensor operations)

### Repository Dependencies (lazy loaded)
- `repo/trRosettaRNA_v1.1/utils.py` (MSA and secondary structure parsing)
- `repo/trRosettaRNA_v1.1/network/RNAformer.py` (DistPredictor model)
- `repo/trRosettaRNA_v1.1/network/config.py` (model configuration)

## For MCP Wrapping (Step 6)

Each script exports a main function that can be wrapped:

```python
from scripts.rna_msa_prediction import run_rna_msa_prediction
from scripts.rna_geometry_prediction import run_rna_geometry_prediction
from scripts.rna_setup_verification import run_rna_setup_verification

# In MCP tool:
@mcp.tool()
def predict_rna_structure(input_file: str, ss_file: str, output_file: str = None):
    return run_rna_msa_prediction(input_file, ss_file, output_file)

@mcp.tool()
def predict_rna_geometries(input_file: str, output_file: str = None):
    return run_rna_geometry_prediction(input_file, output_file)

@mcp.tool()
def verify_rna_setup():
    return run_rna_setup_verification()
```

## Environment Requirements

### Python 3.8 Environment (./env_py3.8)
Required for all scripts due to trRosettaRNA dependencies:
- Python 3.8.20
- PyTorch 1.13.1 (CPU-only; no CUDA)
- NumPy 1.24.4
- einops 0.8.0
- CUDA toolkit: not installed (all runs are CPU-only)

### Activation Commands
```bash
# Preferred (faster)
mamba activate ./env_py3.8

# Alternative
conda activate ./env_py3.8

# Test environment
python scripts/rna_setup_verification.py
```

## Script Details

### rna_msa_prediction.py
- **Function**: `run_rna_msa_prediction(input_file, ss_file, output_file, config, **kwargs)`
- **Purpose**: MSA-based RNA structure prediction with secondary structure constraints
- **Input**: MSA file (.a3m), secondary structure file (.dbn/.ct/.prob)
- **Output**: Predicted geometries (.npz), contact maps, distance predictions
- **Features**: Multiple SS format support, contact visualization metadata
- **Performance**: ~2-5 seconds for 49 nucleotide RNA with 19 sequences

### rna_geometry_prediction.py
- **Function**: `run_rna_geometry_prediction(input_file, output_file, config, **kwargs)`
- **Purpose**: Basic RNA geometry prediction (without 3D folding)
- **Input**: MSA file (.a3m), optional secondary structure
- **Output**: Predicted geometries (.npz) ready for 3D folding
- **Features**: Works without secondary structure, skips PyRosetta dependency
- **Performance**: ~2-5 seconds for 49 nucleotide RNA with 19 sequences

### rna_setup_verification.py
- **Function**: `run_rna_setup_verification(config, **kwargs)`
- **Purpose**: Comprehensive environment and setup verification
- **Input**: Configuration (optional)
- **Output**: Test results, pass/fail status, detailed diagnostics
- **Features**: Tests imports, data files, model files, basic functionality
- **Performance**: <1 second for all tests

## Configuration Files

All scripts support JSON configuration files in `configs/`:

- `default_config.json`: Default settings for all scripts
- `rna_msa_prediction_config.json`: MSA prediction specific settings
- `rna_geometry_prediction_config.json`: Geometry prediction specific settings
- `rna_setup_verification_config.json`: Verification test settings

## Output Format

All prediction scripts output compressed NPZ files containing:

```python
{
    "contact": np.array,      # Contact probability matrix (L, L)
    "distance": {             # Distance predictions by atom type
        "C3'": np.array,      # C3' atom distances
        "P": np.array,        # Phosphorus atom distances
        "N1": np.array,       # N1 atom distances
        # ... more atom types
    }
}
```

Metadata is returned in the function return value for programmatic use.

## Troubleshooting

### Common Issues

**Import Errors**: Ensure you're using the Python 3.8 environment (`env_py3.8`)
```bash
mamba activate ./env_py3.8
python scripts/rna_setup_verification.py
```

**CUDA Warnings**: Scripts work on CPU, warnings are non-critical
```bash
# Force CPU usage
python scripts/rna_msa_prediction.py --gpu -1 --input FILE --ss_file FILE --output FILE
```

**Model Files Missing**: Verify model files exist
```bash
ls -la examples/params/model_1/config/model_1.json
ls -la examples/params/model_1/models/model_1.pth.tar
```

**Secondary Structure Format**: Ensure dot-bracket notation is balanced
```bash
# Check structure file
cat examples/data/seq_fixed.dbn
```

### Performance Tips

1. **Use GPU acceleration** (if available): `--gpu 0` instead of `--gpu -1`
2. **Limit MSA size** for faster processing: `--nrows 500`
3. **Use CPU cores** efficiently: `--cpu 4` (match your system)

## Testing

All scripts have been tested and verified to work:

```bash
# Test environment
mamba run -p ./env_py3.8 python scripts/rna_setup_verification.py --test_model_loading

# Test MSA prediction
mamba run -p ./env_py3.8 python scripts/rna_msa_prediction.py \
    --input examples/data/seq.a3m \
    --ss_file examples/data/seq_fixed.dbn \
    --output results/test.npz

# Test geometry prediction
mamba run -p ./env_py3.8 python scripts/rna_geometry_prediction.py \
    --input examples/data/seq.a3m \
    --output results/test.npz
```

Expected output: ~2.3MB NPZ files with predicted RNA geometries and contact maps.