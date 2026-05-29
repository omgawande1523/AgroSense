from fastapi import APIRouter
from app.api.v1 import (
    auth, weather, predictions, risk_analysis, crop_yield,
    forecast, districts, maps, explainability, alerts, admin, crop_recommendation
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(weather.router, prefix="/weather", tags=["Weather Intelligence"])
api_router.include_router(predictions.router, prefix="/predictions", tags=["Predictions Engine"])
api_router.include_router(risk_analysis.router, prefix="/risk-analysis", tags=["Climate Risk Analysis"])
api_router.include_router(crop_yield.router, prefix="/crop-yield", tags=["Crop Yield Analysis"])
api_router.include_router(forecast.router, prefix="/forecast", tags=["Forecasting Center"])
api_router.include_router(districts.router, prefix="/districts", tags=["Vidarbha Districts"])
api_router.include_router(maps.router, prefix="/maps", tags=["Geospatial GIS Maps"])
api_router.include_router(explainability.router, prefix="/explainability", tags=["Explainable AI (XAI)"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["SMS Alerting System"])
api_router.include_router(admin.router, prefix="/admin", tags=["Platform Administration"])
api_router.include_router(crop_recommendation.router, prefix="/crop-recommendation", tags=["Crop Recommendation Engine"])

