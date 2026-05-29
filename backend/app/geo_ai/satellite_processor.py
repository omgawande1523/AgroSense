import numpy as np
from typing import Dict, List, Any, Tuple

class SatelliteIndexProcessor:
    """
    Remote Sensing GeoAI Processor modeling MODIS, Sentinel-2, and Landsat-8 spectral channels.
    Calculates index grids (NDVI, NDWI, LST, VHI, and Crop Stress Indices) for spatial district analysis.
    """
    def __init__(self):
        # District center approximations
        self.district_bounds = {
            "Nagpur": {"min_lat": 20.9, "max_lat": 21.4, "min_lon": 78.8, "max_lon": 79.4},
            "Wardha": {"min_lat": 20.5, "max_lat": 21.0, "min_lon": 78.3, "max_lon": 78.9},
            "Chandrapur": {"min_lat": 19.5, "max_lat": 20.4, "min_lon": 78.9, "max_lon": 79.8},
            "Gadchiroli": {"min_lat": 18.7, "max_lat": 20.9, "min_lon": 79.7, "max_lon": 80.6},
            "Bhandara": {"min_lat": 20.9, "max_lat": 21.4, "min_lon": 79.5, "max_lon": 80.1},
            "Gondia": {"min_lat": 20.9, "max_lat": 21.6, "min_lon": 79.9, "max_lon": 80.7},
            "Amravati": {"min_lat": 20.5, "max_lat": 21.8, "min_lon": 76.6, "max_lon": 78.2},
            "Akola": {"min_lat": 20.3, "max_lat": 21.2, "min_lon": 76.6, "max_lon": 77.4},
            "Washim": {"min_lat": 19.6, "max_lat": 20.4, "min_lon": 76.7, "max_lon": 77.7},
            "Buldhana": {"min_lat": 19.8, "max_lat": 21.2, "min_lon": 75.9, "max_lon": 76.8},
            "Yavatmal": {"min_lat": 19.4, "max_lat": 20.7, "min_lon": 77.3, "max_lon": 79.2}
        }

    def compute_ndvi(self, red_band: np.ndarray, nir_band: np.ndarray) -> np.ndarray:
        """
        Calculates NDVI (Normalized Difference Vegetation Index):
        Formula: (NIR - Red) / (NIR + Red)
        """
        denominator = nir_band + red_band
        # Avoid division by zero
        denominator = np.where(denominator == 0, 1e-5, denominator)
        ndvi = (nir_band - red_band) / denominator
        return np.clip(ndvi, -1.0, 1.0)

    def compute_ndwi(self, green_band: np.ndarray, swir_band: np.ndarray) -> np.ndarray:
        """
        Calculates NDWI (Normalized Difference Water Index):
        Formula: (Green - SWIR) / (Green + SWIR)
        """
        denominator = green_band + swir_band
        denominator = np.where(denominator == 0, 1e-5, denominator)
        ndwi = (green_band - swir_band) / denominator
        return np.clip(ndwi, -1.0, 1.0)

    def estimate_lst(self, thermal_band: np.ndarray) -> np.ndarray:
        """
        Estimates Land Surface Temperature (LST) in Celsius from Landsat thermal band.
        Simplified split-window model.
        """
        # Convert DN values to Kelvin, then to Celsius
        lst = (thermal_band * 0.00334 + 0.1)  # Radiance conversion surr
        lst_c = thermal_band * 0.1 - 4.0      # Scale approximation
        return np.clip(lst_c, 15.0, 52.0)     # Temperature bounds in Vidarbha

    def calculate_crop_stress_index(
        self, 
        ndvi: np.ndarray, 
        ndwi: np.ndarray, 
        lst: np.ndarray
    ) -> np.ndarray:
        """
        Computes Crop Stress Index (CSI).
        Combines vegetative greenness, canopy water content, and thermal anomalies.
        """
        # Normalize LST to 0-1 scale (higher LST = higher stress)
        norm_lst = (lst - 15.0) / 37.0
        norm_lst = np.clip(norm_lst, 0.0, 1.0)
        
        # NDVI: higher index = lower stress, invert: (1 - NDVI) / 2
        stress_ndvi = (1.0 - ndvi) / 2.0
        
        # NDWI: water index, lower water = higher stress
        stress_ndwi = (1.0 - ndwi) / 2.0
        
        # Combined weighted stress
        csi = stress_ndvi * 0.4 + stress_ndwi * 0.35 + norm_lst * 0.25
        return np.clip(csi, 0.0, 1.0)

    def generate_district_raster_grid(
        self, 
        district_name: str, 
        grid_size: int = 10
    ) -> Dict[str, Any]:
        """
        Generates simulated Sentinel-2 gridded raster cells for a district coordinate window.
        Returns coordinates and compiled NDVI, NDWI, LST, and CSI layers.
        Useful for rendering heatmaps in Leaflet/SVG.
        """
        bounds = self.district_bounds.get(district_name, self.district_bounds["Nagpur"])
        lats = np.linspace(bounds["min_lat"], bounds["max_lat"], grid_size)
        lons = np.linspace(bounds["min_lon"], bounds["max_lon"], grid_size)
        
        # Set stable random seed based on district name to keep map layers consistent
        seed = sum(ord(char) for char in district_name)
        np.random.seed(seed)
        
        # Generate raw bands [0 - 255]
        red = np.random.uniform(20.0, 80.0, size=(grid_size, grid_size))
        nir = np.random.uniform(100.0, 220.0, size=(grid_size, grid_size))
        green = np.random.uniform(40.0, 110.0, size=(grid_size, grid_size))
        swir = np.random.uniform(60.0, 140.0, size=(grid_size, grid_size))
        thermal = np.random.uniform(320.0, 480.0, size=(grid_size, grid_size))
        
        # Adjust center pixels of district (e.g. urban/lake/arid sectors)
        # Create a water body mock
        green[3:5, 4:6] += 80.0
        swir[3:5, 4:6] -= 50.0
        nir[3:5, 4:6] -= 40.0
        
        # Process indices
        ndvi_grid = self.compute_ndvi(red, nir)
        ndwi_grid = self.compute_ndwi(green, swir)
        lst_grid = self.estimate_lst(thermal)
        csi_grid = self.calculate_crop_stress_index(ndvi_grid, ndwi_grid, lst_grid)
        
        # Compile cells
        cells = []
        for i in range(grid_size):
            for j in range(grid_size):
                cells.append({
                    "lat": float(lats[i]),
                    "lon": float(lons[j]),
                    "ndvi": float(ndvi_grid[i, j]),
                    "ndwi": float(ndwi_grid[i, j]),
                    "lst": float(lst_grid[i, j]),
                    "csi": float(csi_grid[i, j])
                })
                
        return {
            "district": district_name,
            "grid_size": grid_size,
            "bounds": bounds,
            "raster_cells": cells
        }
satellite_processor = SatelliteIndexProcessor()
