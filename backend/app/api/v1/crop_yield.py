from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.schema import CropPrediction

router = APIRouter()

class CropYieldStats(BaseModel):
    district_name: str
    crop_type: str
    year: int
    predicted_yield: float
    lower_bound: float
    upper_bound: float

@router.get("/compare", response_model=List[CropYieldStats])
def compare_crop_yields(
    crop_type: str = Query(..., description="Crop (e.g. Cotton, Soybean, Rice)"),
    year: int = Query(..., description="Target production year"),
    db: Session = Depends(get_db)
):
    """
    Compares crop yields across districts for a given year and crop type.
    """
    results = db.query(CropPrediction).filter(
        CropPrediction.crop_type == crop_type,
        CropPrediction.year == year
    ).all()
    
    comp_list = []
    for r in results:
        comp_list.append(
            CropYieldStats(
                district_name=r.district.name,
                crop_type=r.crop_type,
                year=r.year,
                predicted_yield=r.predicted_yield,
                lower_bound=r.lower_bound,
                upper_bound=r.upper_bound
            )
        )
        
    return comp_list
