"""Pydantic schemas for API request/response validation."""
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


# Auth Schemas

class UserCreate(BaseModel):
    """Schema for user registration."""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    """Schema for user login."""
    username: str
    password: str


class UserResponse(BaseModel):
    """Schema for user response."""
    id: int
    username: str
    email: str
    is_active: bool
    is_admin: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    """Schema for authentication token."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# Experiment Schemas

class ExperimentStatus(str, Enum):
    """Experiment status enum."""
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ExperimentCreate(BaseModel):
    """Schema for creating an experiment."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    task: str = Field(..., description="Task name (ibl_2afc or rdm_macaque)")
    agent: str = Field(..., description="Agent name (ppo, sticky_q, bayes_observer, hybrid_ddm_lstm)")
    config: Dict[str, Any] = Field(default_factory=dict, description="Training configuration")
    seed: Optional[int] = None
    episodes: int = Field(default=5, ge=1, le=100)
    trials_per_episode: Optional[int] = None
    tags: List[str] = Field(default_factory=list)


class ExperimentUpdate(BaseModel):
    """Schema for updating an experiment."""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ExperimentStatus] = None


class ExperimentResponse(BaseModel):
    """Schema for experiment response."""
    id: int
    run_id: str
    user_id: int
    name: str
    description: Optional[str]
    task: str
    agent: str
    status: ExperimentStatus
    config: Dict[str, Any]
    seed: Optional[int]
    episodes: Optional[int]
    trials_per_episode: Optional[int]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    file_path: Optional[str]
    error_message: Optional[str]
    
    model_config = ConfigDict(from_attributes=True)


class ExperimentListResponse(BaseModel):
    """Schema for experiment list response."""
    experiments: List[ExperimentResponse]
    total: int
    page: int
    page_size: int


# Metric Schemas

class MetricCreate(BaseModel):
    """Schema for creating a metric."""
    experiment_id: int
    episode: int
    metric_name: str
    metric_value: float


class MetricResponse(BaseModel):
    """Schema for metric response."""
    id: int
    experiment_id: int
    episode: int
    metric_name: str
    metric_value: float
    timestamp: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Progress Schemas

class ProgressCreate(BaseModel):
    """Schema for creating training progress."""
    experiment_id: int
    episode: int
    total_episodes: int
    trials_completed: int
    avg_reward: Optional[float] = None
    avg_accuracy: Optional[float] = None
    avg_rt: Optional[float] = None
    loss: Optional[float] = None


class ProgressResponse(BaseModel):
    """Schema for progress response."""
    id: int
    experiment_id: int
    episode: int
    total_episodes: int
    trials_completed: int
    avg_reward: Optional[float]
    avg_accuracy: Optional[float]
    avg_rt: Optional[float]
    loss: Optional[float]
    timestamp: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Tag Schemas

class TagCreate(BaseModel):
    """Schema for creating a tag."""
    name: str = Field(..., min_length=1, max_length=50)
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')


class TagResponse(BaseModel):
    """Schema for tag response."""
    id: int
    name: str
    color: Optional[str]
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Share Schemas

class ShareCreate(BaseModel):
    """Schema for sharing an experiment."""
    user_id: int
    permission: str = Field(default="view", pattern=r'^(view|edit)$')


class ShareResponse(BaseModel):
    """Schema for share response."""
    id: int
    experiment_id: int
    shared_with_user_id: int
    permission: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Analysis Schemas

class ComparisonRequest(BaseModel):
    """Schema for comparison request."""
    experiment_ids: List[int] = Field(..., min_length=2)
    metrics: List[str] = Field(default=["psychometric_slope", "chronometric_slope", "win_stay"])


class ComparisonResponse(BaseModel):
    """Schema for comparison response."""
    experiments: List[ExperimentResponse]
    metrics: Dict[str, Any]
    plots: Dict[str, Any]


# System Schemas

class TaskInfo(BaseModel):
    """Schema for task information."""
    name: str
    description: str
    observation_space: Dict[str, Any]
    action_space: Dict[str, Any]


class AgentInfo(BaseModel):
    """Schema for agent information."""
    name: str
    description: str
    hyperparameters: Dict[str, Any]


class SystemStatus(BaseModel):
    """Schema for system status."""
    status: str
    version: str
    database_connected: bool
    redis_connected: bool
    active_experiments: int
    queued_experiments: int


class SystemStats(BaseModel):
    """Schema for system statistics."""
    total_users: int
    total_experiments: int
    experiments_by_status: Dict[str, int]
    experiments_by_task: Dict[str, int]
    experiments_by_agent: Dict[str, int]
