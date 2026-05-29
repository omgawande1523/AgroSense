from fastapi import APIRouter, Query, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any
from app.core.database import get_db

router = APIRouter()

class CropRecommendationItem(BaseModel):
    crop_name: str
    suitability_score: float  # 0.0 to 100.0
    predicted_yield_range: str # e.g. "2.4 - 2.8 t/ha"
    yield_confidence_score: float # 0.0 to 1.0 based on anomaly scores
    optimal_planting_window: str
    limiting_factor: str      # e.g. "Low Soil Moisture" or "High Temperature"

class RecommendationResponse(BaseModel):
    district_name: str
    season: str
    input_metrics: Dict[str, float]
    recommendations: List[CropRecommendationItem]

# Crop thresholds mapping for Multi-Criteria Suitability Decision Analysis (MCDA)
CROP_THRESHOLDS = {
    "Cotton": {
        "opt_temp_min": 22.0, "opt_temp_max": 35.0,
        "opt_rain_min": 500.0, "opt_rain_max": 1000.0,
        "opt_moist_min": 35.0, "opt_moist_max": 55.0,
        "optimal_window": "Mid June - Mid July",
        "season": "Kharif"
    },
    "Soybean": {
        "opt_temp_min": 20.0, "opt_temp_max": 32.0,
        "opt_rain_min": 600.0, "opt_rain_max": 950.0,
        "opt_moist_min": 40.0, "opt_moist_max": 65.0,
        "optimal_window": "Late June - Early July",
        "season": "Kharif"
    },
    "Rice": {
        "opt_temp_min": 22.0, "opt_temp_max": 38.0,
        "opt_rain_min": 1100.0, "opt_rain_max": 2000.0,
        "opt_moist_min": 55.0, "opt_moist_max": 85.0,
        "optimal_window": "June - Early July",
        "season": "Kharif"
    },
    "Pigeonpea": {
        "opt_temp_min": 20.0, "opt_temp_max": 35.0,
        "opt_rain_min": 450.0, "opt_rain_max": 800.0,
        "opt_moist_min": 25.0, "opt_moist_max": 45.0,
        "optimal_window": "Early June - Late June",
        "season": "Kharif"
    },
    "Chickpea": {
        "opt_temp_min": 14.0, "opt_temp_max": 25.0,
        "opt_rain_min": 100.0, "opt_rain_max": 350.0,
        "opt_moist_min": 20.0, "opt_moist_max": 40.0,
        "optimal_window": "October - November",
        "season": "Rabi"
    },
    "Wheat": {
        "opt_temp_min": 12.0, "opt_temp_max": 24.0,
        "opt_rain_min": 150.0, "opt_rain_max": 400.0,
        "opt_moist_min": 30.0, "opt_moist_max": 50.0,
        "optimal_window": "Late October - Mid November",
        "season": "Rabi"
    }
}

@router.get("/recommend", response_model=RecommendationResponse)
def recommend_crops(
    district_name: str = Query("Nagpur", description="Name of Vidarbha district"),
    season: str = Query("Kharif", description="Kharif or Rabi"),
    temperature: float = Query(28.5, description="Average temperature in C"),
    rainfall: float = Query(750.0, description="Seasonal rainfall accumulation in mm"),
    soil_moisture: float = Query(42.0, description="Average soil moisture in %"),
    humidity: float = Query(65.0, description="Relative humidity in %")
):
    """
    Predicts the top 5 most suitable crops based on multi-variate crop thresholds,
    returning suitability percentages, limiting parameters, and yield confidence.
    """
    recommendations = []
    
    for crop, thresholds in CROP_THRESHOLDS.items():
        # Only evaluate crops for selected season
        if thresholds["season"] != season:
            continue
            
        # Compute individual parameter suitability scores (0.0 to 1.0)
        # 1. Temperature suitability
        if thresholds["opt_temp_min"] <= temperature <= thresholds["opt_temp_max"]:
            s_temp = 1.0
            lim_temp = ""
        else:
            diff = min(abs(temperature - thresholds["opt_temp_min"]), abs(temperature - thresholds["opt_temp_max"]))
            s_temp = max(0.2, 1.0 - diff * 0.1)
            lim_temp = "High Temperature stress" if temperature > thresholds["opt_temp_max"] else "Low Temperature stress"
            
        # 2. Rainfall suitability
        if thresholds["opt_rain_min"] <= rainfall <= thresholds["opt_rain_max"]:
            s_rain = 1.0
            lim_rain = ""
        else:
            diff = min(abs(rainfall - thresholds["opt_rain_min"]), abs(rainfall - thresholds["opt_rain_max"]))
            s_rain = max(0.1, 1.0 - diff * 0.0015)
            lim_rain = "Excess Rainfall waterlogging" if rainfall > thresholds["opt_rain_max"] else "Water shortage precipitation deficit"
            
        # 3. Moisture suitability
        if thresholds["opt_moist_min"] <= soil_moisture <= thresholds["opt_moist_max"]:
            s_moist = 1.0
            lim_moist = ""
        else:
            diff = min(abs(soil_moisture - thresholds["opt_moist_min"]), abs(soil_moisture - thresholds["opt_moist_max"]))
            s_moist = max(0.15, 1.0 - diff * 0.035)
            lim_moist = "Over-saturated clay root compaction" if soil_moisture > thresholds["opt_moist_max"] else "Root-zone soil drought stress"

        # Combine scores using Weighted Geometric Mean to capture limiting factors
        suitability_idx = (s_temp * 0.3 + s_rain * 0.4 + s_moist * 0.3)
        suitability_percent = round(suitability_idx * 100, 1)
        
        # Determine main limiting factor
        limits = [lim_temp, lim_rain, lim_moist]
        limits_scores = [s_temp, s_rain, s_moist]
        lowest_idx = int(np.argmin(limits_scores))
        limiting_factor = limits[lowest_idx] if limits_scores[lowest_idx] < 0.9 else "None (Optimal)"
        
        # Calculate yield projections
        base_yields = {"Cotton": 2.2, "Soybean": 1.8, "Rice": 3.1, "Pigeonpea": 1.1, "Chickpea": 1.4, "Wheat": 2.5}
        base_y = base_yields.get(crop, 1.5)
        projected_y = base_y * suitability_idx
        y_range = f"{projected_y*0.9:.1f} - {projected_y*1.1:.1f} t/ha"
        
        # Yield confidence score: tracks humidity anomalies & temperature limits
        confidence = float(np.clip(1.0 - (1.0 - suitability_idx) * 0.5 - abs(humidity - 60.0) * 0.005, 0.4, 0.95))
        
        recommendations.append(CropRecommendationItem(
            crop_name=crop,
            suitability_score=suitability_percent,
            predicted_yield_range=y_range,
            yield_confidence_score=round(confidence, 2),
            optimal_planting_window=thresholds["optimal_window"],
            limiting_factor=limiting_factor
        ))
        
    # Sort recommendations by suitability score
    recommendations.sort(key=lambda x: x.suitability_score, reverse=True)
    
    return RecommendationResponse(
        district_name=district_name,
        season=season,
        input_metrics={
            "temperature": temperature,
            "rainfall": rainfall,
            "soil_moisture": soil_moisture,
            "humidity": humidity
        },
        recommendations=recommendations[:5]
    )
