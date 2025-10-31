# Quantum-Resilient Cloud Storage - Dockerfile

FROM python:3.11-slim

# Install system dependencies for liboqs
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    ninja-build \
    git \
    libssl-dev \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv (fast Python package installer)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:${PATH}"

# Set working directory
WORKDIR /app

# Build and install liboqs (shared libraries) system-wide
RUN cd /tmp && \
    git clone --branch main --single-branch --depth 1 https://github.com/open-quantum-safe/liboqs.git && \
    cd liboqs && mkdir build && cd build && \
    cmake -GNinja -DBUILD_SHARED_LIBS=ON -DOQS_USE_OPENSSL=ON -DCMAKE_INSTALL_PREFIX=/usr/local .. && \
    ninja && ninja install && ldconfig && \
    cd / && rm -rf /tmp/liboqs

# Copy project files
COPY pyproject.toml ./
COPY requirements.txt ./

# Install Python dependencies using uv
RUN uv pip install --system --no-cache -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY keys/ ./keys/
COPY data/ ./data/

# Create necessary directories
RUN mkdir -p /app/keys /app/data /app/app/static

# Expose port
EXPOSE 8000

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV MINIO_ENDPOINT=minio:9000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]



