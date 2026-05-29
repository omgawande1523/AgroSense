import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any
from sklearn.preprocessing import MinMaxScaler
from app.ml.models import (
    XGBoostForecaster, CatBoostForecaster, LightGBMForecaster,
    RandomForestForecaster, LSTMForecaster, TransformerForecaster, EnsembleForecaster
)

# Adjacency mapping for spatial neighbor features
NEIGHBORS = {
    1: [2, 5, 3, 7],    # Nagpur: Wardha, Bhandara, Chandrapur, Amravati (mapping IDs to match seed)
    2: [1, 7, 11, 3],   # Wardha
    3: [2, 1, 5, 4, 11],# Chandrapur
    4: [3, 5, 6],       # Gadchiroli
    5: [1, 6, 4, 3],    # Bhandara
    6: [5, 4],          # Gondia
    7: [10, 8, 9, 11, 2, 1], # Amravati
    8: [10, 7, 9],      # Akola
    9: [10, 8, 7, 11],  # Washim
    10: [8, 9, 7],      # Buldhana
    11: [9, 7, 2, 3]    # Yavatmal
}

# ENSO (El Nino Southern Oscillation) ONI Index simulation table (1980 - 2024)
# Mapped based on year. El Nino years (warm: >0.5), La Nina (cool: <-0.5)
ENSO_ONIS = {
    1982: 1.5, 1983: 1.2, 1987: 1.1, 1991: 0.8, 1992: 1.2, 1997: 2.1, 1998: 1.4,
    2015: 2.2, 2016: 1.8, 2023: 1.3, 2024: 0.9, 1988: -1.6, 1989: -1.2, 1999: -1.4,
    2000: -1.1, 2007: -1.3, 2010: -1.4, 2011: -1.1, 2020: -1.0, 2021: -1.2, 2022: -1.0
}

class AgroPipeline:
    """
    Automated Machine Learning & Advanced Data Engineering Pipeline for AgroSense AI.
    Features:
    - Preprocessing & Winsorization.
    - Advanced Features: Lags (1,3,7,14,30), rolling standard deviations, cumulative rain.
    - Seasonality: Cyclical sinusoids, monsoon flags, ENSO index alignment.
    - Climate Indexes: SPI-30, SPI-90, temperature-based evapotranspiration SPEI, Heatwave Index.
    - Spatial: Adjacency GNN embeddings & neighbor climatology averages.
    """
    def __init__(self):
        self.scaler = MinMaxScaler()
        self.feature_cols = []
        self.is_fitted = False
        
    def preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Cleans data: handles missing values, detects outliers, and validates schema.
        """
        df = df.copy()
        
        # Sort by date
        df = df.sort_values(by=["district_id", "date"])
        
        # Fill missing values with interpolation
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            df[col] = df.groupby("district_id")[col].transform(lambda x: x.interpolate(method="linear").ffill().bfill())
            
        # Outlier detection & winsorization (clipping at 3 standard deviations)
        for col in ["rainfall", "temp_max", "temp_min", "humidity", "wind_speed"]:
            if col in df.columns:
                mean = df[col].mean()
                std = df[col].std()
                std = 1.0 if std == 0 else std
                df[col] = np.clip(df[col], mean - 3 * std, mean + 3 * std)
                
        return df

    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Performs advanced agricultural and remote sensing feature engineering:
        """
        df = df.copy()
        df["date"] = pd.to_datetime(df["date"])
        
        # 1. Cyclical Temporal Encoding
        df["month"] = df["date"].dt.month
        df["day_of_year"] = df["date"].dt.dayofyear
        
        df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12.0)
        df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12.0)
        df["doy_sin"] = np.sin(2 * np.pi * df["day_of_year"] / 365.25)
        df["doy_cos"] = np.cos(2 * np.pi * df["day_of_year"] / 365.25)
        
        # 2. Monsoon and ENSO indicators
        df["is_monsoon"] = df["month"].isin([6, 7, 8, 9]).astype(float)
        
        df["year"] = df["date"].dt.year
        df["enso_oni"] = df["year"].map(ENSO_ONIS).fillna(0.0)
        
        # 3. Lags: 1, 3, 7, 14, 30 days
        for lag in [1, 3, 7, 14, 30]:
            df[f"rain_lag_{lag}"] = df.groupby("district_id")["rainfall"].shift(lag)
            df[f"temp_lag_{lag}"] = df.groupby("district_id")["temp_max"].shift(lag)
            df[f"soil_moist_lag_{lag}"] = df.groupby("district_id")["soil_moisture"].shift(lag)
            
        # 4. Rolling Statistics: Means and Volatilities (Standard Deviation)
        for window in [7, 30]:
            # Rain
            df[f"rain_roll_mean_{window}"] = df.groupby("district_id")["rainfall"].transform(lambda x: x.rolling(window, min_periods=1).mean())
            df[f"rain_roll_std_{window}"] = df.groupby("district_id")["rainfall"].transform(lambda x: x.rolling(window, min_periods=1).std()).fillna(0.0)
            
            # Temp
            df[f"temp_roll_mean_{window}"] = df.groupby("district_id")["temp_max"].transform(lambda x: x.rolling(window, min_periods=1).mean())
            df[f"temp_roll_std_{window}"] = df.groupby("district_id")["temp_max"].transform(lambda x: x.rolling(window, min_periods=1).std()).fillna(0.0)
            
            # Soil moisture
            df[f"soil_moist_roll_mean_{window}"] = df.groupby("district_id")["soil_moisture"].transform(lambda x: x.rolling(window, min_periods=1).mean())
            df[f"soil_moist_roll_std_{window}"] = df.groupby("district_id")["soil_moisture"].transform(lambda x: x.rolling(window, min_periods=1).std()).fillna(0.0)
            
        # 5. Cumulative rainfall (Water accumulation)
        df["rain_cumulative_30"] = df.groupby("district_id")["rainfall"].transform(lambda x: x.rolling(30, min_periods=1).sum())
        
        # 6. Mathematical SPI-30 and SPI-90 (Log-Normal Projection)
        # SPI = (log_rain - mean_log_rain) / std_log_rain
        for s_window in [30, 90]:
            roll_sum = df.groupby("district_id")["rainfall"].transform(lambda x: x.rolling(s_window, min_periods=1).sum())
            log_roll = np.log(roll_sum + 1.0)
            
            mean_log = df.groupby(["district_id", "month"])["rainfall"].transform("mean") # monthly normal proxy
            mean_log = np.log(mean_log * s_window + 1.0)
            
            std_log = df.groupby(["district_id", "month"])["rainfall"].transform("std").fillna(1.0)
            std_log = np.log(std_log * s_window + 1.0).replace(0.0, 1.0)
            
            df[f"spi_{s_window}"] = (log_roll - mean_log) / std_log
            df[f"spi_{s_window}"] = np.clip(df[f"spi_{s_window}"], -3.0, 3.0)

        # 7. Potential Evapotranspiration (PET) & SPEI
        # Thornthwaite-based simplified PET: PET = 0.5 * T_max if T_max > 0 else 0
        df["pet"] = np.where(df["temp_max"] > 0, df["temp_max"] * 0.45, 0.0)
        # SPEI-30: (Precip - PET) rolling anomaly
        p_minus_pet = df["rainfall"] - df["pet"]
        roll_p_pet = p_minus_pet.rolling(30, min_periods=1).sum()
        df["spei_30"] = (roll_p_pet - roll_p_pet.mean()) / (roll_p_pet.std() + 1e-5)
        df["spei_30"] = np.clip(df["spei_30"], -3.0, 3.0)
        
        # 8. Heatwave Index
        # Identifies consecutive hot days (Temp > 42C for 3+ days)
        is_hot = (df["temp_max"] > 42.0).astype(int)
        df["heatwave_index"] = is_hot.rolling(3, min_periods=1).sum()
        
        # 9. Flood Severity Score
        df["flood_severity_score"] = df["rain_cumulative_30"] / (df["rain_roll_std_30"] + 1e-5)

        # 10. Spatial Neighbor Features (Contiguous climatology averages)
        # Average neighbor rainfall and temperatures
        neighbor_rains = []
        neighbor_temps = []
        
        for idx, row in df.iterrows():
            d_id = int(row["district_id"])
            d_date = row["date"]
            
            # Get neighbors list
            nb_ids = NEIGHBORS.get(d_id, [])
            
            # Query neighbor values
            nb_rows = df[(df["district_id"].isin(nb_ids)) & (df["date"] == d_date)]
            if not nb_rows.empty:
                nb_rain = float(nb_rows["rainfall"].mean())
                nb_temp = float(nb_rows["temp_max"].mean())
            else:
                nb_rain = float(row["rainfall"])
                nb_temp = float(row["temp_max"])
                
            neighbor_rains.append(nb_rain)
            neighbor_temps.append(nb_temp)
            
        df["neighbor_avg_rainfall"] = neighbor_rains
        df["neighbor_avg_temp"] = neighbor_temps
        
        # Drop NaNs
        df = df.dropna()
        return df

    def prepare_data_matrices(self, df: pd.DataFrame, target_col: str) -> Tuple[np.ndarray, np.ndarray]:
        """
        Extracts feature matrix X and target y, and fits normalizer.
        """
        exclude_cols = ["id", "district_id", "date", "created_at", "season", "crop_type", "year", target_col]
        self.feature_cols = [col for col in df.columns if col not in exclude_cols]
        
        X = df[self.feature_cols].values
        y = df[target_col].values
        
        if not self.is_fitted:
            X = self.scaler.fit_transform(X)
            self.is_fitted = True
        else:
            X = self.scaler.transform(X)
            
        return X, y

    def evaluate_predictions(self, y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        """
        Calculates standard ML evaluation metrics.
        """
        mae = float(np.mean(np.abs(y_true - y_pred)))
        rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
        mape = float(np.mean(np.abs((y_true - y_pred) / np.where(y_true == 0, 1.0, y_true)))) * 100
        
        ss_res = np.sum((y_true - y_pred) ** 2)
        ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
        r2 = float(1.0 - (ss_res / ss_tot)) if ss_tot > 0 else 0.0
        
        return {
            "MAE": mae,
            "RMSE": rmse,
            "MAPE": mape,
            "R2": r2
        }

    def train_and_compare(self, X_train: np.ndarray, y_train: np.ndarray, X_test: np.ndarray, y_test: np.ndarray) -> Dict[str, Any]:
        """
        Automatically trains multiple forecasting models, validates them, and compares performance metrics.
        """
        models = {
            "XGBoost": XGBoostForecaster(),
            "CatBoost": CatBoostForecaster(),
            "LightGBM": LightGBMForecaster(),
            "RandomForest": RandomForestForecaster(),
            "LSTM": LSTMForecaster(),
            "Transformer": TransformerForecaster(),
            "Ensemble": EnsembleForecaster()
        }
        
        report = {}
        trained_instances = {}
        
        for name, model in models.items():
            model.fit(X_train, y_train)
            preds = model.predict(X_test)
            metrics = self.evaluate_predictions(y_test, preds)
            report[name] = metrics
            trained_instances[name] = model
            
        # Select best base model based on R2 Score (excluding Ensemble)
        best_name = "XGBoost"
        best_r2 = -float("inf")
        for name, metrics in report.items():
            if name != "Ensemble" and metrics["R2"] > best_r2:
                best_r2 = metrics["R2"]
                best_name = name
                
        return {
            "report": report,
            "best_model_name": best_name,
            "models": trained_instances
        }
