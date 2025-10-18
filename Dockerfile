# AnimalTaskSim Docker Image
# Python 3.11 base for CPU-only training and evaluation

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml README.md LICENSE ./
COPY animaltasksim/ ./animaltasksim/
COPY envs/ ./envs/
COPY agents/ ./agents/
COPY eval/ ./eval/
COPY scripts/ ./scripts/
COPY tests/ ./tests/
COPY data/ ./data/
COPY docs/ ./docs/

# Install the package with development dependencies
RUN pip install --no-cache-dir -e ".[dev]"

# Create directory for runs (will be mounted as volume)
RUN mkdir -p /app/runs

# Set environment variables for reproducibility
ENV PYTHONUNBUFFERED=1
ENV PYTHONHASHSEED=0

# Default command: run interactive experiment wizard
CMD ["python", "scripts/run_experiment.py"]
