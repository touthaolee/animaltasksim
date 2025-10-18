# Docker Setup for AnimalTaskSim

This guide explains how to run AnimalTaskSim in Docker for reproducible, isolated experiments.

## Prerequisites

- Docker installed ([Get Docker](https://docs.docker.com/get-docker/))
- Docker Compose installed (usually comes with Docker Desktop)
- At least 4GB RAM available for the container

## Quick Start

### 1. Build the Docker Image

```bash
docker-compose build
```

This creates an image with:
- Python 3.11
- All project dependencies (CPU-only PyTorch)
- AnimalTaskSim installed in editable mode

### 2. Run Interactive Experiments

```bash
docker-compose run --rm animaltasksim
```

This launches the interactive experiment wizard. You'll be guided through:
1. Task selection (IBL Mouse 2AFC or Macaque RDM)
2. Agent selection (PPO, Sticky-Q, Bayesian, Hybrid DDM+LSTM)
3. Training configuration
4. Automatic evaluation and dashboard generation

Results are saved to `./runs/` on your host machine.

### 3. Run Specific Commands

#### Train a PPO agent on Macaque RDM:
```bash
docker-compose run --rm animaltasksim \
  python scripts/train_agent.py \
  --env rdm_macaque \
  --agent ppo \
  --episodes 5 \
  --seed 42 \
  --out runs/macaque_ppo_test
```

#### Evaluate an existing run:
```bash
docker-compose run --rm animaltasksim \
  python scripts/evaluate_agent.py \
  --run runs/macaque_ppo_test
```

#### Generate dashboard:
```bash
docker-compose run --rm animaltasksim \
  python scripts/make_dashboard.py \
  --opts.agent-log runs/macaque_ppo_test/trials.ndjson \
  --opts.reference-log data/rdm_macaque/reference.ndjson \
  --opts.output runs/macaque_ppo_test/dashboard.html
```

#### Run tests:
```bash
docker-compose run --rm animaltasksim pytest
```

#### Update experiment registry:
```bash
docker-compose run --rm animaltasksim \
  python scripts/scan_runs.py --overwrite
```

#### Query experiments:
```bash
docker-compose run --rm animaltasksim \
  python scripts/query_registry.py list
```

## Advanced Usage

### Run with Shell Access

For interactive debugging or exploration:

```bash
docker-compose run --rm animaltasksim /bin/bash
```

Then inside the container:
```bash
python scripts/run_experiment.py
# or any other commands
```

### Development Mode

The `docker-compose.yml` file mounts source directories as volumes, allowing you to:
1. Edit code on your host machine
2. See changes immediately in the container (no rebuild needed)

To disable this (production mode), comment out the volume mounts in `docker-compose.yml`.

### Resource Limits

Default limits in `docker-compose.yml`:
- **CPUs**: 2-4 cores
- **Memory**: 2-4 GB

Adjust these in `docker-compose.yml` under `deploy.resources` based on your machine.

### Custom Base Image

To use a different Python version or base image, modify the `FROM` line in `Dockerfile`:

```dockerfile
FROM python:3.12-slim  # or python:3.11-bullseye, etc.
```

## Volume Mounts

| Host Path | Container Path | Purpose |
|-----------|----------------|---------|
| `./runs` | `/app/runs` | Experiment outputs (configs, logs, models, dashboards) |
| `./scripts` | `/app/scripts` | Training/evaluation scripts (dev mode) |
| `./agents` | `/app/agents` | Agent implementations (dev mode) |
| `./envs` | `/app/envs` | Task environments (dev mode) |
| `./eval` | `/app/eval` | Metrics and evaluation (dev mode) |
| `./animaltasksim` | `/app/animaltasksim` | Core utilities (dev mode) |

## Reproducibility

Docker ensures consistent results across different machines:
- ✅ Same Python version (3.11)
- ✅ Same package versions (pinned in `pyproject.toml`)
- ✅ Same system libraries
- ✅ Deterministic seeding (when using `--seed`)

## Troubleshooting

### Permission Issues

If you encounter permission errors with mounted volumes:

```bash
# Run with current user ID
docker-compose run --rm --user $(id -u):$(id -g) animaltasksim
```

### Out of Memory

If training crashes with OOM errors:
1. Increase memory limit in `docker-compose.yml`
2. Reduce batch size or episodes
3. Close other applications

### Slow Performance

Docker adds minimal overhead, but if performance is critical:
1. Ensure Docker has adequate CPU/memory allocated (Docker Desktop settings)
2. Consider native installation for production runs
3. Use Docker primarily for reproducibility validation

## Cleanup

### Remove stopped containers:
```bash
docker-compose down
```

### Remove image:
```bash
docker rmi animaltasksim:latest
```

### Clean up everything (containers, images, volumes):
```bash
docker system prune -a
```

## CI/CD Integration

Example GitHub Actions workflow:

```yaml
name: Test AnimalTaskSim

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Build Docker image
        run: docker-compose build
      - name: Run tests
        run: docker-compose run --rm animaltasksim pytest
      - name: Smoke test training
        run: |
          docker-compose run --rm animaltasksim \
            python scripts/train_agent.py \
            --env ibl_2afc --agent ppo \
            --episodes 1 --trials 50 \
            --seed 42 --out runs/ci_test
```

## Best Practices

1. **Always specify seeds** for reproducible experiments
2. **Use volume mounts** to persist results outside containers
3. **Tag images** when deploying to production
4. **Monitor resource usage** with `docker stats`
5. **Version your Docker images** alongside code releases

## Production Deployment

For production environments:

```bash
# Build with version tag
docker build -t animaltasksim:0.1.0 .

# Run without dev volumes
docker run --rm \
  -v $(pwd)/runs:/app/runs \
  animaltasksim:0.1.0 \
  python scripts/train_agent.py --env rdm_macaque --agent hybrid_ddm_lstm
```

## Support

For issues with Docker setup, check:
1. Docker logs: `docker-compose logs`
2. Container status: `docker ps -a`
3. Resource usage: `docker stats`

For AnimalTaskSim-specific issues, see the main [README.md](README.md).
