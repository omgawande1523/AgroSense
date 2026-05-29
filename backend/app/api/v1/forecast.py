from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import date, timedelta
from typing import List, Dict, Any
from pydantic import BaseModel
from app.core.database import get_db
from app.models.schema import RainfallPrediction, District

router = APIRouter()

class ForecastItem(BaseModel):
    date: date
    predicted_rainfall: float
    lower_bound: float
    upper_bound: float
    confidence_interval: float = 0.8
    model_used: str

class ForecastResponse(BaseModel):
    district_id: int
    district_name: str
    forecast_type: str  # 7-day, Monthly, Seasonal
    predictions: List[ForecastItem]

@router.get("/7day", response_model=ForecastResponse)
def get_7day_forecast(district_id: int, db: Session = Depends(get_db)):
    district = db.query(District).filter(District.id == district_id).first()
    if not district:
        return {"detail": "District not found"}
        
    preds = db.query(RainfallPrediction).filter(
        RainfallPrediction.district_id == district_id,
        RainfallPrediction.forecast_days_ahead <= 7
    ).order_by(RainfallPrediction.date.asc()).limit(7).all()
    
    items = [
        ForecastItem(
            date=p.date,
            predicted_rainfall=p.predicted_rainfall,
            lower_bound=p.lower_bound,
            upper_bound=p.upper_bound,
            model_used=p.model_used
        ) for p in preds
    ]
    
    return ForecastResponse(
        district_id=district_id,
        district_name=district.name,
        forecast_type="7-day",
        predictions=items
    )

@router.get("/monthly", response_model=ForecastResponse)
def get_monthly_forecast(district_id: int, db: Session = Depends(get_db)):
    district = db.query(District).filter(District.id == district_id).first()
    if not district:
        return {"detail": "District not found"}
        
    # Get monthly forecasts (defined as ahead=30)
    preds = db.query(RainfallPrediction).filter(
        RainfallPrediction.district_id == district_id,
        RainfallPrediction.forecast_days_ahead == 30
    ).order_by(RainfallPrediction.date.asc()).limit(6).all()  # Next 6 months
    
    items = [
        ForecastItem(
            date=p.date,
            predicted_rainfall=p.predicted_rainfall,
            lower_bound=p.lower_bound,
            upper_bound=p.upper_bound,
            model_used=p.model_used
        ) for p in preds
    ]
    
    return ForecastResponse(
        district_id=district_id,
        district_name=district.name,
        forecast_type="Monthly",
        predictions=items
    )

@router.get("/seasonal", response_model=ForecastResponse)
def get_seasonal_forecast(district_id: int, db: Session = Depends(get_db)):
    district = db.query(District).filter(District.id == district_id).first()
    if not district:
        return {"detail": "District not found"}
        
    # Get seasonal forecasts (defined as ahead=90)
    preds = db.query(RainfallPrediction).filter(
        RainfallPrediction.district_id == district_id,
        RainfallPrediction.forecast_days_ahead == 90
    ).order_by(RainfallPrediction.date.asc()).limit(4).all()  # Next 4 seasons
    
    items = [
        ForecastItem(
            date=p.date,
            predicted_rainfall=p.predicted_rainfall,
            lower_bound=p.lower_bound,
            upper_bound=p.upper_bound,
            model_used=p.model_used
        ) for p in preds
    ]
    
    return ForecastResponse(
        district_id=district_id,
        district_name=district.name,
        forecast_type="Seasonal",
        predictions=items
    )
