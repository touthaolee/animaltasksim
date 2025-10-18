# Backend API Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy backend requirements
COPY backend/requirements.txt /app/backend/requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy project files (needed for training scripts)
COPY pyproject.toml README.md LICENSE ./
COPY animaltasksim/ ./animaltasksim/
COPY envs/ ./envs/
COPY agents/ ./agents/
COPY eval/ ./eval/
COPY scripts/ ./scripts/
COPY data/ ./data/

# Install animaltasksim package
RUN pip install --no-cache-dir -e .

# Copy backend code
COPY backend/ ./backend/

# Create runs directory
RUN mkdir -p /app/runs

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Expose API port
EXPOSE 8000

# Run FastAPI with uvicorn
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
