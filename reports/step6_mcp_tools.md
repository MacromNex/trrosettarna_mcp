# Step 6: MCP Tools Documentation

## Server Information
- **Server Name**: trRosettaRNA_v1.1
- **Version**: 1.0.0
- **Created Date**: 2025-12-25
- **Server Path**: `src/server.py`
- **Main Environment**: `./env` (Python 3.10) - for MCP server
- **Script Environment**: `./env_py3.8` (Python 3.8) - for trRosettaRNA scripts

## Job Management Tools

| Tool | Description | Return Type |
|------|-------------|-------------|
| `get_job_status` | Check job progress and status | Dict with status, timestamps |
| `get_job_result` | Get completed job results | Dict with result files and metadata |
| `get_job_log` | View job execution logs | Dict with log lines and count |
| `cancel_job` | Cancel running job | Dict with success/error message |
| `list_jobs` | List all jobs (optionally filtered) | Dict with job list |

---

## Synchronous Tools (Fast Operations < 10 min)

| Tool | Description | Source Script | Est. Runtime | Input Format |
|------|-------------|---------------|--------------|--------------|
| `verify_rna_setup` | Verify environment and setup | `rna_setup_verification.py` | ~1 sec | None (optional flags) |
| `predict_rna_geometry` | Basic RNA geometry prediction | `rna_geometry_prediction.py` | ~2-3 sec | .a3m MSA files |
| `predict_rna_with_msa` | MSA-based prediction with SS constraints | `rna_msa_prediction.py` | ~2-3 sec | .a3m + .dbn/.ct/.prob |

### Tool Details

#### verify_rna_setup
- **Description**: Comprehensive setup and environment verification
- **Source Script**: `scripts/rna_setup_verification.py`
- **Estimated Runtime**: ~1 second

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| test_model_loading | bool | No | False | Whether to test loading ML models |
| verbose | bool | No | False | Enable detailed output |

**Returns:**
```json
{
  "status": "success",
  "summary": {"passed": 5, "total": 5, "success": True},
  "results": {...}
}
```

**Example:**
```
verify_rna_setup(test_model_loading=True, verbose=True)
```

#### predict_rna_geometry
- **Description**: Basic RNA geometry prediction from MSA without 3D folding
- **Source Script**: `scripts/rna_geometry_prediction.py`
- **Estimated Runtime**: ~2-3 seconds

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_file | str | Yes | - | Path to MSA file (.a3m format) |
| output_file | str | No | None | Optional output file path (.npz) |

**Returns:**
```json
{
  "status": "success",
  "predictions": {...},
  "output_file": "/path/to/output.npz",
  "metadata": {...}
}
```

**Example:**
```
predict_rna_geometry("examples/data/seq.a3m", "results/geometries.npz")
```

#### predict_rna_with_msa
- **Description**: MSA-based RNA structure prediction with custom secondary structure constraints
- **Source Script**: `scripts/rna_msa_prediction.py`
- **Estimated Runtime**: ~2-3 seconds

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_file | str | Yes | - | Path to MSA file (.a3m format) |
| ss_file | str | Yes | - | Path to secondary structure file (.dbn, .ct, or .prob) |
| output_file | str | No | None | Optional output file path (.npz) |

**Returns:**
```json
{
  "status": "success",
  "predictions": {...},
  "output_file": "/path/to/output.npz",
  "metadata": {...}
}
```

**Example:**
```
predict_rna_with_msa("examples/data/seq.a3m", "examples/data/seq_fixed.dbn", "results/predictions.npz")
```

---

## Submit Tools (Long Operations or Batch Processing)

| Tool | Description | Source Script | Use Case | Batch Support |
|------|-------------|---------------|----------|---------------|
| `submit_rna_geometry_prediction` | Background geometry prediction | `rna_geometry_prediction.py` | Single file background | ❌ No |
| `submit_rna_msa_prediction` | Background MSA prediction | `rna_msa_prediction.py` | Single file background | ❌ No |
| `submit_batch_rna_prediction` | Batch processing multiple files | Multiple scripts | Bulk processing | ✅ Yes |

### Tool Details

#### submit_rna_geometry_prediction
- **Description**: Submit RNA geometry prediction for background processing
- **Source Script**: `scripts/rna_geometry_prediction.py`
- **Use Case**: Background processing or batch workflows

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_file | str | Yes | - | Path to MSA file (.a3m format) |
| output_dir | str | No | None | Directory to save outputs |
| job_name | str | No | auto | Custom job name for tracking |

**Returns:**
```json
{
  "status": "submitted",
  "job_id": "abc12345",
  "message": "Job submitted. Use get_job_status('abc12345') to check progress."
}
```

**Example:**
```
submit_rna_geometry_prediction("examples/data/seq.a3m", "results/", "geometry_job")
```

#### submit_rna_msa_prediction
- **Description**: Submit MSA-based RNA prediction for background processing
- **Source Script**: `scripts/rna_msa_prediction.py`
- **Use Case**: Background processing or batch workflows

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_file | str | Yes | - | Path to MSA file (.a3m format) |
| ss_file | str | Yes | - | Path to secondary structure file |
| output_dir | str | No | None | Directory to save outputs |
| job_name | str | No | auto | Custom job name for tracking |

**Example:**
```
submit_rna_msa_prediction("examples/data/seq.a3m", "examples/data/seq_fixed.dbn", "results/", "msa_job")
```

#### submit_batch_rna_prediction
- **Description**: Submit batch RNA prediction for multiple files
- **Source Scripts**: Multiple (based on prediction_type)
- **Use Case**: High-throughput processing of many RNA sequences

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_files | List[str] | Yes | - | List of MSA file paths (.a3m format) |
| prediction_type | str | No | "geometry" | Type: "geometry" or "msa" |
| ss_files | List[str] | Conditional | None | Required if prediction_type="msa" |
| output_dir | str | No | None | Directory to save all outputs |
| job_name | str | No | auto | Custom job name for tracking |

**Example:**
```
# Batch geometry prediction
submit_batch_rna_prediction(["file1.a3m", "file2.a3m"], "geometry", output_dir="results/batch/")

# Batch MSA prediction
submit_batch_rna_prediction(["file1.a3m", "file2.a3m"], "msa", ["file1.dbn", "file2.dbn"])
```

---

## Utility Tools

| Tool | Description | Purpose |
|------|-------------|---------|
| `validate_rna_input_files` | Validate file formats and content | Input validation |
| `get_example_data_info` | List available example datasets | Discovery and testing |

### Tool Details

#### validate_rna_input_files
- **Description**: Validate RNA input files for format and content
- **Use Case**: Pre-flight checks before prediction

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_file | str | Yes | - | Path to MSA file to validate |
| ss_file | str | No | None | Optional SS file to validate |

**Returns:**
```json
{
  "status": "success",
  "validation": {
    "input_file": {"valid": true, "size": 12345, "format": ".a3m"},
    "ss_file": {"valid": true, "size": 678, "format": ".dbn"}
  }
}
```

#### get_example_data_info
- **Description**: Get information about available example datasets for testing
- **Use Case**: Discovery of test data and usage examples

**Returns:**
```json
{
  "status": "success",
  "examples_dir": "/path/to/examples/data",
  "available_files": {...},
  "usage_examples": {
    "basic_geometry": "predict_rna_geometry('examples/data/seq.a3m')",
    "msa_with_structure": "predict_rna_with_msa('examples/data/seq.a3m', 'examples/data/seq_fixed.dbn')"
  }
}
```

---

## Workflow Examples

### Quick Analysis (Sync API)
```
# 1. Verify setup first
verify_rna_setup(test_model_loading=True)
→ Returns: {"status": "success", "summary": {"passed": 5, "total": 5}}

# 2. Basic geometry prediction
predict_rna_geometry("examples/data/seq.a3m")
→ Returns: results immediately (~2-3 seconds)

# 3. Enhanced prediction with structure constraints
predict_rna_with_msa("examples/data/seq.a3m", "examples/data/seq_fixed.dbn")
→ Returns: results immediately (~2-3 seconds)
```

### Background Processing (Submit API)
```
# 1. Submit prediction job
submit_rna_geometry_prediction("large_sequence.a3m", "results/", "my_job")
→ Returns: {"job_id": "abc12345", "status": "submitted"}

# 2. Check job status
get_job_status("abc12345")
→ Returns: {"status": "running", "started_at": "...", ...}

# 3. Get results when completed
get_job_result("abc12345")
→ Returns: {"status": "success", "result": {...}}

# 4. View execution logs
get_job_log("abc12345", tail=20)
→ Returns: {"log_lines": [...], "total_lines": 156}
```

### Batch Processing
```
# Process multiple sequences at once
submit_batch_rna_prediction(
    input_files=["seq1.a3m", "seq2.a3m", "seq3.a3m"],
    prediction_type="geometry",
    output_dir="results/batch/",
    job_name="batch_geometry"
)
→ Processes all files in a single background job
→ Returns: {"job_id": "xyz67890", "status": "submitted"}
```

### Input Validation
```
# Validate files before processing
validate_rna_input_files("my_sequence.a3m", "my_structure.dbn")
→ Returns: validation results for both files

# Discover example data
get_example_data_info()
→ Returns: available test files and usage examples
```

---

## Error Handling

All tools return structured error responses:

```json
{
  "status": "error",
  "error": "File not found: /path/to/missing_file.a3m"
}
```

Common error types:
- **File not found**: Input files don't exist
- **Invalid format**: Wrong file extension or corrupted content
- **Job not found**: Invalid job_id provided
- **Job not completed**: Trying to get results from running job
- **Environment error**: Python/PyTorch issues in background execution

---

## Architecture Notes

### Dual Environment Setup
- **MCP Server**: Runs in `./env` (Python 3.10) with fastmcp
- **Scripts**: Execute in `./env_py3.8` (Python 3.8) with PyTorch 1.11.0
- **Job Manager**: Handles cross-environment execution via subprocess

### Job Persistence
- Jobs stored in `jobs/` directory
- Metadata saved as JSON files
- Log files captured for debugging
- Results persist across server restarts

### Package Manager Detection
- Automatically detects `mamba` vs `conda`
- Prefers `mamba` for faster execution
- Falls back to `conda` if mamba unavailable

---

## Testing

### Unit Tests
```bash
# Basic functionality tests
python tests/test_mcp.py

# Integration tests with actual ML models
mamba run -p ./env_py3.8 python tests/test_integration.py
```

### Manual Testing
```bash
# Start server in development mode
mamba run -p ./env fastmcp dev src/server.py

# Test with MCP inspector
npx @anthropic/mcp-inspector src/server.py
```

---

## Installation Requirements

### Dependencies
- **Main environment**: Python 3.10+ with fastmcp, loguru
- **Script environment**: Python 3.8 with PyTorch 1.11.0, trRosettaRNA
- **Package manager**: mamba (preferred) or conda

### Setup Commands
```bash
# Install MCP dependencies in main environment
mamba run -p ./env pip install fastmcp loguru

# Scripts already configured in env_py3.8
# No additional setup required
```

---

## Performance Characteristics

### Sync Tools Performance
| Tool | Cold Start | Warm Start | Memory Peak | Output Size |
|------|------------|------------|-------------|-------------|
| verify_rna_setup | ~1 sec | ~0.5 sec | <500MB | Console only |
| predict_rna_geometry | ~2-3 sec | ~1 sec | <2GB | ~2.3MB NPZ |
| predict_rna_with_msa | ~2-3 sec | ~1 sec | <2GB | ~2.3MB NPZ |

### Submit Tools Benefits
- Background execution doesn't block MCP server
- Multiple jobs can run concurrently
- Job persistence survives server restarts
- Log capture for debugging failed jobs
- Batch processing reduces overhead

---

## Success Criteria Met

- [x] MCP server created at `src/server.py` ✅
- [x] Job manager implemented for async operations ✅
- [x] Sync tools created for fast operations (<10 min) ✅
- [x] Submit tools created for long-running operations ✅
- [x] Batch processing support for applicable tools ✅
- [x] Job management tools working (status, result, log, cancel, list) ✅
- [x] All tools have clear descriptions for LLM use ✅
- [x] Error handling returns structured responses ✅
- [x] Server starts without errors: `mamba run -p ./env fastmcp dev src/server.py` ✅
- [x] Integration tests pass with actual ML models ✅