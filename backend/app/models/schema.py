from sqlalchemy import Column, Integer, String, Float, Date, Boolean, ForeignKey, JSON, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    role = Column(String, default="Farmer")  # Admin, Researcher, Government Official, Farmer, Insurance Company
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class District(Base):
    __tablename__ = "districts"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    boundary_wkt = Column(String, nullable=True)  # Store boundary in Well-Known Text format (WKT)
    
    weather_history = relationship("WeatherHistory", back_populates="district", cascade="all, delete-orphan")
    predictions = relationship("RainfallPrediction", back_populates="district", cascade="all, delete-orphan")
    crop_predictions = relationship("CropPrediction", back_populates="district", cascade="all, delete-orphan")
    disaster_risks = relationship("DisasterRisk", back_populates="district", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="district", cascade="all, delete-orphan")

class WeatherHistory(Base):
    __tablename__ = "weather_history"
    
    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    date = Column(Date, index=True, nullable=False)
    
    rainfall = Column(Float, nullable=False)  # in mm
    temp_max = Column(Float, nullable=False)  # in C
    temp_min = Column(Float, nullable=False)  # in C
    humidity = Column(Float, nullable=False)  # in %
    wind_speed = Column(Float, nullable=False)  # in m/s
    pressure = Column(Float, nullable=True)   # in hPa
    solar_radiation = Column(Float, nullable=True)  # in MJ/m2
    soil_moisture = Column(Float, nullable=True)    # in %
    
    spi_30 = Column(Float, nullable=True)  # Standardized Precipitation Index 30-day
    spei_30 = Column(Float, nullable=True) # Standardized Precipitation Evapotranspiration Index
    
    district = relationship("District", back_populates="weather_history")
    __table_args__ = (UniqueConstraint("district_id", "date", name="uq_district_weather_date"),)

class RainfallPrediction(Base):
    __tablename__ = "rainfall_predictions"
    
    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    date = Column(Date, index=True, nullable=False)
    forecast_days_ahead = Column(Integer, nullable=False)  # 1 to 7 for daily, 30 for monthly, 90 for seasonal
    predicted_rainfall = Column(Float, nullable=False)
    lower_bound = Column(Float, nullable=False)  # Bayesian uncertainty 10th percentile
    upper_bound = Column(Float, nullable=False)  # Bayesian uncertainty 90th percentile
    model_used = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    district = relationship("District", back_populates="predictions")

class CropPrediction(Base):
    __tablename__ = "crop_predictions"
    
    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    year = Column(Integer, nullable=False)
    season = Column(String, nullable=False)  # Kharif, Rabi, Summer
    crop_type = Column(String, nullable=False) # Cotton, Soybean, Rice, Pigeonpea, Chickpea, etc.
    predicted_yield = Column(Float, nullable=False)  # tonnes per hectare
    lower_bound = Column(Float, nullable=False)
    upper_bound = Column(Float, nullable=False)
    anomaly_score = Column(Float, default=0.0)      # Climate anomalies impact index
    shap_values = Column(JSON, nullable=True)        # Feature importance details
    model_used = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    district = relationship("District", back_populates="crop_predictions")

class DisasterRisk(Base):
    __tablename__ = "disaster_risks"
    
    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    date = Column(Date, index=True, nullable=False)
    risk_type = Column(String, nullable=False)       # Drought, Flood, Crop Disease, Heatwave
    probability = Column(Float, nullable=False)      # 0.0 to 1.0
    risk_score = Column(Float, nullable=False)       # 0.0 to 100.0
    contributing_factors = Column(JSON, nullable=True) # Feature contributions to high risk
    created_at = Column(DateTime, default=datetime.utcnow)
    
    district = relationship("District", back_populates="disaster_risks")

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    date = Column(Date, default=datetime.utcnow)
    risk_type = Column(String, nullable=False)
    message = Column(String, nullable=False)
    phone_number = Column(String, nullable=False)
    language = Column(String, default="English")     # English, Hindi, Marathi
    status = Column(String, default="Sent")           # Sent, Failed, Queued
    
    district = relationship("District", back_populates="alerts")

class ModelExperiment(Base):
    __tablename__ = "model_experiments"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    model_type = Column(String, nullable=False)      # XGBoost, CatBoost, LightGBM, Random Forest, LSTM, Transformer, GNN
    target = Column(String, nullable=False)          # Rainfall, Crop Yield, Risk
    parameters = Column(JSON, nullable=True)
    metrics = Column(JSON, nullable=True)            # RMSE, MAE, MAPE, R2, Precision, Recall, F1
    version = Column(String, nullable=False)
    active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
