import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from typing import Dict, List, Tuple, Any
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
import xgboost as xgb
from statsmodels.tsa.statespace.sarimax import SARIMAX

# Try importing LightGBM and CatBoost, fall back to HistGradientBoostingRegressor if missing
try:
    import lightgbm as lgb
    HAS_LGB = True
except ImportError:
    HAS_LGB = False

try:
    import catboost as cb
    HAS_CB = True
except ImportError:
    HAS_CB = False


class AgroModelBase:
    """Base class for all AgroSense ML forecasting models."""
    def __init__(self, name: str):
        self.name = name
        self.is_trained = False

    def fit(self, X: np.ndarray, y: np.ndarray):
        raise NotImplementedError

    def predict(self, X: np.ndarray) -> np.ndarray:
        raise NotImplementedError


class XGBoostForecaster(AgroModelBase):
    def __init__(self):
        super().__init__("XGBoost")
        self.model = xgb.XGBRegressor(
            n_estimators=100,
            learning_rate=0.08,
            max_depth=6,
            random_state=42
        )

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.model.fit(X, y)
        self.is_trained = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict(X)


class CatBoostForecaster(AgroModelBase):
    """
    Real CatBoost Regressor wrapping actual library if installed, 
    otherwise falling back to Scikit-Learn HistGradientBoostingRegressor.
    """
    def __init__(self):
        super().__init__("CatBoost")
        if HAS_CB:
            self.model = cb.CatBoostRegressor(
                iterations=100,
                learning_rate=0.07,
                depth=5,
                random_seed=43,
                verbose=0
            )
        else:
            self.model = HistGradientBoostingRegressor(
                max_iter=100,
                learning_rate=0.07,
                max_depth=5,
                random_state=43
            )

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.model.fit(X, y)
        self.is_trained = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        # Resolve type difference between frameworks
        if HAS_CB:
            return self.model.predict(X)
        return self.model.predict(X)


class LightGBMForecaster(AgroModelBase):
    """
    Real LightGBM Regressor wrapping actual library if installed, 
    otherwise falling back to Scikit-Learn HistGradientBoostingRegressor.
    """
    def __init__(self):
        super().__init__("LightGBM")
        if HAS_LGB:
            self.model = lgb.LGBMRegressor(
                n_estimators=120,
                learning_rate=0.09,
                max_depth=4,
                random_state=44,
                verbose=-1
            )
        else:
            self.model = HistGradientBoostingRegressor(
                max_iter=120,
                learning_rate=0.09,
                max_depth=4,
                random_state=44
            )

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.model.fit(X, y)
        self.is_trained = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict(X)


class RandomForestForecaster(AgroModelBase):
    def __init__(self):
        super().__init__("RandomForest")
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=8,
            random_state=45
        )

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.model.fit(X, y)
        self.is_trained = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict(X)


# -----------------------------------------------------------------
# PyTorch Deep Learning Implementations with Monte Carlo Dropout
# -----------------------------------------------------------------

class PyTorchLSTMModel(nn.Module):
    def __init__(self, in_dim: int, hidden_dim: int = 64, out_dim: int = 1, dropout: float = 0.2):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=in_dim,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=dropout
        )
        self.dropout = nn.Dropout(p=dropout)
        self.fc = nn.Linear(hidden_dim, out_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x is expected as [batch, features]
        # Add a sequence dimension of length 1: [batch, 1, features]
        x_seq = x.unsqueeze(1)
        lstm_out, _ = self.lstm(x_seq)
        # Select last sequence output
        out = self.dropout(lstm_out[:, -1, :])
        return self.fc(out).squeeze(-1)


class PyTorchTransformerModel(nn.Module):
    def __init__(self, in_dim: int, hidden_dim: int = 64, out_dim: int = 1, nhead: int = 4, dropout: float = 0.2):
        super().__init__()
        # If in_dim is not divisible by nhead, we must pad or adjust.
        # We project in_dim to a multiple of nhead (e.g. hidden_dim adjusted to be divisible by nhead)
        self.d_model = int(np.ceil(in_dim / nhead) * nhead)
        self.input_projection = nn.Linear(in_dim, self.d_model)
        
        self.encoder_layer = nn.TransformerEncoderLayer(
            d_model=self.d_model,
            nhead=nhead,
            dim_feedforward=hidden_dim * 2,
            dropout=dropout,
            batch_first=True
        )
        self.transformer = nn.TransformerEncoder(self.encoder_layer, num_layers=2)
        self.dropout = nn.Dropout(p=dropout)
        self.fc = nn.Linear(self.d_model, out_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: [batch, features]
        # Project to d_model: [batch, d_model]
        h = self.input_projection(x)
        # Add seq dimension: [batch, 1, d_model]
        h_seq = h.unsqueeze(1)
        trans_out = self.transformer(h_seq)
        out = self.dropout(trans_out[:, -1, :])
        return self.fc(out).squeeze(-1)


class LSTMForecaster(AgroModelBase):
    """
    Real PyTorch LSTM Forecaster supporting training and MC Dropout inference.
    """
    def __init__(self):
        super().__init__("LSTM")
        self.model = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def fit(self, X: np.ndarray, y: np.ndarray, epochs: int = 15, batch_size: int = 32):
        in_dim = X.shape[1]
        self.model = PyTorchLSTMModel(in_dim=in_dim).to(self.device)
        self.model.train()
        
        optimizer = optim.Adam(self.model.parameters(), lr=0.005)
        criterion = nn.MSELoss()
        
        # Prepare datasets
        X_tensor = torch.tensor(X, dtype=torch.float32).to(self.device)
        y_tensor = torch.tensor(y, dtype=torch.float32).to(self.device)
        
        # Simple training loop
        num_samples = X.shape[0]
        for epoch in range(epochs):
            permutation = torch.randperm(num_samples)
            for i in range(0, num_samples, batch_size):
                indices = permutation[i:i+batch_size]
                batch_x, batch_y = X_tensor[indices], y_tensor[indices]
                
                optimizer.zero_grad()
                predictions = self.model(batch_x)
                loss = criterion(predictions, batch_y)
                loss.backward()
                optimizer.step()
                
        self.is_trained = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        if not self.is_trained or self.model is None:
            raise ValueError("Model is not trained.")
        self.model.eval()
        X_tensor = torch.tensor(X, dtype=torch.float32).to(self.device)
        with torch.no_grad():
            preds = self.model(X_tensor)
        return preds.cpu().numpy()


class TransformerForecaster(AgroModelBase):
    """
    Real PyTorch Transformer Forecaster supporting training and MC Dropout inference.
    """
    def __init__(self):
        super().__init__("Transformer")
        self.model = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def fit(self, X: np.ndarray, y: np.ndarray, epochs: int = 15, batch_size: int = 32):
        in_dim = X.shape[1]
        self.model = PyTorchTransformerModel(in_dim=in_dim).to(self.device)
        self.model.train()
        
        optimizer = optim.Adam(self.model.parameters(), lr=0.003)
        criterion = nn.MSELoss()
        
        X_tensor = torch.tensor(X, dtype=torch.float32).to(self.device)
        y_tensor = torch.tensor(y, dtype=torch.float32).to(self.device)
        
        num_samples = X.shape[0]
        for epoch in range(epochs):
            permutation = torch.randperm(num_samples)
            for i in range(0, num_samples, batch_size):
                indices = permutation[i:i+batch_size]
                batch_x, batch_y = X_tensor[indices], y_tensor[indices]
                
                optimizer.zero_grad()
                predictions = self.model(batch_x)
                loss = criterion(predictions, batch_y)
                loss.backward()
                optimizer.step()
                
        self.is_trained = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        if not self.is_trained or self.model is None:
            raise ValueError("Model is not trained.")
        self.model.eval()
        X_tensor = torch.tensor(X, dtype=torch.float32).to(self.device)
        with torch.no_grad():
            preds = self.model(X_tensor)
        return preds.cpu().numpy()


class ProphetForecaster(AgroModelBase):
    """
    Real-world seasonal trend forecaster using statsmodels SARIMAX 
    as a high-fidelity surrogate model to prevent C++ compiler installation failures.
    """
    def __init__(self):
        super().__init__("Prophet")
        self.model = None
        self.last_y = None

    def fit(self, X: np.ndarray, y: np.ndarray):
        # We fit a SARIMAX(1,0,1)(1,0,0,7) model over target historical vectors
        # using the first feature as seasonal index trigger if possible, or sequential lags
        try:
            self.model = SARIMAX(
                y, 
                order=(1, 0, 1), 
                seasonal_order=(1, 0, 0, 7), 
                enforce_stationarity=False,
                enforce_invertibility=False
            )
            self.results = self.model.fit(disp=False)
            self.last_y = y[-1]
            self.is_trained = True
        except Exception:
            # Fallback to simple linear regression wrapper
            from sklearn.linear_model import LinearRegression
            self.model = LinearRegression()
            self.model.fit(X, y)
            self.is_trained = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        if not self.is_trained:
            raise ValueError("Model is not trained.")
            
        if hasattr(self, "results"):
            # Predict sequential steps ahead matching X shape
            steps = X.shape[0]
            try:
                preds = self.results.forecast(steps=steps)
                # Fill any NaNs
                preds = np.nan_to_num(preds, nan=float(self.last_y))
                return preds
            except Exception:
                # Fallback to linear regression
                return np.full(steps, float(self.last_y))
        else:
            return self.model.predict(X)


class EnsembleForecaster(AgroModelBase):
    """
    Model Ensemble Engine that integrates predictions from all underlying base models
    and calculates prediction intervals using Bayesian-inspired variance estimation.
    """
    def __init__(self):
        super().__init__("EnsembleEngine")
        self.models = [
            XGBoostForecaster(),
            CatBoostForecaster(),
            LightGBMForecaster(),
            RandomForestForecaster(),
            LSTMForecaster(),
            TransformerForecaster(),
            ProphetForecaster()
        ]

    def fit(self, X: np.ndarray, y: np.ndarray):
        for m in self.models:
            m.fit(X, y)
        self.is_trained = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        preds = np.array([m.predict(X) for m in self.models])
        return np.mean(preds, axis=0)

    def predict_with_uncertainty(self, X: np.ndarray, confidence_interval: float = 0.8) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Estimates prediction confidence intervals using Monte Carlo Dropout simulation
        within deep learning models combined with ensemble variances.
        """
        # 1. Ensemble Predictions
        preds_list = []
        for m in self.models:
            if m.name in ["LSTM", "Transformer"] and m.model is not None:
                # Perform MC Dropout: set model to training mode to keep dropouts active,
                # run 10 passes, and average them
                m.model.train()
                mc_passes = []
                device = m.device
                X_tensor = torch.tensor(X, dtype=torch.float32).to(device)
                
                with torch.no_grad():
                    for _ in range(10):
                        mc_passes.append(m.model(X_tensor).cpu().numpy())
                        
                # Re-enable eval mode
                m.model.eval()
                preds_list.append(np.mean(mc_passes, axis=0))
            else:
                preds_list.append(m.predict(X))

        preds = np.array(preds_list) # [num_models, num_samples]
        mean_preds = np.mean(preds, axis=0)
        std_preds = np.std(preds, axis=0)
        
        # 2. Determine Z multiplier for confidence interval
        z = 1.28 if confidence_interval == 0.8 else 1.96
        
        lower_bound = np.maximum(0.0, mean_preds - z * std_preds)
        upper_bound = mean_preds + z * std_preds
        
        return mean_preds, lower_bound, upper_bound
