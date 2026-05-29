from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from datetime import date
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.schema import WeatherHistory

router = APIRouter()

class WeatherOut(BaseModel):
    id: int
    district_id: int
    date: date
    rainfall: float
    temp_max: float
    temp_min: float
    humidity: float
    wind_speed: float
    pressure: Optional[float]
    solar_radiation: Optional[float]
    soil_moisture: Optional[float]
    spi_30: Optional[float]
    spei_30: Optional[float]

    class Config:
        from_attributes = True

@router.get("/history", response_model=List[WeatherOut])
def get_historical_weather(
    district_id: int,
    start_date: date = Query(..., description="Start date of history (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date of history (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    history = db.query(WeatherHistory).filter(
        WeatherHistory.district_id == district_id,
        WeatherHistory.date >= start_date,
        WeatherHistory.date <= end_date
    ).order_by(WeatherHistory.date.asc()).all()
    
    return history
