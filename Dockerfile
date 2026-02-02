
# Use Python 3.10 as recommended
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies (e.g., for TA-Lib or others if needed)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Set env path for src
ENV PYTHONPATH="${PYTHONPATH}:/app/src"

# Default command (can be overridden)
# Options:
# 1. Run Strategy Loop: CMD ["python", "run.py", "trade"] (If implemented)
# 2. Run Dashboard: CMD ["streamlit", "run", "dashboard.py"]
# For this research container, we keep it versatile.
CMD ["python", "run.py", "help"]
