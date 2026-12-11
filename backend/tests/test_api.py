"""
Unit tests for FastAPI endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_status_endpoint():
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "drift_threshold" in data

def test_stream_next_endpoint():
    response = client.get("/api/stream/next")
    assert response.status_code == 200
    data = response.json()
    assert "features" in data
    assert "classical_score" in data
    assert "quantum_score" in data
    assert "hybrid_score" in data

def test_experiments_endpoint():
    response = client.post("/api/experiments/run", json={"threshold": 0.35, "stream_length": 100})
    assert response.status_code == 200
    data = response.json()
    assert "modes" in data
    assert "Hybrid 50/50" in data["modes"]

def test_quantum_validate_endpoint():
    response = client.post("/api/quantum/validate", json={"sample_shift": 2.0})
    assert response.status_code == 200
    data = response.json()
    assert "is_validated" in data
