"""Training tasks for Celery."""
import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path
import json

from ..celery_app import celery_app
from ..config import settings

# Add project root to path
sys.path.insert(0, '/app')


@celery_app.task(bind=True, name="training.train_agent")
def train_agent_task(self, experiment_id: int, config: dict):
    """
    Train an agent as a Celery task.
    
    Args:
        self: Celery task instance
        experiment_id: Experiment ID
        config: Training configuration
        
    Returns:
        Task result
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from ..models import Experiment, ExperimentStatus
    
    # Create database session
    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    
    try:
        # Get experiment
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        if not experiment:
            return {"status": "error", "message": "Experiment not found"}
        
        # Update status to running
        experiment.status = ExperimentStatus.RUNNING
        experiment.started_at = datetime.utcnow()
        db.commit()
        
        # Prepare training command
        run_dir = Path(settings.RUNS_DIRECTORY) / experiment.run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        
        cmd = [
            "python", "/app/scripts/train_agent.py",
            "--env", experiment.task,
            "--agent", experiment.agent,
            "--episodes", str(experiment.episodes or 5),
            "--seed", str(experiment.seed or 42),
            "--out", str(run_dir)
        ]
        
        # Add additional config parameters
        if experiment.trials_per_episode:
            cmd.extend(["--trials", str(experiment.trials_per_episode)])
        
        # Execute training
        self.update_state(state='PROGRESS', meta={'status': 'Training started'})
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=settings.DEFAULT_TIMEOUT_MINUTES * 60
        )
        
        if result.returncode == 0:
            # Training successful
            experiment.status = ExperimentStatus.COMPLETED
            experiment.completed_at = datetime.utcnow()
            experiment.file_path = str(run_dir)
            
            # Run evaluation
            eval_cmd = [
                "python", "/app/scripts/evaluate_agent.py",
                "--run", str(run_dir)
            ]
            subprocess.run(eval_cmd, check=True, timeout=300)
            
            db.commit()
            
            return {
                "status": "success",
                "experiment_id": experiment_id,
                "run_dir": str(run_dir)
            }
        else:
            # Training failed
            experiment.status = ExperimentStatus.FAILED
            experiment.error_message = result.stderr[:1000]  # Limit error message length
            experiment.completed_at = datetime.utcnow()
            db.commit()
            
            return {
                "status": "error",
                "experiment_id": experiment_id,
                "message": result.stderr
            }
    
    except subprocess.TimeoutExpired:
        experiment.status = ExperimentStatus.FAILED
        experiment.error_message = "Training timed out"
        experiment.completed_at = datetime.utcnow()
        db.commit()
        
        return {
            "status": "error",
            "experiment_id": experiment_id,
            "message": "Training timed out"
        }
    
    except Exception as e:
        experiment.status = ExperimentStatus.FAILED
        experiment.error_message = str(e)[:1000]
        experiment.completed_at = datetime.utcnow()
        db.commit()
        
        return {
            "status": "error",
            "experiment_id": experiment_id,
            "message": str(e)
        }
    
    finally:
        db.close()


@celery_app.task(name="training.evaluate_experiment")
def evaluate_experiment_task(experiment_id: int):
    """
    Evaluate an experiment.
    
    Args:
        experiment_id: Experiment ID
        
    Returns:
        Evaluation result
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from ..models import Experiment
    
    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    
    try:
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        if not experiment or not experiment.file_path:
            return {"status": "error", "message": "Experiment not found or no data"}
        
        # Run evaluation
        cmd = [
            "python", "/app/scripts/evaluate_agent.py",
            "--run", experiment.file_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            return {"status": "success", "experiment_id": experiment_id}
        else:
            return {"status": "error", "message": result.stderr}
    
    finally:
        db.close()
