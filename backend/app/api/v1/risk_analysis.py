from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import date
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.schema import DisasterRisk

router = APIRouter()

class RiskOut(BaseModel):
    id: int
    district_id: int
    date: date
    risk_type: str
    probability: float
    risk_score: float
    contributing_factors: Optional[dict]

    class Config:
        from_attributes = True

@router.get("/current", response_model=List[RiskOut])
def get_current_risk(
    district_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(DisasterRisk)
    if district_id:
        query = query.filter(DisasterRisk.district_id == district_id)
        
    # Get latest risks by date
    latest_date = db.query(DisasterRisk.date).order_by(DisasterRisk.date.desc()).first()
    if latest_date:
        query = query.filter(DisasterRisk.date == latest_date[0])
        
    return query.all()

@router.get("/history", response_model=List[RiskOut])
def get_risk_history(
    district_id: int,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db)
):
    history = db.query(DisasterRisk).filter(
        DisasterRisk.district_id == district_id,
        DisasterRisk.date >= start_date,
        DisasterRisk.date <= end_date
    ).order_by(DisasterRisk.date.asc()).all()
    
    return history
