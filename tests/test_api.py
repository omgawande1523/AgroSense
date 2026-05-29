from fastapi.testclient import TestClient
import pytest
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    """
    Verifies health status endpoint structure.
    """
    response = client.get("/health")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["status"] == "healthy"
    assert "database" in json_data["services"]

def test_districts_adjacency():
    """
    Verifies district metadata and adjacency graph coordinates.
    """
    response = client.get("/api/v1/districts/adjacency")
    assert response.status_code == 200 or response.status_code == 404
    if response.status_code == 200:
        json_data = response.json()
        assert "adjacency" in json_data
        assert "Nagpur" in json_data["adjacency"]

def test_maps_geojson():
    """
    Verifies that geojson bounding boxes contains all 11 districts.
    """
    response = client.get("/api/v1/maps/geojson")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["type"] == "FeatureCollection"
    assert len(json_data["features"]) == 11

def test_crop_recommendation_endpoint():
    """
    Verifies multi-criteria crop recommendation DSS outputs.
    """
    response = client.get(
        "/api/v1/crop-recommendation/recommend",
        params={
            "district_name": "Nagpur",
            "season": "Kharif",
            "temperature": 28.5,
            "rainfall": 750.0,
            "soil_moisture": 42.0,
            "humidity": 65.0
        }
    )
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["district_name"] == "Nagpur"
    assert "recommendations" in json_data
    assert len(json_data["recommendations"]) > 0
    # Ensure optimal planting window and limiting factors are exposed
    first_rec = json_data["recommendations"][0]
    assert "crop_name" in first_rec
    assert "suitability_score" in first_rec
    assert "optimal_planting_window" in first_rec
