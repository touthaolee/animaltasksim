"""Experiment management routes."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
from datetime import datetime
from pathlib import Path
import uuid

from ..database import get_db
from ..schemas import (
    ExperimentCreate, ExperimentUpdate, ExperimentResponse,
    ExperimentListResponse, ExperimentStatus
)
from ..models import User, Experiment
from ..routes.auth import get_current_user
from ..tasks.training import train_agent_task
from ..config import settings

router = APIRouter(prefix="/api/experiments", tags=["experiments"])


@router.post("", response_model=ExperimentResponse, status_code=status.HTTP_201_CREATED)
async def create_experiment(
    experiment_data: ExperimentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new experiment and queue it for training.
    
    Args:
        experiment_data: Experiment creation data
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Created experiment
    """
    # Generate unique run ID
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = f"{timestamp}_{experiment_data.task}_{experiment_data.agent}_{uuid.uuid4().hex[:8]}"
    
    # Create experiment
    experiment = Experiment(
        run_id=run_id,
        user_id=current_user.id,
        name=experiment_data.name,
        description=experiment_data.description,
        task=experiment_data.task,
        agent=experiment_data.agent,
        config=experiment_data.config,
        seed=experiment_data.seed,
        episodes=experiment_data.episodes,
        trials_per_episode=experiment_data.trials_per_episode,
        status=ExperimentStatus.QUEUED
    )
    
    db.add(experiment)
    db.commit()
    db.refresh(experiment)
    
    # Queue training task
    train_agent_task.delay(experiment.id, experiment_data.config)
    
    return experiment


@router.get("", response_model=ExperimentListResponse)
async def list_experiments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[ExperimentStatus] = None,
    task: Optional[str] = None,
    agent: Optional[str] = None
):
    """
    List user's experiments with pagination and filtering.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        page: Page number
        page_size: Items per page
        status: Filter by status
        task: Filter by task
        agent: Filter by agent
        
    Returns:
        List of experiments with pagination info
    """
    query = db.query(Experiment).filter(Experiment.user_id == current_user.id)
    
    # Apply filters
    if status:
        query = query.filter(Experiment.status == status)
    if task:
        query = query.filter(Experiment.task == task)
    if agent:
        query = query.filter(Experiment.agent == agent)
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    experiments = query.order_by(desc(Experiment.created_at)).offset((page - 1) * page_size).limit(page_size).all()
    
    return ExperimentListResponse(
        experiments=experiments,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(
    experiment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get experiment by ID.
    
    Args:
        experiment_id: Experiment ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Experiment details
        
    Raises:
        HTTPException: If experiment not found or unauthorized
    """
    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id,
        Experiment.user_id == current_user.id
    ).first()
    
    if not experiment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found"
        )
    
    return experiment


@router.patch("/{experiment_id}", response_model=ExperimentResponse)
async def update_experiment(
    experiment_id: int,
    update_data: ExperimentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update experiment details.
    
    Args:
        experiment_id: Experiment ID
        update_data: Update data
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Updated experiment
        
    Raises:
        HTTPException: If experiment not found or unauthorized
    """
    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id,
        Experiment.user_id == current_user.id
    ).first()
    
    if not experiment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found"
        )
    
    # Update fields
    if update_data.name is not None:
        experiment.name = update_data.name
    if update_data.description is not None:
        experiment.description = update_data.description
    if update_data.status is not None:
        experiment.status = update_data.status
        if update_data.status == ExperimentStatus.CANCELLED:
            experiment.completed_at = datetime.utcnow()
    
    db.commit()
    db.refresh(experiment)
    
    return experiment


@router.delete("/{experiment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experiment(
    experiment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete an experiment.
    
    Args:
        experiment_id: Experiment ID
        current_user: Current authenticated user
        db: Database session
        
    Raises:
        HTTPException: If experiment not found or unauthorized
    """
    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id,
        Experiment.user_id == current_user.id
    ).first()
    
    if not experiment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found"
        )
    
    db.delete(experiment)
    db.commit()
