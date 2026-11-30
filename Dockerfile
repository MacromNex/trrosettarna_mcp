FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# One env holds everything. Sync tools import the scripts (and torch) inside the
# server process, while the job manager runs `mamba run -p /app/env_py3.8 python ...`;
# /app/env_py3.8 is a symlink to the same conda prefix so both paths work.
# The model runs on CPU (scripts default to --gpu -1 and no tool exposes a GPU option),
# so CPU-only PyTorch wheels are used.
RUN mamba create -y -p /app/env python=3.10 pip && mamba clean -afy \
    && ln -s /app/env /app/env_py3.8
RUN /app/env/bin/pip install --no-cache-dir \
      torch==2.4.1 --index-url https://download.pytorch.org/whl/cpu
RUN /app/env/bin/pip install --no-cache-dir \
      fastmcp==2.14.1 "mcp<2" numpy==1.26.4 einops tqdm loguru click pandas

# trRosettaRNA v1.1 standalone package (Yang Lab). Code goes to repo/trRosettaRNA_v1.1
# and weights to examples/params, the paths the scripts use (cwd /app).
ARG TRR_URL=http://yanglab.qd.sdu.edu.cn/trRosettaRNA/download/trRosettaRNA_v1.1.zip
RUN mkdir -p /app/repo /app/examples \
    && wget -q --tries=3 -O /tmp/trr.zip ${TRR_URL} \
    && cd /tmp && /app/env/bin/python -m zipfile -e trr.zip /tmp && rm trr.zip \
    && echo "c9412538a669a444c9444627aba853ad366deac1f1c6bc6077303e192a86b71d  /tmp/trRosettaRNA_v1.1/params/model_1/models/model_1.pth.tar" | sha256sum -c - \
    && mv /tmp/trRosettaRNA_v1.1/params /app/examples/params \
    && find /tmp/trRosettaRNA_v1.1 -name __pycache__ -prune -exec rm -rf {} + \
    && mv /tmp/trRosettaRNA_v1.1 /app/repo/trRosettaRNA_v1.1 \
    && chmod -R a+rX /app/repo /app/examples

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

RUN mkdir -p /app/jobs /app/results /app/tmp \
    && chmod a+rwx /app/jobs /app/results /app/tmp

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    NUMBA_CACHE_DIR=/tmp/numba_cache \
    TORCHINDUCTOR_CACHE_DIR=/tmp/torch_cache \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]
