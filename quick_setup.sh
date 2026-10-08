#!/bin/bash
# Quick setup script for trRosettaRNA MCP
# RNA 3D structure prediction from multiple sequence alignments using transformer networks and Rosetta

set -e
cd "$(dirname "$0")"

echo "Setting up trRosettaRNA MCP..."

# Create main conda/mamba environment with Python 3.10
(command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.10 pip -y) || \
(command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.10 pip -y) || \
(echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)

# Install main environment dependencies
./env/bin/pip install fastmcp loguru click pandas "numpy<2" tqdm pytest
# CPU-only PyTorch + einops so the synchronous MCP tools work in-process
./env/bin/pip install --index-url https://download.pytorch.org/whl/cpu "torch==1.13.1"
./env/bin/pip install "einops==0.8.0"

# Create legacy Python 3.8 environment from trRosettaRNA's environment file
if [ -f repo/trRosettaRNA_v1.1/linux.yml ]; then
    (command -v mamba >/dev/null 2>&1 && mamba env create -f repo/trRosettaRNA_v1.1/linux.yml -p ./env_py3.8) || \
    (command -v conda >/dev/null 2>&1 && conda env create -f repo/trRosettaRNA_v1.1/linux.yml -p ./env_py3.8) || \
    echo "Warning: Could not create legacy environment - mamba/conda required"
fi

# Install additional dependencies in legacy environment
(command -v mamba >/dev/null 2>&1 && mamba run -p ./env_py3.8 pip install einops) || \
(command -v conda >/dev/null 2>&1 && conda run -p ./env_py3.8 pip install einops) || \
echo "Warning: Could not install einops in legacy environment"

# Install MCP dependencies
./env/bin/pip install --ignore-installed fastmcp

echo "Setup complete for trRosettaRNA MCP!"
echo "To activate main env: conda activate ./env"
echo "To activate trRosettaRNA env: conda activate ./env_py3.8"
