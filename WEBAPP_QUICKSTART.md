# Web App Setup Guide

## What We've Created

A complete architecture for turning AnimalTaskSim into a **real-time scientific training web application** with:

- 🔴 **Live Training Dashboard** - Watch experiments train in real-time
- 📊 **Interactive Analytics** - Psychometric curves, chronometric slopes, history kernels
- 👥 **Multi-User Support** - Collaborative research platform
- 🚀 **Background Processing** - Queue and run multiple experiments
- 💾 **Database Integration** - Your existing MySQL and Redis

## Current Status

✅ **Architecture Designed** - See `WEBAPP_ARCHITECTURE.md`
✅ **Database Schema Created** - Ready to deploy
✅ **Setup Scripts Ready** - Easy installation

## Quick Start

### 1. Database Setup

Using your existing `mysql-vibecode` container:

```bash
# Run the setup script
./scripts/setup_database.sh
```

This will:
- Create `animaltasksim` database
- Create all necessary tables
- Set up a demo user (username: `demo`, password: `demo123`)
- Configure permissions

### 2. Inspect Database

```bash
# Check what's in your database
./scripts/inspect_database.sh
```

### 3. Configure Environment

```bash
# Copy example config
cp .env.example .env

# Edit with your actual credentials
nano .env
```

Update these key values:
- `MYSQL_ROOT_PASSWORD` - Your MySQL root password
- `MYSQL_PASSWORD` - Password for animaltasksim_user
- `API_SECRET_KEY` - Generate a random secure key
- `JWT_SECRET_KEY` - Generate a different random secure key

### 4. Docker Compose

The full-stack `docker-compose.webapp.yml` file will orchestrate:

```yaml
services:
  # Backend API (FastAPI)
  api:
    - REST endpoints
    - WebSocket server
    - Authentication
  
  # Task Worker (Celery)
  worker:
    - Background training jobs
    - Metric computation
    - Progress tracking
  
  # Frontend (React)
  frontend:
    - Interactive dashboard
    - Experiment management
    - Live visualizations
  
  # Nginx
  nginx:
    - Reverse proxy
    - Static file serving
    - WebSocket upgrade
```

## Architecture Highlights

### Real-Time Features

**WebSocket Events:**
```javascript
// Subscribe to live updates
socket.emit('subscribe_experiment', {experiment_id: 123})

// Receive real-time data
socket.on('trial_completed', data => {
  // Update charts immediately
  updatePsychometricCurve(data)
  updateChronometricPlot(data)
})
```

### Database Structure

**Key Tables:**
- `users` - Multi-user authentication
- `experiments` - Experiment metadata and status
- `metrics` - Computed behavioral metrics
- `training_progress` - Real-time progress tracking
- `experiment_shares` - Collaboration features

### API Endpoints

```http
# Create and start experiment
POST /api/experiments
{
  "name": "Macaque RDM - Hybrid Agent",
  "task": "rdm_macaque",
  "agent": "hybrid_ddm_lstm",
  "config": {
    "episodes": 10,
    "seed": 42
  }
}

# Get live progress
GET /api/experiments/123/progress
WebSocket: ws://api.example.com/ws?experiment_id=123

# Compare experiments
GET /api/analysis/compare?ids=123,124,125
```

## Next Implementation Steps

### Phase 1: Backend (Week 1-2)
1. Create FastAPI application structure
2. Implement database models (SQLAlchemy)
3. Build authentication system (JWT)
4. Create experiment CRUD endpoints
5. Set up Celery task queue
6. Integrate existing training scripts

### Phase 2: Real-Time (Week 2-3)
1. WebSocket server (Socket.IO)
2. Live progress streaming
3. Trial-by-trial updates
4. Metric computation pipeline

### Phase 3: Frontend (Week 3-5)
1. React app scaffolding
2. Authentication UI
3. Experiment creation wizard
4. Live training dashboard
5. Interactive plots (Recharts/Plotly)

### Phase 4: Advanced (Week 5+)
1. Comparison tools
2. Export functionality
3. Team collaboration
4. Advanced analytics

## Key Technologies

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Backend API | FastAPI | REST endpoints, WebSocket |
| Database | MySQL | Experiment metadata |
| Cache/Queue | Redis | Real-time data, task queue |
| Task Queue | Celery | Background training jobs |
| Frontend | React + TypeScript | Interactive UI |
| Charts | Recharts/Plotly | Scientific visualization |
| WebSocket | Socket.IO | Real-time updates |
| Proxy | Nginx/Traefik | Routing, SSL |

## Current Infrastructure

You already have running:
- ✅ MySQL (`mysql-vibecode`)
- ✅ Redis (`redis-vibecode`)
- ✅ Traefik (reverse proxy)

We'll leverage these existing services!

## Example User Flow

```
1. User logs in → JWT authentication
2. User creates experiment → Queued in Celery
3. Worker picks up task → Training starts
4. Every trial completion:
   - Save to .ndjson (existing format)
   - Stream via WebSocket
   - Update MySQL metrics
   - Cache in Redis
5. Frontend receives updates:
   - Update episode counter
   - Redraw psychometric curve
   - Update chronometric plot
   - Show RT distribution
6. Training completes:
   - Generate dashboard (existing code)
   - Compute all metrics (existing code)
   - Notify user via WebSocket
7. User views results:
   - Interactive comparison
   - Download artifacts
   - Share with team
```

## Benefits

### For Researchers
- 🔬 **Reproducibility** - Every experiment logged and versioned
- 📊 **Real-time Insights** - No waiting for training to finish
- 🤝 **Collaboration** - Share experiments with colleagues
- 📈 **Analytics** - Compare multiple runs easily

### For Development
- 🐳 **Containerized** - Easy deployment
- 🔌 **API-First** - Programmatic access
- 🧪 **Tested** - All existing tests still pass
- 📚 **Documented** - Swagger/OpenAPI docs

### For Scale
- ⚡ **Async** - Multiple experiments in parallel
- 💾 **Efficient** - Redis caching
- 🔄 **Queue-based** - Fair resource allocation
- 📊 **Monitored** - Track system health

## Files Created

1. ✅ `WEBAPP_ARCHITECTURE.md` - Complete architecture documentation
2. ✅ `.env.example` - Environment configuration template
3. ✅ `scripts/setup_database.sh` - Database initialization script
4. ✅ `scripts/inspect_database.sh` - Database inspection tool
5. ⏳ `docker-compose.webapp.yml` - Full-stack orchestration (next step)

## Getting Started Today

**Option 1: Set up database now**
```bash
./scripts/setup_database.sh
```

**Option 2: Review architecture**
```bash
cat WEBAPP_ARCHITECTURE.md
```

**Option 3: Start implementation**
Ready to build the FastAPI backend? Let me know and I'll create:
- Backend application structure
- Database models
- API endpoints
- Celery tasks
- Docker configuration

## Questions to Consider

Before we proceed with implementation:

1. **Access Control**: Public experiments, private by default, or team-based?
2. **Resource Limits**: Max concurrent experiments per user?
3. **Storage**: Local filesystem or S3-compatible storage?
4. **Domain**: What domain will you use? (for Traefik configuration)
5. **Features Priority**: What's most important to build first?

---

**Ready to implement?** Let me know and I'll start building the backend! 🚀
