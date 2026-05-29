from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import date, timedelta
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.schema import RainfallPrediction, CropPrediction

router = APIRouter()

class RainfallPredOut(BaseModel):
    id: int
    district_id: int
    date: date
    forecast_days_ahead: int
    predicted_rainfall: float
    lower_bound: float
    upper_bound: float
    model_used: str

    class Config:
        from_attributes = True

class CropPredOut(BaseModel):
    id: int
    district_id: int
    year: int
    season: str
    crop_type: str
    predicted_yield: float
    lower_bound: float
    upper_bound: float
    anomaly_score: float
    shap_values: Optional[dict]
    model_used: str

    class Config:
        from_attributes = True

@router.get("/rainfall", response_model=List[RainfallPredOut])
def get_rainfall_predictions(
    district_id: int,
    target_date: Optional[date] = None,
    db: Session = Depends(get_db)
):
    if not target_date:
        target_date = date.today()
        
    preds = db.query(RainfallPrediction).filter(
        RainfallPrediction.district_id == district_id,
        RainfallPrediction.date >= target_date
    ).order_by(RainfallPrediction.date.asc()).all()
    
    return preds

@router.get("/crops", response_model=List[CropPredOut])
def get_crop_predictions(
    district_id: int,
    year: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(CropPrediction).filter(CropPrediction.district_id == district_id)
    if year:
        query = query.filter(CropPrediction.year == year)
    
    return query.all()
