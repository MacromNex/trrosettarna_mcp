# trRosettaRNA MCP

**RNA inter-nucleotide geometry prediction from MSAs with trRosettaRNA v1.1 via Docker**

An MCP (Model Context Protocol) server wrapping trRosettaRNA v1.1, a transformer network that predicts RNA inter-nucleotide geometry (contacts, distances, orientations) from a multiple sequence alignment and optional secondary structure. The trRosettaRNA v1.1 package and its model weights are baked into the CPU image; PyRosetta 3D folding is not included:
- Geometry prediction (contact and distance maps) from an MSA in A3M format
- MSA plus secondary-structure-constrained prediction (dot-bracket, CT, or SPOT-RNA probability files)
- Batch prediction over multiple inputs
- Input validation and setup verification
- Background job submission and tracking

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/trrosettarna_mcp:latest
claude mcp add trrosettarna -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/trrosettarna_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/trrosettarna_mcp.git
cd trrosettarna_mcp
docker build -t trrosettarna_mcp:latest .
claude mcp add trrosettarna -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` trrosettarna_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.
Runs on CPU (the scripts default to CPU and expose no GPU option). The trRosettaRNA v1.1 package and its model_1 weights (Yang Lab download) are baked into the image. PyRosetta 3D folding is not included.

**Requirements:**
- Docker
- Claude Code installed

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'trrosettarna' in the output
```

In Claude Code, you can now use all 13 trRosettaRNA tools:
- `verify_rna_setup` — Verify trRosettaRNA setup and environment compatibility
- `predict_rna_geometry` — Predict RNA geometry from a multiple sequence alignment
- `predict_rna_with_msa` — Predict RNA structure using an MSA and secondary-structure constraints
- `validate_rna_input_files` — Validate RNA input files (MSA and secondary structure) for format and content
- `get_example_data_info` — List available example datasets for testing
- `submit_rna_geometry_prediction` — Submit RNA geometry prediction as a background job
- `submit_rna_msa_prediction` — Submit MSA-based RNA prediction as a background job
- `submit_batch_rna_prediction` — Submit batch RNA prediction for multiple files
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Standalone scripts for geometry and MSA-based prediction
  - Full tool reference and example prompts
  - Demo data and configuration files
  - Performance characteristics and citation

---

## Usage Examples

Once registered, you can use the trRosettaRNA tools directly in Claude Code. Here are some common workflows:

### Example 1: Check the Setup

```
Use verify_rna_setup with test_model_loading enabled and tell me whether the environment, model files, and demo data all pass.
```

### Example 2: Geometry Prediction from an MSA

```
I have an RNA alignment in A3M format at /path/to/rna.a3m. Use submit_rna_geometry_prediction with output_dir /path/to/results/geometry/, track the job until it completes, and summarize the predicted contact map (size and number of high-confidence contacts).
```

### Example 3: Validate Inputs Before Prediction

```
Use validate_rna_input_files to check the MSA /path/to/rna.a3m together with the secondary structure file /path/to/rna.dbn, and report any format problems before I submit a prediction.
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**`predict_rna_geometry` or `predict_rna_with_msa` fails with "Unable to serialize unknown type: numpy.ndarray"?**
- Known limitation: the model runs, but the synchronous tools cannot return their numpy results. Pass `output_file` under your mounted directory to keep the `.npz` output, or use `submit_rna_geometry_prediction` instead.

**Job results missing after the container exits?**
- Job outputs default to `/app/jobs/<id>/` inside the container and are lost with `--rm`. Always give `output_dir` under your mounted project directory.

**Need a 3D model (PDB)?**
- This image predicts geometry only. PyRosetta folding is not included, and there is no GPU option (the image runs on CPU).

---

## License

No license file is distributed with trRosettaRNA v1.1. See the upstream project: [trRosettaRNA (Yang Lab)](https://yanglab.qd.sdu.edu.cn/trRosettaRNA/)
