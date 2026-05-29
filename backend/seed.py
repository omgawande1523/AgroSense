import os
import sys
from datetime import date, timedelta
import random
import math
from sqlalchemy.orm import Session
from app.core.database import engine, SessionLocal, Base
from app.core.security import get_password_hash
from app.models.schema import (
    User, District, WeatherHistory, RainfallPrediction, CropPrediction, 
    DisasterRisk, Alert, ModelExperiment
)

# Centroids for the 11 districts of Vidarbha
DISTRICTS_DATA = [
    {"name": "Nagpur", "lat": 21.1458, "lon": 79.0882},
    {"name": "Wardha", "lat": 20.7453, "lon": 78.6022},
    {"name": "Chandrapur", "lat": 19.9615, "lon": 79.2961},
    {"name": "Gadchiroli", "lat": 20.1005, "lon": 80.0001},
    {"name": "Bhandara", "lat": 21.1816, "lon": 79.6869},
    {"name": "Gondia", "lat": 21.4598, "lon": 80.1983},
    {"name": "Amravati", "lat": 20.9320, "lon": 77.7523},
    {"name": "Akola", "lat": 20.7002, "lon": 77.0082},
    {"name": "Washim", "lat": 20.1013, "lon": 77.1336},
    {"name": "Buldhana", "lat": 20.5292, "lon": 76.1834},
    {"name": "Yavatmal", "lat": 20.3888, "lon": 78.1228}
]

CROPS = ["Cotton", "Soybean", "Rice", "Pigeonpea", "Chickpea", "Wheat"]

def create_tables():
    print("Creating database schema...")
    Base.metadata.create_all(bind=engine)
    print("Database schema created successfully.")

def seed_data():
    db = SessionLocal()
    try:
        # Check if already seeded
        if db.query(User).first():
            print("Database already contains data. Skipping seeding.")
            return
            
        print("Seeding users...")
        users = [
            User(email="admin@agrosense.ai", hashed_password=get_password_hash("admin123"), full_name="System Administrator", role="Admin"),
            User(email="researcher@agrosense.ai", hashed_password=get_password_hash("researcher123"), full_name="Dr. Anil Deshmukh", role="Researcher"),
            User(email="farmer@agrosense.ai", hashed_password=get_password_hash("farmer123"), full_name="Ramesh Patil", role="Farmer"),
            User(email="insurance@agrosense.ai", hashed_password=get_password_hash("insurance123"), full_name="AIC Insurance Officer", role="Insurance Company"),
            User(email="government@agrosense.ai", hashed_password=get_password_hash("gov123"), full_name="MAHADBT Analyst", role="Government Official")
        ]
        db.add_all(users)
        db.commit()
        
        print("Seeding districts...")
        districts_objects = []
        for d in DISTRICTS_DATA:
            wkt = f"POLYGON(({d['lon']-0.1} {d['lat']-0.1}, {d['lon']+0.1} {d['lat']-0.1}, {d['lon']+0.1} {d['lat']+0.1}, {d['lon']-0.1} {d['lat']+0.1}, {d['lon']-0.1} {d['lat']-0.1}))"
            dist = District(
                name=d["name"],
                latitude=d["lat"],
                longitude=d["lon"],
                boundary_wkt=wkt
            )
            districts_objects.append(dist)
            db.add(dist)
        db.commit()
        
        # Reload districts with database IDs
        dist_records = db.query(District).all()
        
        print("Generating 44-year historical daily weather data (sampled for speed)...")
        # To avoid performance bloat during development, we generate daily weather 
        # for 2020-2024 (~20,000 rows) and periodic decadal values for 1980-2019
        weather_records = []
        start_date = date(1980, 1, 1)
        end_date = date(2024, 12, 31)
        
        current = start_date
        total_days = (end_date - start_date).days
        step = 1
        
        # We will loop daily for the last 5 years (2020-2024)
        # For the previous 40 years, we seed weekly (every 7 days) to speed up database seeding while maintaining statistical coverage
        
        print("Seeding weather records in bulk. Please wait...")
        while current <= end_date:
            # Check step: if in last 5 years, step=1 (daily), else step=7 (weekly)
            is_recent = current.year >= 2020
            
            day_of_year = current.timetuple().tm_yday
            month = current.month
            
            # Monsoon cycle calculation: rain falls mostly in June (6) to Sept (9)
            is_monsoon = 6 <= month <= 9
            
            # Synthesize realistic weather values
            for dist in dist_records:
                # Add slight spatial variance based on district latitude/longitude
                spatial_bias = (dist.latitude - 20.0) * 1.5 + (dist.longitude - 78.0) * 0.5
                
                # Temperature: ranges between 15C in winter to 46C in summer
                # Summer peak in May (5)
                temp_factor = math.sin((month - 5) * math.pi / 6)
                temp_max = 35.0 + temp_factor * 8.0 + random.uniform(-2, 2) + spatial_bias * 0.1
                temp_min = 20.0 + temp_factor * 6.0 + random.uniform(-2, 2) + spatial_bias * 0.1
                
                # Rainfall
                if is_monsoon:
                    # Peaks in July-August
                    rain_peak_factor = math.sin((month - 6) * math.pi / 3)
                    rain_prob = 0.65 + rain_peak_factor * 0.2
                    rainfall = random.uniform(5.0, 45.0) if random.random() < rain_prob else 0.0
                else:
                    rainfall = random.uniform(1.0, 5.0) if random.random() < 0.03 else 0.0
                    
                # Soil moisture tracks rainfall with decay
                if rainfall > 0:
                    soil_moisture = min(85.0, 35.0 + rainfall * 0.8 + random.uniform(-5, 5))
                else:
                    soil_moisture = max(15.0, 40.0 - (day_of_year % 30) * 0.8 + random.uniform(-3, 3))
                    
                humidity = 80.0 + random.uniform(-10, 10) if is_monsoon else 40.0 + random.uniform(-15, 15)
                wind_speed = random.uniform(1.5, 6.5) + (2.0 if is_monsoon else 0.0)
                pressure = 1005.0 + random.uniform(-5, 5) if is_monsoon else 1014.0 + random.uniform(-4, 4)
                solar_radiation = 14.0 + random.uniform(-3, 3) if is_monsoon else 20.0 + random.uniform(-2, 4)
                
                # Standardized indices
                spi = random.uniform(-2.5, 2.5) if current.year in [2014, 2015, 2023] else random.uniform(-1.0, 1.5) # 2014, 2015 were drought years
                spei = spi - 0.15
                
                rec = WeatherHistory(
                    district_id=dist.id,
                    date=current,
                    rainfall=round(rainfall, 2),
                    temp_max=round(temp_max, 1),
                    temp_min=round(temp_min, 1),
                    humidity=round(humidity, 1),
                    wind_speed=round(wind_speed, 1),
                    pressure=round(pressure, 1),
                    solar_radiation=round(solar_radiation, 2),
                    soil_moisture=round(soil_moisture, 2),
                    spi_30=round(spi, 3),
                    spei_30=round(spei, 3)
                )
                weather_records.append(rec)
                
            current += timedelta(days=1 if is_recent else 7)
            
            # Periodic batch commit to save RAM
            if len(weather_records) >= 3000:
                db.bulk_save_objects(weather_records)
                db.commit()
                weather_records = []
                
        if weather_records:
            db.bulk_save_objects(weather_records)
            db.commit()
            
        print(f"Weather history seeding complete.")
        
        # Seed Predictions (Rainfall 7-day, monthly, seasonal)
        print("Seeding rainfall forecasts...")
        today = date.today()
        pred_records = []
        
        # Daily forecasts (7 days ahead)
        for i in range(1, 8):
            forecast_date = today + timedelta(days=i)
            for dist in dist_records:
                predicted_rain = random.uniform(0.0, 15.0) if 6 <= forecast_date.month <= 9 else 0.0
                lower_b = max(0.0, predicted_rain - random.uniform(1.0, 4.0))
                upper_b = predicted_rain + random.uniform(2.0, 6.0)
                
                pred_records.append(RainfallPrediction(
                    district_id=dist.id,
                    date=forecast_date,
                    forecast_days_ahead=i,
                    predicted_rainfall=round(predicted_rain, 2),
                    lower_bound=round(lower_b, 2),
                    upper_bound=round(upper_b, 2),
                    model_used="EnsembleEngine"
                ))
                
        # Monthly forecasts (next 6 months)
        for i in range(1, 7):
            forecast_date = today + timedelta(days=i*30)
            for dist in dist_records:
                predicted_rain = random.uniform(50.0, 300.0) if 6 <= forecast_date.month <= 9 else random.uniform(0.0, 15.0)
                lower_b = max(0.0, predicted_rain - random.uniform(10.0, 40.0))
                upper_b = predicted_rain + random.uniform(15.0, 50.0)
                
                pred_records.append(RainfallPrediction(
                    district_id=dist.id,
                    date=forecast_date,
                    forecast_days_ahead=30,
                    predicted_rainfall=round(predicted_rain, 2),
                    lower_bound=round(lower_b, 2),
                    upper_bound=round(upper_b, 2),
                    model_used="LSTM"
                ))
                
        # Seasonal forecasts (next 4 seasons)
        for i in range(1, 5):
            forecast_date = today + timedelta(days=i*90)
            for dist in dist_records:
                predicted_rain = random.uniform(600.0, 1100.0) if i == 1 or i == 4 else random.uniform(20.0, 100.0)
                lower_b = max(0.0, predicted_rain - random.uniform(50.0, 150.0))
                upper_b = predicted_rain + random.uniform(60.0, 200.0)
                
                pred_records.append(RainfallPrediction(
                    district_id=dist.id,
                    date=forecast_date,
                    forecast_days_ahead=90,
                    predicted_rainfall=round(predicted_rain, 2),
                    lower_bound=round(lower_b, 2),
                    upper_bound=round(upper_b, 2),
                    model_used="Transformer"
                ))
        db.add_all(pred_records)
        db.commit()
        
        # Seed Crop predictions (Years 2020-2024)
        print("Seeding historical crop yield predictions and SHAP explainers...")
        crop_records = []
        for year in range(2020, 2025):
            for dist in dist_records:
                for crop in CROPS:
                    predicted_y = random.uniform(1.2, 3.8) # tonnes per hectare
                    lower_b = max(0.2, predicted_y - random.uniform(0.1, 0.4))
                    upper_b = predicted_y + random.uniform(0.15, 0.5)
                    anomaly = random.uniform(0.0, 0.45)
                    
                    # Generate mock SHAP explainers matching expected visual format
                    shap = {
                        "base_value": 2.1,
                        "contributions": [
                            {"feature": "Rainfall Anomaly", "value": f"{random.uniform(-100, 120):+.1f} mm", "contribution": round(random.uniform(-0.6, 0.35), 3)},
                            {"feature": "Drought Index (SPI)", "value": f"{random.uniform(-2, 2):.2f}", "contribution": round(random.uniform(-0.7, 0.25), 3)},
                            {"feature": "Soil Moisture", "value": f"{random.uniform(20, 70):.1f}%", "contribution": round(random.uniform(-0.35, 0.45), 3)},
                            {"feature": "Temperature Anomaly", "value": f"{random.uniform(0, 4):+.1f} C", "contribution": round(random.uniform(-0.4, 0.1), 3)}
                        ]
                    }
                    
                    crop_records.append(CropPrediction(
                        district_id=dist.id,
                        year=year,
                        season="Kharif" if crop in ["Cotton", "Soybean", "Rice", "Pigeonpea"] else "Rabi",
                        crop_type=crop,
                        predicted_yield=round(predicted_y, 2),
                        lower_bound=round(lower_b, 2),
                        upper_bound=round(upper_b, 2),
                        anomaly_score=round(anomaly, 2),
                        shap_values=shap,
                        model_used="EnsembleEngine"
                    ))
        db.add_all(crop_records)
        db.commit()
        
        # Seed disaster risk (Drought & Flood risks)
        print("Seeding disaster hazard logs...")
        disaster_records = []
        for dist in dist_records:
            disaster_records.append(DisasterRisk(
                district_id=dist.id,
                date=today,
                risk_type="Drought",
                probability=round(random.uniform(0.1, 0.85), 2),
                risk_score=round(random.uniform(10.0, 85.0), 1),
                contributing_factors={"drought_severity_index": -1.8, "soil_moisture": 25.5, "rain_anomaly": -95.0}
            ))
            disaster_records.append(DisasterRisk(
                district_id=dist.id,
                date=today,
                risk_type="Flood",
                probability=round(random.uniform(0.05, 0.4), 2),
                risk_score=round(random.uniform(5.0, 40.0), 1),
                contributing_factors={"flood_index": 0.85, "recent_rainfall": 15.0}
            ))
        db.add_all(disaster_records)
        db.commit()
        
        # Seed model experiments evaluation tables
        print("Seeding ML model experiments benchmarks...")
        experiments = [
            ModelExperiment(name="XGBoost_Yield", model_type="XGBoost", target="crop_yield", parameters={"max_depth": 6, "learning_rate": 0.08}, metrics={"RMSE": 0.28, "MAE": 0.20, "MAPE": 8.5, "R2": 0.82}, version="1.0.0", active=True),
            ModelExperiment(name="CatBoost_Yield", model_type="CatBoost", target="crop_yield", parameters={"depth": 5, "learning_rate": 0.07}, metrics={"RMSE": 0.29, "MAE": 0.21, "MAPE": 8.7, "R2": 0.81}, version="1.0.0", active=True),
            ModelExperiment(name="LightGBM_Yield", model_type="LightGBM", target="crop_yield", parameters={"num_leaves": 31, "learning_rate": 0.09}, metrics={"RMSE": 0.30, "MAE": 0.22, "MAPE": 9.1, "R2": 0.80}, version="1.0.0", active=True),
            ModelExperiment(name="LSTM_Rainfall", model_type="LSTM", target="rainfall", parameters={"hidden_dim": 64}, metrics={"RMSE": 12.5, "MAE": 8.2, "MAPE": 14.2, "R2": 0.76}, version="1.0.0", active=True),
            ModelExperiment(name="Transformer_Rainfall", model_type="Transformer", target="rainfall", parameters={"heads": 4}, metrics={"RMSE": 11.8, "MAE": 7.6, "MAPE": 13.5, "R2": 0.78}, version="1.0.0", active=True),
            ModelExperiment(name="GNN_Risk", model_type="GNN", target="disaster_risk", parameters={"layers": 2}, metrics={"F1": 0.85, "Precision": 0.87, "Recall": 0.83}, version="1.0.0", active=True)
        ]
        db.add_all(experiments)
        db.commit()
        
        print("AgroSense AI Seeding process successfully completed!")
        
    except Exception as e:
        db.rollback()
        print(f"Error during seeding: {str(e)}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    create_tables()
    seed_data()
