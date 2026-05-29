from fastapi import APIRouter
from typing import Dict, Any

router = APIRouter()

# Centroid and boundary approximations for the 11 districts
DISTRICT_COORDINATES = {
    "Nagpur": {"lat": 21.1458, "lon": 79.0882},
    "Wardha": {"lat": 20.7453, "lon": 78.6022},
    "Chandrapur": {"lat": 19.9615, "lon": 79.2961},
    "Gadchiroli": {"lat": 20.1005, "lon": 80.0001},
    "Bhandara": {"lat": 21.1816, "lon": 79.6869},
    "Gondia": {"lat": 21.4598, "lon": 80.1983},
    "Amravati": {"lat": 20.9320, "lon": 77.7523},
    "Akola": {"lat": 20.7002, "lon": 77.0082},
    "Washim": {"lat": 20.1013, "lon": 77.1336},
    "Buldhana": {"lat": 20.5292, "lon": 76.1834},
    "Yavatmal": {"lat": 20.3888, "lon": 78.1228}
}

@router.get("/geojson", response_model=Dict[str, Any])
def get_geojson():
    """
    Returns a custom approximate GeoJSON FeatureCollection containing 
    bounding polygons for the 11 districts of Vidarbha, Maharashtra.
    """
    features = []
    
    # Generate simple square polygons centered on each district's centroid
    # for visualization in standard Leaflet / JS clients.
    for name, coords in DISTRICT_COORDINATES.items():
        lat = coords["lat"]
        lon = coords["lon"]
        d = 0.18 # Half-width of district box
        
        polygon_coords = [
            [
                [lon - d, lat - d],
                [lon + d, lat - d],
                [lon + d, lat + d],
                [lon - d, lat + d],
                [lon - d, lat - d]
            ]
        ]
        
        features.append({
            "type": "Feature",
            "properties": {
                "name": name,
                "latitude": lat,
                "longitude": lon
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": polygon_coords
            }
        })
        
    return {
        "type": "FeatureCollection",
        "features": features
    }
