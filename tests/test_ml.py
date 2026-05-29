import numpy as np
import torch
import pytest
from app.ml.gnn import VidarbhaGNN
from app.ml.models import EnsembleForecaster, LSTMForecaster, TransformerForecaster
from app.geo_ai.satellite_processor import satellite_processor
from app.services.explain_service import explain_service

def test_pytorch_gnn_architectures():
    """
    Validates GCN, GraphSAGE, and GAT propagation layers in PyTorch.
    """
    # 1. GAT (Default)
    gnn_gat = VidarbhaGNN(model_type="GAT")
    x = torch.randn(11, 4)
    out_gat = gnn_gat(x)
    assert out_gat.shape == (11, 2)
    
    # 2. GCN
    gnn_gcn = VidarbhaGNN(model_type="GCN")
    out_gcn = gnn_gcn(x)
    assert out_gcn.shape == (11, 2)
    
    # 3. GraphSAGE
    gnn_sage = VidarbhaGNN(model_type="GraphSAGE")
    out_sage = gnn_sage(x)
    assert out_sage.shape == (11, 2)

def test_gnn_propagate_risk():
    """
    Verifies risk propagation coordinates and ranges.
    """
    gnn = VidarbhaGNN(model_type="GAT")
    base_risks = {"Nagpur": 0.8, "Amravati": 0.5}
    propagated = gnn.propagate_risk(base_risks)
    assert len(propagated) == 11
    for name, val in propagated.items():
        assert 0.0 <= val <= 1.0

def test_pytorch_forecasters_mc_dropout():
    """
    Validates deep recurrent and attention networks training and Monte Carlo dropout bounds.
    """
    # Create fake training data
    X = np.random.randn(20, 10).astype(np.float32)
    y = np.random.uniform(5.0, 35.0, 20).astype(np.float32)
    
    # 1. LSTM
    lstm = LSTMForecaster()
    lstm.fit(X, y, epochs=2, batch_size=5)
    pred_lstm = lstm.predict(X)
    assert pred_lstm.shape == (20,)
    
    # 2. Transformer
    trans = TransformerForecaster()
    trans.fit(X, y, epochs=2, batch_size=5)
    pred_trans = trans.predict(X)
    assert pred_trans.shape == (20,)
    
    # 3. Ensemble MC Dropout bounds
    ensemble = EnsembleForecaster()
    ensemble.fit(X, y)
    mean, lower, upper = ensemble.predict_with_uncertainty(X)
    assert mean.shape == (20,)
    assert lower.shape == (20,)
    assert upper.shape == (20,)
    assert np.all(upper >= lower)

def test_satellite_indices_formulas():
    """
    Tests remote sensing spectral equations and raster bounds.
    """
    red = np.array([10.0, 20.0])
    nir = np.array([90.0, 80.0])
    green = np.array([30.0, 40.0])
    swir = np.array([50.0, 60.0])
    thermal = np.array([250.0, 300.0])
    
    ndvi = satellite_processor.compute_ndvi(red, nir)
    assert np.all(ndvi >= -1.0) and np.all(ndvi <= 1.0)
    
    ndwi = satellite_processor.compute_ndwi(green, swir)
    assert np.all(ndwi >= -1.0) and np.all(ndwi <= 1.0)
    
    lst = satellite_processor.estimate_lst(thermal)
    assert np.all(lst >= 15.0) and np.all(lst <= 52.0)
    
    csi = satellite_processor.calculate_crop_stress_index(ndvi, ndwi, lst)
    assert np.all(csi >= 0.0) and np.all(csi <= 1.0)
    
    # Grid output test
    grid = satellite_processor.generate_district_raster_grid("Nagpur", grid_size=5)
    assert grid["grid_size"] == 5
    assert len(grid["raster_cells"]) == 25
    assert "ndvi" in grid["raster_cells"][0]

def test_shap_explain_precision():
    """
    Validates explain_service SHAP output shapes, force plots, and dependence plots.
    """
    features = {"ndvi": 0.65, "ndwi": 0.42, "drought_severity_index": -1.2, "temp_anomaly": 2.1}
    waterfall = explain_service.get_local_waterfall(features, 2.30, "crop_yield")
    
    # Check sum-to-prediction precision
    sum_contrib = sum(c["contribution"] for c in waterfall["contributions"])
    assert abs((waterfall["base_value"] + sum_contrib) - 2.30) < 1e-5
    
    # Force Plot
    force = explain_service.get_force_plot(features, 2.30)
    assert "positive_forces" in force
    assert "negative_forces" in force
    
    # Dependence Plot
    dep = explain_service.get_dependence_data("ndvi")
    assert len(dep) == 50
    assert "interaction_value" in dep[0]
