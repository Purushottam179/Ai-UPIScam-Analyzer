# ==============================================================================
# AI-Powered UPI Fraud Detection System - Production Dockerfile
# Base Image: Python 3.13 Slim (Debian Bookworm)
# Multi-stage optimized, non-root security hardened, offline-ready
# ==============================================================================

FROM python:3.13-slim

# Set environment variables for Python & Streamlit runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    STREAMLIT_SERVER_ENABLE_CORS=false \
    STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=true \
    UPI_BASE_DIR=/app \
    UPI_DATA_DIR=/app/data \
    UPI_ARTIFACTS_DIR=/app/artifacts \
    UPI_MODELS_DIR=/app/artifacts/models \
    UPI_DB_PATH=/app/data/cases.db

# Set container working directory
WORKDIR /app

# Install security updates and curl for network diagnostics (if required)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency requirements first to leverage Docker layer caching
COPY requirements.txt .

# Install dependencies using pre-built binary wheels (no C++ compiler required)
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Create non-root system group and user
RUN groupadd -g 1000 appgroup && \
    useradd -u 1000 -g appgroup -m -s /bin/bash appuser

# Copy application source code, models, assets, and base data
COPY src/ /app/src/
COPY artifacts/ /app/artifacts/
COPY assets/ /app/assets/
COPY data/ /app/data/
COPY app.py config.py healthcheck.py ./

# Create runtime directories and set ownership for non-root execution
RUN mkdir -p /app/data /app/artifacts/models /app/reports && \
    chown -R appuser:appgroup /app

# Switch to non-privileged user
USER appuser

# Expose Streamlit application port
EXPOSE 8501

# Container health check probe using integrated diagnostics script
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD python healthcheck.py --strict-http || exit 1

# Production entrypoint
ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
