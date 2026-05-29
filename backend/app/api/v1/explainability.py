from fastapi import APIRouter, Query, Depends
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.services.explain_service import explain_service

router = APIRouter()

class FeatureImportanceItem(BaseModel):
    feature: str
    importance: float

class ContributionItem(BaseModel):
    feature: str
    value: str
    contribution: float

class WaterfallResponse(BaseModel):
    base_value: float
    prediction_value: float
    contributions: List[ContributionItem]

class TextExplanationResponse(BaseModel):
    explanation: str

@router.get("/global", response_model=List[FeatureImportanceItem])
def get_global_explanations(
    target: str = Query("crop_yield", description="Target model (crop_yield or rainfall)")
):
    return explain_service.get_global_importance(target=target)

@router.get("/local", response_model=WaterfallResponse)
def get_local_explanations(
    predicted_yield: float = Query(2.45, description="The forecasted crop yield"),
    drought_index: float = Query(-1.8, description="Current drought severity index"),
    rain_anomaly: float = Query(-85.0, description="Rainfall anomaly relative to normals"),
    soil_moisture: float = Query(28.0, description="Current soil moisture"),
    temp_anomaly: float = Query(3.2, description="Temperature anomaly in C")
):
    features = {
        "drought_severity_index": drought_index,
        "rainfall_anomaly": rain_anomaly,
        "soil_moisture": soil_moisture,
        "temp_anomaly": temp_anomaly
    }
    
    return explain_service.get_local_waterfall(
        features_dict=features,
        prediction_value=predicted_yield,
        target="crop_yield"
    )

@router.get("/risk-text", response_model=TextExplanationResponse)
def get_risk_text_explanation(
    risk_type: str = Query("Drought", description="Drought or Flood"),
    probability: float = Query(0.85, description="Calculated probability (0-1)"),
    drought_index: float = Query(-1.8),
    soil_moisture: float = Query(28.0),
    rain_anomaly: float = Query(-85.0)
):
    metrics = {
        "drought_severity_index": drought_index,
        "soil_moisture": soil_moisture,
        "rain_anomaly": rain_anomaly
    }
    
    explanation_text = explain_service.explain_risk(
        risk_type=risk_type,
        probability=probability,
        district_metrics=metrics
    )
    
    return TextExplanationResponse(explanation=explanation_text)
