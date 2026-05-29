import requests
import time
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger("agrosense.ingestion.nasa")

NASA_POWER_BASE_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

class NASAPowerAPIClient:
    """
    Automated client for NASA POWER API (NASA Prediction Of Worldwide Energy Resources).
    Fetches daily meteorological records for agricultural coordinates.
    Includes caching, exponential backoff, and linear missing-value imputation.
    """
    def __init__(self, cache_dir: str = "cache/nasa_power"):
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)

    def _get_cache_path(self, lat: float, lon: float, start_date: str, end_date: str) -> str:
        # Generate unique cache file name for coordinates and timeframe
        return os.path.join(self.cache_dir, f"nasa_{lat:.4f}_{lon:.4f}_{start_date}_{end_date}.json")

    def fetch_daily_metrics(
        self, 
        lat: float, 
        lon: float, 
        start_date: datetime, 
        end_date: datetime, 
        retries: int = 3, 
        backoff_factor: float = 2.0
    ) -> Optional[Dict[str, Any]]:
        """
        Queries NASA POWER API for parameters:
        - T2M (Temperature at 2 Meters, C)
        - PRECTOTCORR (Precipitation Corrected, mm/day)
        - RH2M (Relative Humidity at 2 Meters, %)
        - PS (Surface Pressure, kPa)
        - WS2M (Wind Speed at 2 Meters, m/s)
        - ALLSKY_SNDN_LW (Downwelling Longwave Flux, W/m^2)
        """
        start_str = start_date.strftime("%Y%m%d")
        end_str = end_date.strftime("%Y%m%d")
        cache_path = self._get_cache_path(lat, lon, start_str, end_str)

        # 1. Check local cache
        if os.path.exists(cache_path):
            try:
                with open(cache_path, "r") as f:
                    logger.info(f"Retrieving cached NASA weather for {lat}, {lon}")
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Error reading cache at {cache_path}: {e}")

        # 2. Query API with exponential backoff
        params = {
            "parameters": "T2M,PRECTOTCORR,RH2M,PS,WS2M,ALLSKY_SNDN_LW",
            "community": "ag",
            "longitude": f"{lon:.4f}",
            "latitude": f"{lat:.4f}",
            "start": start_str,
            "end": end_str,
            "format": "JSON"
        }

        response = None
        for attempt in range(retries):
            try:
                logger.info(f"Requesting NASA POWER data for {lat}, {lon} (attempt {attempt+1})")
                response = requests.get(NASA_POWER_BASE_URL, params=params, timeout=15)
                
                # Check status and break if success
                if response.status_code == 200:
                    break
                else:
                    logger.warning(f"NASA API returned status {response.status_code}")
            except requests.RequestException as e:
                logger.warning(f"Network exception on attempt {attempt+1}: {e}")
            
            # Apply backoff delay
            sleep_time = backoff_factor ** attempt
            time.sleep(sleep_time)

        if response is None or response.status_code != 200:
            logger.error("Could not fetch weather data from NASA POWER API after multiple retries.")
            return None

        # 3. Parse and clean data (NASA uses -999.0 for missing/fill value)
        data = response.json()
        cleaned_data = self._clean_and_impute(data)

        # 4. Save to Cache
        try:
            with open(cache_path, "w") as f:
                json.dump(cleaned_data, f)
        except Exception as e:
            logger.warning(f"Failed to cache API response: {e}")

        return cleaned_data

    def _clean_and_impute(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Cleans data: identifies NASA's -999.0 fill values and performs
        linear interpolation across neighboring days.
        """
        params_dict = data.get("properties", {}).get("parameter", {})
        
        for param, values in params_dict.items():
            sorted_dates = sorted(values.keys())
            
            # Find index positions of -999.0 fill values
            fill_indices = []
            for idx, date_key in enumerate(sorted_dates):
                if values[date_key] == -999.0 or values[date_key] is None:
                    fill_indices.append(idx)
            
            if not fill_indices:
                continue
                
            logger.info(f"NASA Imputing {len(fill_indices)} missing records for {param}")
            
            # Linear Imputation Loop
            for missing_idx in fill_indices:
                missing_date = sorted_dates[missing_idx]
                
                # Find previous valid value
                prev_val = None
                for idx in range(missing_idx - 1, -1, -1):
                    val = values[sorted_dates[idx]]
                    if val != -999.0 and val is not None:
                        prev_val = val
                        break
                
                # Find next valid value
                next_val = None
                for idx in range(missing_idx + 1, len(sorted_dates)):
                    val = values[sorted_dates[idx]]
                    if val != -999.0 and val is not None:
                        next_val = val
                        break
                
                # Apply interpolation
                if prev_val is not None and next_val is not None:
                    imputed = (prev_val + next_val) / 2.0
                elif prev_val is not None:
                    imputed = prev_val
                elif next_val is not None:
                    imputed = next_val
                else:
                    # Fallback default constants
                    imputed = 25.0 if param == "T2M" else 0.0
                    
                values[missing_date] = imputed

        return data
nasa_client = NASAPowerAPIClient()
