# Multi-stage build for optimized production image
FROM python:3.10-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    wget \
    curl \
    git \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# -----------------------------------------------------------------------------
# Builder stage - Install Python dependencies
# -----------------------------------------------------------------------------
FROM base as builder

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --user --no-cache-dir -r requirements.txt

# -----------------------------------------------------------------------------
# Runtime stage - Copy only necessary files
# -----------------------------------------------------------------------------
FROM base as runtime

# Copy Python dependencies from builder
COPY --from=builder /root/.local /root/.local

# Make sure scripts in .local are usable
ENV PATH=/root/.local/bin:$PATH

# Copy application code
COPY . /app

# Set Python path to include app directory
ENV PYTHONPATH="${PYTHONPATH}:/app"

# Create necessary directories
RUN mkdir -p /app/data /app/models /app/reports /app/logs

# Expose ports
# 8000 - FastAPI Backend
# 8501 - Streamlit Dashboard
# 3000 - React Frontend (if served from container)
EXPOSE 8000 8501 3000

# Health check for the API server
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command - Start FastAPI server
CMD ["python", "-m", "uvicorn", "trading_backend.app:app", "--host", "0.0.0.0", "--port", "8000"]

# Alternative commands (can override with docker-compose):
# Streamlit: CMD ["streamlit", "run", "dashboard.py", "--server.port=8501", "--server.address=0.0.0.0"]
# Bot: CMD ["python", "metatrader/trade.py"]
# Training: CMD ["python", "scripts/train_model.py"]
