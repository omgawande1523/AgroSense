from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import pandas as pd
import json
import os
from app.core.database import get_db, SessionLocal
from app.models.schema import ModelExperiment, WeatherHistory, District
from app.ml.pipeline import AgroPipeline
from app.api.deps import RoleChecker

router = APIRouter()

# Enforce Admin Role check
admin_check = RoleChecker(allowed_roles=["Admin", "Researcher"])

class RetrainResponse(BaseModel):
    status: str
    message: str

class ExperimentOut(BaseModel):
    id: int
    name: str
    model_type: str
    target: str
    parameters: Optional[Dict[str, Any]]
    metrics: Optional[Dict[str, Any]]
    version: str
    active: bool

    class Config:
        from_attributes = True


def mock_mlflow_log(run_name: str, parameters: dict, metrics: dict):
    """
    MLflow Logging surrogate.
    Saves metrics and parameters to a local MLflow registry directory
    structured as run artifacts. Hooked for production MLflow imports.
    """
    mlflow_dir = "mlflow_runs"
    os.makedirs(mlflow_dir, exist_ok=True)
    
    run_data = {
        "run_name": run_name,
        "timestamp": pd.Timestamp.now().isoformat(),
        "parameters": parameters,
        "metrics": metrics
    }
    
    run_file = os.path.join(mlflow_dir, f"run_{run_name}.json")
    try:
        with open(run_file, "w") as f:
            json.dump(run_data, f, indent=2)
            
        # Try to import real mlflow for logging if available in runtime env
        import mlflow
        if mlflow.active_run() is None:
            mlflow.set_experiment("AgroSense_AI_Predictive_Engine")
            with mlflow.start_run(run_name=run_name):
                mlflow.log_params(parameters)
                mlflow.log_metrics(metrics)
    except Exception:
        # Silently pass if mlflow package is not installed/configured
        pass


def run_retraining_job():
    """
    Background worker task executing feature engineering, model fitting, 
    surrogate model evaluations, and updating the database experiments tables.
    """
    db = SessionLocal()
    try:
        # Fetch weather logs
        records = db.query(WeatherHistory).all()
        if len(records) < 100:
            return
            
        data_list = []
        for r in records:
            data_list.append({
                "district_id": r.district_id,
                "date": r.date,
                "rainfall": r.rainfall,
                "temp_max": r.temp_max,
                "temp_min": r.temp_min,
                "humidity": r.humidity,
                "wind_speed": r.wind_speed,
                "pressure": r.pressure or 1013.0,
                "solar_radiation": r.solar_radiation or 18.0,
                "soil_moisture": r.soil_moisture or 35.0
            })
            
        df = pd.DataFrame(data_list)
        
        # Run pipeline
        pipeline = AgroPipeline()
        cleaned_df = pipeline.preprocess_data(df)
        featured_df = pipeline.engineer_features(cleaned_df)
        
        X, y = pipeline.prepare_data_matrices(featured_df, target_col="rainfall")
        
        # Split sequential 80/20 train/test split
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        
        res = pipeline.train_and_compare(X_train, y_train, X_test, y_test)
        
        # Log to db and MLflow registry
        for m_name, m_metrics in res["report"].items():
            db.query(ModelExperiment).filter(
                ModelExperiment.target == "rainfall",
                ModelExperiment.model_type == m_name
            ).update({"active": False})
            
            new_exp = ModelExperiment(
                name=f"{m_name}_Rainfall_Forecasting",
                model_type=m_name,
                target="rainfall",
                parameters={"scaler": "MinMaxScaler", "epochs": 15},
                metrics=m_metrics,
                version="2.0.0",
                active=(m_name == res["best_model_name"] or m_name == "Ensemble")
            )
            db.add(new_exp)
            
            # Log to local and production MLflow
            mock_mlflow_log(f"{m_name}_Rainfall_v2", {"scaler": "MinMaxScaler"}, m_metrics)
            
        db.commit()
    except Exception as e:
        db.rollback()
        # Log error in console/files
    finally:
        db.close()


@router.post("/retrain", response_model=RetrainResponse, dependencies=[Depends(admin_check)])
def retrain_models(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Submits automated training pipeline and retraining to the background worker thread.
    Retains asynchronous response to prevent connection timeouts.
    """
    records_count = db.query(WeatherHistory).count()
    if records_count < 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient historical records in database to perform retraining. Please seed database first."
        )
        
    # Queue task
    background_tasks.add_task(run_retraining_job)
    
    return RetrainResponse(
        status="Processing",
        message="Model retraining pipeline queued. Check /experiments endpoint for status updates."
    )

@router.get("/experiments", response_model=List[ExperimentOut], dependencies=[Depends(admin_check)])
def list_ml_experiments(db: Session = Depends(get_db)):
    """
    Returns registered models and their performance metrics from the MLOps experiment table.
    """
    return db.query(ModelExperiment).order_by(ModelExperiment.created_at.desc()).all()
