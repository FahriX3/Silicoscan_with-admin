# ================================================
# Silicoscan — Dockerfile (CPU-optimized)
# ================================================
# Build:
#   docker build -t silicoscan .
#
# Run:
#   docker run -p 8000:8000 silicoscan
# ================================================

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Minimal system dependencies for OpenCV / Ultralytics
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Install CPU-only PyTorch first to avoid downloading ~3.5GB of CUDA/NVIDIA wheels,
# then install remaining dependencies with uv.
COPY requirements.txt .
RUN uv pip install --system --no-cache --index-url https://download.pytorch.org/whl/cpu torch torchvision \
    && uv pip install --system --no-cache -r requirements.txt

# Copy application code & models
COPY . .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

CMD ["python", "app.py"]
