# AnimalTaskSim Web Application Architecture

## Overview

A full-stack scientific training platform for real-time AI agent experimentation with live metrics, interactive dashboards, and collaborative research features.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  Experiment  │  │ Live Training│  │  Analytics   │         │
│  │   Browser    │  │   Dashboard  │  │   Explorer   │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
│         │                   │                 │                 │
│         └───────────────────┴─────────────────┘                 │
│                             │                                    │
│                    ┌────────▼────────┐                          │
│                    │  WebSocket +    │                          │
│                    │  REST Client    │                          │
│                    └────────┬────────┘                          │
└─────────────────────────────┼───────────────────────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │   Nginx/Traefik   │
                    │   Reverse Proxy   │
                    └─────────┬─────────┘
                              │
         ┌────────────────────┼────────────────────┐
         │                    │                    │
   ┌─────▼─────┐      ┌──────▼──────┐     ┌──────▼──────┐
   │  FastAPI  │      │  WebSocket  │     │   Celery    │
   │   REST    │◄─────┤   Server    │◄────┤   Worker    │
   │   API     │      │  (Socket.IO)│     │   (Trainer) │
   └─────┬─────┘      └──────┬──────┘     └──────┬──────┘
         │                   │                    │
         └───────────────────┴────────────────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
        ┌─────▼─────┐  ┌────▼────┐  ┌─────▼─────┐
        │   MySQL   │  │  Redis  │  │   File    │
        │ (Metadata)│  │ (Queue) │  │  System   │
        │           │  │ (Cache) │  │  (Runs)   │
        └───────────┘  └─────────┘  └───────────┘
```

## Tech Stack

### Frontend
- **React 18** with TypeScript
- **Vite** for fast development and building
- **TanStack Query** for data fetching/caching
- **Socket.IO Client** for WebSocket connections
- **Recharts/Plotly** for interactive scientific plots
- **Tailwind CSS** for styling
- **Zustand** for state management

### Backend
- **FastAPI** (Python 3.11+) for REST API
- **Socket.IO** for WebSocket real-time updates
- **Celery** for background task processing
- **Redis** for message broker and caching
- **MySQL** for experiment metadata and user data
- **SQLAlchemy** for ORM
- **Pydantic** for data validation (already used)

### Infrastructure
- **Docker Compose** for orchestration
- **Nginx/Traefik** for reverse proxy (you already have Traefik)
- **MinIO/S3** (optional) for large file storage

## Database Schema

### MySQL Tables

```sql
-- Users (multi-user support)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL,
    INDEX idx_username (username),
    INDEX idx_email (email)
);

-- Experiments
CREATE TABLE experiments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    run_id VARCHAR(100) UNIQUE NOT NULL,
    user_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    task VARCHAR(50) NOT NULL,
    agent VARCHAR(50) NOT NULL,
    status ENUM('queued', 'running', 'completed', 'failed', 'cancelled') DEFAULT 'queued',
    config JSON NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP NULL,
    completed_at TIMESTAMP NULL,
    file_path VARCHAR(500),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    INDEX idx_task (task),
    INDEX idx_created (created_at)
);

-- Metrics (real-time storage)
CREATE TABLE metrics (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    episode INT NOT NULL,
    trial INT NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_value FLOAT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    INDEX idx_experiment_episode (experiment_id, episode),
    INDEX idx_metric_name (metric_name)
);

-- Training Progress (for live updates)
CREATE TABLE training_progress (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    episode INT NOT NULL,
    total_episodes INT NOT NULL,
    trials_completed INT NOT NULL,
    avg_reward FLOAT,
    avg_accuracy FLOAT,
    avg_rt FLOAT,
    loss FLOAT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    INDEX idx_experiment (experiment_id)
);

-- Sessions (for authentication)
CREATE TABLE sessions (
    id VARCHAR(64) PRIMARY KEY,
    user_id INT NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_expires (expires_at)
);
```

### Redis Data Structures

```
# Task Queue (Celery)
celery:tasks:<task_id>
celery:results:<task_id>

# Real-time Progress Cache
training:progress:<experiment_id> (hash)
  - episode: 5
  - total_episodes: 10
  - trials_completed: 150
  - current_reward: 0.85
  - timestamp: <unix_timestamp>

# Live Metrics Stream
training:metrics:<experiment_id> (list, time-series)
  - [{episode: 1, trial: 1, reward: 0.5, ...}, ...]

# Active Connections
websocket:connections:<experiment_id> (set)
  - [<client_id_1>, <client_id_2>, ...]

# Session Cache
session:<session_id> (string, TTL)
  - {user_id: 1, username: "researcher"}
```

## API Endpoints

### REST API (FastAPI)

```python
# Authentication
POST   /api/auth/register          # Register new user
POST   /api/auth/login             # Login and get session
POST   /api/auth/logout            # Logout
GET    /api/auth/me                # Get current user

# Experiments
GET    /api/experiments            # List user's experiments
POST   /api/experiments            # Create/queue new experiment
GET    /api/experiments/{id}       # Get experiment details
DELETE /api/experiments/{id}       # Delete experiment
PATCH  /api/experiments/{id}       # Update experiment (cancel, etc.)

# Training Control
POST   /api/experiments/{id}/start    # Start training
POST   /api/experiments/{id}/stop     # Stop training
POST   /api/experiments/{id}/pause    # Pause training
POST   /api/experiments/{id}/resume   # Resume training

# Metrics & Results
GET    /api/experiments/{id}/metrics       # Get computed metrics
GET    /api/experiments/{id}/progress      # Get training progress
GET    /api/experiments/{id}/trials        # Get trial logs (.ndjson)
GET    /api/experiments/{id}/dashboard     # Get dashboard HTML
GET    /api/experiments/{id}/download      # Download all artifacts

# Analysis
GET    /api/analysis/compare       # Compare multiple experiments
POST   /api/analysis/psychometric  # Fit psychometric curve
POST   /api/analysis/chronometric  # Compute chronometric slope
POST   /api/analysis/history       # Analyze history effects

# System
GET    /api/system/tasks           # List available tasks
GET    /api/system/agents          # List available agents
GET    /api/system/status          # System health check
GET    /api/system/stats           # Platform statistics
```

### WebSocket Events (Socket.IO)

```javascript
// Client → Server
socket.emit('subscribe_experiment', {experiment_id: 123})
socket.emit('unsubscribe_experiment', {experiment_id: 123})

// Server → Client
socket.on('training_started', {experiment_id, timestamp})
socket.on('episode_completed', {experiment_id, episode, metrics})
socket.on('trial_completed', {experiment_id, trial_data})
socket.on('training_progress', {experiment_id, progress})
socket.on('training_completed', {experiment_id, final_metrics})
socket.on('training_failed', {experiment_id, error})

// Live metrics stream
socket.on('live_metrics', {
  experiment_id,
  episode,
  trial,
  metrics: {reward, accuracy, rt, ...}
})
```

## Key Features

### 1. Real-Time Training Dashboard
- Live episode/trial counter
- Real-time metric plots (reward, accuracy, RT)
- Training speed (trials/second)
- ETA for completion
- Resource usage (CPU, memory)

### 2. Interactive Visualizations
- **Psychometric Curves** - Live updating as data comes in
- **Chronometric Slopes** - RT vs coherence/contrast
- **History Kernels** - Win-stay, lose-shift patterns
- **Learning Curves** - Performance over episodes
- **Comparison View** - Side-by-side agent comparisons

### 3. Experiment Management
- Queue multiple experiments
- Priority scheduling
- Save configurations as templates
- Clone/repeat experiments
- Tag and organize runs

### 4. Collaborative Features
- Share experiments with team
- Public/private experiments
- Export reports (PDF, HTML)
- API access for programmatic control

### 5. Advanced Analytics
- Statistical comparisons (t-tests, ANOVA)
- Aggregate across multiple runs
- Meta-analysis tools
- Export to R/Python for deep analysis

## File Structure

```
animaltasksim/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app
│   │   ├── config.py            # Settings
│   │   ├── database.py          # SQLAlchemy setup
│   │   ├── models/              # Database models
│   │   │   ├── user.py
│   │   │   ├── experiment.py
│   │   │   └── metric.py
│   │   ├── schemas/             # Pydantic schemas
│   │   │   ├── auth.py
│   │   │   ├── experiment.py
│   │   │   └── metric.py
│   │   ├── routes/              # API endpoints
│   │   │   ├── auth.py
│   │   │   ├── experiments.py
│   │   │   ├── metrics.py
│   │   │   └── websocket.py
│   │   ├── services/            # Business logic
│   │   │   ├── auth.py
│   │   │   ├── training.py
│   │   │   └── metrics.py
│   │   ├── tasks/               # Celery tasks
│   │   │   └── training.py
│   │   └── utils/
│   │       ├── security.py
│   │       └── streaming.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard/
│   │   │   │   ├── LiveMetrics.tsx
│   │   │   │   ├── TrainingProgress.tsx
│   │   │   │   └── TrialViewer.tsx
│   │   │   ├── Experiments/
│   │   │   │   ├── ExperimentList.tsx
│   │   │   │   ├── ExperimentForm.tsx
│   │   │   │   └── ExperimentCard.tsx
│   │   │   ├── Analysis/
│   │   │   │   ├── PsychometricPlot.tsx
│   │   │   │   ├── ChronometricPlot.tsx
│   │   │   │   └── ComparisonView.tsx
│   │   │   └── Layout/
│   │   │       ├── Header.tsx
│   │   │       ├── Sidebar.tsx
│   │   │       └── Footer.tsx
│   │   ├── pages/
│   │   │   ├── Home.tsx
│   │   │   ├── Experiments.tsx
│   │   │   ├── Training.tsx
│   │   │   ├── Analysis.tsx
│   │   │   └── Settings.tsx
│   │   ├── hooks/
│   │   │   ├── useWebSocket.ts
│   │   │   ├── useExperiments.ts
│   │   │   └── useMetrics.ts
│   │   ├── services/
│   │   │   ├── api.ts
│   │   │   └── websocket.ts
│   │   ├── store/
│   │   │   └── index.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
│
├── docker-compose.webapp.yml    # Full stack compose
└── nginx/
    └── nginx.conf               # Reverse proxy config
```

## Implementation Phases

### Phase 1: Backend Foundation (Week 1)
- [ ] FastAPI application setup
- [ ] MySQL database schema and models
- [ ] Authentication system (JWT)
- [ ] Basic CRUD for experiments
- [ ] Celery task queue setup

### Phase 2: Training Integration (Week 2)
- [ ] Integrate existing training scripts as Celery tasks
- [ ] Real-time progress tracking
- [ ] WebSocket server for live updates
- [ ] Trial log streaming
- [ ] Metrics computation endpoints

### Phase 3: Frontend Core (Week 3)
- [ ] React app scaffolding
- [ ] Authentication UI
- [ ] Experiment creation form
- [ ] Experiment list/browser
- [ ] Basic layout and navigation

### Phase 4: Real-Time Dashboard (Week 4)
- [ ] WebSocket client integration
- [ ] Live training dashboard
- [ ] Real-time metric charts
- [ ] Trial-by-trial viewer
- [ ] Training control panel

### Phase 5: Analytics & Visualization (Week 5)
- [ ] Psychometric curve plots
- [ ] Chronometric analysis
- [ ] History kernel visualization
- [ ] Comparison tools
- [ ] Export functionality

### Phase 6: Advanced Features (Week 6+)
- [ ] Multi-user support
- [ ] Experiment sharing
- [ ] Advanced analytics
- [ ] Batch operations
- [ ] API documentation (Swagger)

## Deployment

### Development
```bash
docker compose -f docker-compose.webapp.yml up --build
```

### Production
- Use environment-specific configs
- Enable HTTPS (Traefik handles this)
- Set up database backups
- Configure monitoring (Prometheus/Grafana)
- Set up logging (ELK stack)

## Performance Considerations

1. **Database Optimization**
   - Index frequently queried fields
   - Use read replicas for analytics
   - Cache expensive queries in Redis

2. **WebSocket Scaling**
   - Use Redis adapter for Socket.IO
   - Load balance WebSocket connections
   - Implement connection pooling

3. **Task Queue**
   - Multiple Celery workers for parallel training
   - Priority queues for urgent experiments
   - Task result expiration

4. **Frontend Optimization**
   - Code splitting
   - Lazy loading
   - Service worker for offline support
   - CDN for static assets

## Security

- JWT-based authentication
- Password hashing (bcrypt)
- Rate limiting on API endpoints
- CORS configuration
- Input validation (Pydantic)
- SQL injection prevention (SQLAlchemy)
- XSS protection
- CSRF tokens

## Monitoring & Logging

- **Application logs**: Structured JSON logs
- **Access logs**: Nginx/Traefik access logs
- **Error tracking**: Sentry integration
- **Metrics**: Prometheus + Grafana
- **Health checks**: `/health` endpoint
- **Performance**: APM tools (New Relic/Datadog)

## Next Steps

1. Review architecture and get stakeholder approval
2. Set up development environment
3. Create database migrations
4. Implement authentication system
5. Build first API endpoints
6. Create proof-of-concept frontend
7. Integrate training pipeline
8. Deploy to staging environment
