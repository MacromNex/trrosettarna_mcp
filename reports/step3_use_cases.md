# Step 3: Use Cases Report

## Scan Information
- **Scan Date**: 2025-12-25
- **Filter Applied**: RNA 3D structure prediction, MSA-based RNA structure prediction, RNA structure modeling
- **Python Version**: 3.8 (legacy environment requirement)
- **Environment Strategy**: dual environment setup

## Use Cases

### UC-001: Basic RNA 3D Structure Prediction
- **Description**: Complete trRosettaRNA workflow from MSA to 3D structure using transformer network and Rosetta energy minimization
- **Script Path**: `examples/use_case_1_basic_rna_prediction.py`
- **Complexity**: complex
- **Priority**: high
- **Environment**: `./env_py3.8`
- **Source**: `repo/trRosettaRNA_v1.1/README`, `predict.py`, `fold.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_msa | file | MSA in A3M format | --input, -i |
| fasta_file | file | RNA sequence in FASTA | --fasta, -f |
| ss_file | file | Secondary structure (optional) | --ss_file, -ss |
| ss_format | choice | SS format (dot_bracket/ct/spot_prob) | --ss_fmt |
| model_dir | path | Pretrained model directory | --model_dir, -mdir |
| gpu_id | string | GPU ID (-1 for CPU) | --gpu |
| num_decoys | int | Number of Rosetta decoys | --num_decoys |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| output_pdb | file | 3D RNA structure |
| output_npz | file | Intermediate geometries |
| fasta_file | file | Generated from MSA if not provided |

**Example Usage:**
```bash
mamba run -p ./env_py3.8 python examples/use_case_1_basic_rna_prediction.py \\
    --input examples/data/seq.a3m \\
    --ss_file examples/data/seq.dbn \\
    --output structure.pdb \\
    --gpu -1
```

**Example Data**: `examples/data/seq.a3m`, `examples/data/seq.dbn`, `examples/data/seq.fasta`

---

### UC-002: MSA-based RNA Structure Prediction with Custom Secondary Structure
- **Description**: Predict RNA geometries using MSA and custom secondary structure with support for multiple formats
- **Script Path**: `examples/use_case_2_msa_with_custom_ss.py`
- **Complexity**: medium
- **Priority**: high
- **Environment**: `./env_py3.8`
- **Source**: `repo/trRosettaRNA_v1.1/predict.py`, custom secondary structure handling

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_msa | file | MSA in A3M format | --input, -i |
| ss_file | file | Secondary structure file | --ss_file, -ss |
| ss_format | choice | Format (dot_bracket/ct/spot_prob) | --ss_format, -ss_fmt |
| model_dir | path | Model directory | --model_dir, -mdir |
| gpu_id | string | GPU ID | --gpu |
| visualize | flag | Create contact map plot | --visualize |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| output_npz | file | Predicted geometries and contact maps |
| contact_plot | file | Contact map visualization (PNG) |

**Example Usage:**
```bash
mamba run -p ./env_py3.8 python examples/use_case_2_msa_with_custom_ss.py \\
    --input examples/data/seq.a3m \\
    --ss_file examples/data/seq.dbn \\
    --ss_format dot_bracket \\
    --output predictions.npz \\
    --visualize
```

**Example Data**: `examples/data/seq.a3m`, `examples/data/seq.dbn`, `examples/data/seq.ct`, `examples/data/seq.prob`

---

### UC-003: RNA Structure Modeling with Multiple Formats
- **Description**: Comprehensive RNA structure modeling with secondary structure format conversion, analysis, and 3D folding
- **Script Path**: `examples/use_case_3_structure_modeling.py`
- **Complexity**: complex
- **Priority**: medium
- **Environment**: `./env_py3.8`
- **Source**: Combined functionality from `predict.py`, `fold.py`, and custom format utilities

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_msa | file | MSA in A3M format | --input, -i |
| ss_file | file | Secondary structure file | --ss_file, -ss |
| ss_format | choice | Input SS format | --ss_format, -ss_fmt |
| convert_to | choice | Target format for conversion | --convert_to |
| analyze_only | flag | Only analyze, skip prediction | --analyze_only |
| num_decoys | int | Rosetta decoys | --num_decoys |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| output_pdb | file | 3D RNA structure |
| converted_ss | file | Converted secondary structure |
| analysis_results | dict | Structure analysis (stems, loops, pairs) |

**Example Usage:**
```bash
mamba run -p ./env_py3.8 python examples/use_case_3_structure_modeling.py \\
    --input examples/data/seq.a3m \\
    --ss_file examples/data/seq.ct \\
    --ss_format ct \\
    --output structure.pdb \\
    --convert_to dot_bracket \\
    --converted_output structure.dbn
```

**Example Data**: `examples/data/seq.a3m`, `examples/data/seq.ct`, `examples/data/seq.dbn`, `examples/data/seq.prob`

---

### UC-004: Setup Verification and Testing
- **Description**: Comprehensive test suite to verify installation and functionality
- **Script Path**: `examples/test_examples.py`
- **Complexity**: simple
- **Priority**: high
- **Environment**: `./env_py3.8`
- **Source**: Custom verification script

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| None | - | Automated testing | None |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| test_results | stdout | Pass/fail status for each component |
| environment_info | stdout | Python version, CUDA status, package versions |

**Example Usage:**
```bash
mamba run -p ./env_py3.8 python examples/test_examples.py
```

**Example Data**: All demo data files for validation

---

## Summary

| Metric | Count |
|--------|-------|
| Total Found | 4 |
| Scripts Created | 4 |
| High Priority | 3 |
| Medium Priority | 1 |
| Low Priority | 0 |
| Demo Data Copied | ✅ |

## Demo Data Index

| Source | Destination | Description |
|--------|-------------|-------------|
| `repo/trRosettaRNA_v1.1/example/seq.fasta` | `examples/data/seq.fasta` | Sample RNA sequence (48 nucleotides) |
| `repo/trRosettaRNA_v1.1/example/seq.a3m` | `examples/data/seq.a3m` | Multiple sequence alignment in A3M format |
| `repo/trRosettaRNA_v1.1/example/seq.dbn` | `examples/data/seq.dbn` | Secondary structure in dot-bracket notation |
| `repo/trRosettaRNA_v1.1/example/seq.ct` | `examples/data/seq.ct` | Secondary structure in CT format |
| `repo/trRosettaRNA_v1.1/example/seq.prob` | `examples/data/seq.prob` | SPOT-RNA probability matrix |
| `repo/trRosettaRNA_v1.1/example/seq.npz` | `examples/data/seq.npz` | Pre-computed geometries |
| `repo/trRosettaRNA_v1.1/example/seq.pdb` | `examples/data/seq.pdb` | Reference 3D structure |
| `repo/trRosettaRNA_v1.1/params/` | `examples/params/` | Pre-trained model weights and configuration |

## Use Case Analysis

### Filter Compliance
All extracted use cases match the specified filter criteria:
- ✅ **RNA 3D structure prediction**: UC-001, UC-003
- ✅ **MSA-based RNA structure prediction**: UC-001, UC-002, UC-003
- ✅ **RNA structure modeling**: UC-003

### Complexity Distribution
- **Simple (1)**: Testing and verification
- **Medium (1)**: Geometry prediction with custom SS
- **Complex (2)**: Complete workflows with folding

### Priority Assessment
- **High Priority (3)**: Essential workflows for MCP implementation
- **Medium Priority (1)**: Advanced modeling features
- **Low Priority (0)**: All identified use cases are relevant

### Technical Requirements
- **Environment**: All use cases require Python 3.8 legacy environment
- **GPU**: Optional but recommended for faster prediction
- **Memory**: Scales with sequence length and MSA depth
- **Dependencies**: PyTorch 1.11.0, CUDA 11.3, einops, numpy

### Expected Runtimes
- **UC-001 (Complete)**: 5-30 minutes depending on sequence length and GPU
- **UC-002 (Prediction)**: 1-10 minutes for geometry prediction only
- **UC-003 (Modeling)**: 10-45 minutes with analysis and conversion
- **UC-004 (Testing)**: <1 minute for verification

## Recommendations for MCP Implementation

1. **Start with UC-002**: Geometry prediction is the core functionality
2. **Add UC-001**: Complete workflow for full structure prediction
3. **Include UC-003**: Advanced features for power users
4. **Use UC-004**: Essential for deployment verification

### Suggested MCP Tool Categories
- **Fast Tools**: Geometry prediction, format conversion, analysis
- **Background Jobs**: Complete 3D folding, batch processing
- **Utility Tools**: Format validation, structure visualization