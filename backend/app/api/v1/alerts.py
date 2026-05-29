from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.schema import Alert, District
from app.services.alert_service import alert_service

router = APIRouter()

class AlertCreate(BaseModel):
    district_id: int
    risk_type: str  # Heavy Rainfall, Drought Warning, Flood Warning, Crop Disease Climate conditions, Seasonal Advisory
    phone_number: str
    language: str = "English"  # English, Hindi, Marathi

class AlertOut(BaseModel):
    id: int
    district_id: int
    date: str
    risk_type: str
    message: str
    phone_number: str
    language: str
    status: str

    class Config:
        from_attributes = True

@router.post("/send", response_model=AlertOut)
def send_early_warning_alert(
    payload: AlertCreate,
    db: Session = Depends(get_db)
):
    district = db.query(District).filter(District.id == payload.district_id).first()
    if not district:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="District not found"
        )
        
    alert_record = alert_service.create_and_send_alert(
        db=db,
        district_id=payload.district_id,
        district_name=district.name,
        risk_type=payload.risk_type,
        phone_number=payload.phone_number,
        language=payload.language
    )
    
    # Return formatted response
    return AlertOut(
        id=alert_record.id,
        district_id=alert_record.district_id,
        date=alert_record.date.strftime("%Y-%m-%d"),
        risk_type=alert_record.risk_type,
        message=alert_record.message,
        phone_number=alert_record.phone_number,
        language=alert_record.language,
        status=alert_record.status
    )

@router.get("/history", response_model=List[AlertOut])
def get_alerts_history(
    district_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Alert)
    if district_id:
        query = query.filter(Alert.district_id == district_id)
        
    records = query.order_by(Alert.date.desc()).all()
    
    return [
        AlertOut(
            id=r.id,
            district_id=r.district_id,
            date=r.date.strftime("%Y-%m-%d") if r.date else "",
            risk_type=r.risk_type,
            message=r.message,
            phone_number=r.phone_number,
            language=r.language,
            status=r.status
        ) for r in records
    ]
