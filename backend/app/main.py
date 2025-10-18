"""Main FastAPI application."""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging

from .config import settings
from .database import init_db
from .routes import auth, experiments

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting AnimalTaskSim API")
    try:
        init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down AnimalTaskSim API")


# Create FastAPI app
app = FastAPI(
    title="AnimalTaskSim API",
    description="Real-time training platform for animal behavioral task simulation",
    version="0.1.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "https://vibecodesoftware.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(experiments.router)


# WebSocket connection manager
class ConnectionManager:
    """Manage WebSocket connections."""
    
    def __init__(self):
        self.active_connections: dict = {}
    
    async def connect(self, websocket: WebSocket, client_id: str):
        """Connect a client."""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client {client_id} connected. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, client_id: str):
        """Disconnect a client."""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"Client {client_id} disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: dict, client_id: str):
        """Send message to specific client."""
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_json(message)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients."""
        for connection in self.active_connections.values():
            await connection.send_json(message)
    
    async def broadcast_to_experiment(self, message: dict, experiment_id: int):
        """Broadcast message to clients subscribed to an experiment."""
        for client_id, connection in self.active_connections.items():
            if client_id.startswith(f"exp_{experiment_id}_"):
                await connection.send_json(message)


manager = ConnectionManager()


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "AnimalTaskSim API",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    from sqlalchemy import text
    from .database import engine
    import redis
    
    health_status = {
        "status": "healthy",
        "database": "unknown",
        "redis": "unknown"
    }
    
    # Check database
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        health_status["database"] = "connected"
    except Exception as e:
        health_status["database"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"
    
    # Check Redis
    try:
        r = redis.from_url(settings.redis_url)
        r.ping()
        health_status["redis"] = "connected"
    except Exception as e:
        health_status["redis"] = f"error: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time updates.
    
    Clients can send:
    - {"action": "subscribe", "experiment_id": 123}
    - {"action": "unsubscribe", "experiment_id": 123}
    
    Server sends:
    - {"event": "training_started", "experiment_id": 123}
    - {"event": "episode_completed", "experiment_id": 123, "episode": 1, "metrics": {...}}
    - {"event": "trial_completed", "experiment_id": 123, "trial": {...}}
    - {"event": "training_completed", "experiment_id": 123, "metrics": {...}}
    - {"event": "training_failed", "experiment_id": 123, "error": "..."}
    """
    import uuid
    client_id = str(uuid.uuid4())
    
    await manager.connect(websocket, client_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            action = data.get("action")
            experiment_id = data.get("experiment_id")
            
            if action == "subscribe" and experiment_id:
                # Update client ID to include experiment
                new_client_id = f"exp_{experiment_id}_{client_id}"
                manager.active_connections[new_client_id] = manager.active_connections.pop(client_id)
                client_id = new_client_id
                
                await manager.send_personal_message({
                    "event": "subscribed",
                    "experiment_id": experiment_id
                }, client_id)
            
            elif action == "unsubscribe" and experiment_id:
                # Update client ID to remove experiment
                if client_id.startswith(f"exp_{experiment_id}_"):
                    new_client_id = client_id.split("_", 2)[2]
                    manager.active_connections[new_client_id] = manager.active_connections.pop(client_id)
                    client_id = new_client_id
                
                await manager.send_personal_message({
                    "event": "unsubscribed",
                    "experiment_id": experiment_id
                }, client_id)
            
            elif action == "ping":
                await manager.send_personal_message({"event": "pong"}, client_id)
    
    except WebSocketDisconnect:
        manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(client_id)


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle 404 errors."""
    return JSONResponse(
        status_code=404,
        content={"detail": "Not found"}
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Handle 500 errors."""
    logger.error(f"Internal error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )
