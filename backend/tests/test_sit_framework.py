"""
Unit tests for SIT CSE Concept Drift Framework Modules:
- SQLite Storage Layer (5 databases: telemetry, baseline, drift, events, results)
- Feature Engineering Layer (16 Traffic Features)
- Time Windowing Layer (5s, 10s, 30s, 60s)
- Classical Engine (JSD, Wasserstein Distance, Z-Score Thresholds)
- Quantum Engine (Density Matrix, Fidelity, Trace Distance, Hermiticity Validation)
- Hybrid Decision Fusion S_hybrid = alpha * S_classical + beta * S_quantum
"""

import os
import time
import pytest
import numpy as np

from backend.app.core.db import SQLiteStorageManager
from backend.app.core.feature_extractor import FeatureExtractor, FEATURE_NAMES
from backend.app.core.time_window_manager import TimeWindowManager
from backend.app.core.classical_drift import ClassicalDriftDetector
from backend.app.core.quantum_drift import QuantumDriftDetector
from backend.app.core.hybrid_drift import HybridDriftDetector


def test_feature_extractor_16_features():
    assert len(FEATURE_NAMES) == 16

    mock_requests = [
        {"timestamp": time.time(), "client_ip": "192.168.1.1", "method": "GET", "path": "/", "status_code": 200, "response_time_ms": 25.0, "payload_size": 150, "user_id": "u1", "is_login_fail": False, "is_error": False},
        {"timestamp": time.time(), "client_ip": "192.168.1.2", "method": "POST", "path": "/login", "status_code": 401, "response_time_ms": 40.0, "payload_size": 250, "user_id": "admin", "is_login_fail": True, "is_error": True},
        {"timestamp": time.time(), "client_ip": "192.168.1.3", "method": "GET", "path": "/api/items", "status_code": 200, "response_time_ms": 30.0, "payload_size": 300, "user_id": "u2", "is_login_fail": False, "is_error": False},
        {"timestamp": time.time(), "client_ip": "192.168.1.1", "method": "GET", "path": "/api/search", "status_code": 500, "response_time_ms": 120.0, "payload_size": 400, "user_id": "u1", "is_login_fail": False, "is_error": True}
    ]

    features = FeatureExtractor.extract_16_features(mock_requests, window_duration_s=10.0)
    assert len(features) == 16
    assert not np.isnan(features).any()

    # Check normalization
    norm = FeatureExtractor.normalize_features(features)
    assert len(norm) == 16
    assert (norm >= 0.0).all() and (norm <= 1.0).all()

    # Verify specific feature values
    feats_dict = FeatureExtractor.features_to_dict(features)
    assert feats_dict["failed_login_count"] == 1.0
    assert feats_dict["unique_ips"] == 3.0


def test_sqlite_5_databases(tmp_path):
    storage = SQLiteStorageManager(db_dir=str(tmp_path))

    # 1. Telemetry
    storage.log_telemetry({"path": "/api/test", "status_code": 200, "response_time_ms": 15.0})
    telemetry = storage.get_recent_telemetry(10)
    assert len(telemetry) >= 1
    assert telemetry[0]["path"] == "/api/test"

    # 2. Baseline
    storage.save_baseline(10, 50, [0.1]*16, [0.05]*16, [[0.5, 0.0], [0.0, 0.5]])
    base = storage.get_active_baseline()
    assert base is not None
    assert base["window_size_seconds"] == 10

    # 3. Drift
    storage.log_drift_measurement({"step": 1, "classical_score": 0.2, "quantum_score": 0.3, "hybrid_score": 0.25, "is_drift": 0})
    drifts = storage.get_recent_drift(10)
    assert len(drifts) >= 1

    # 4. Events
    storage.log_security_event({"severity": "CRITICAL", "traffic_signature": "Brute-force", "hybrid_score": 0.65})
    evts = storage.get_recent_events(10)
    assert len(evts) >= 1

    # 5. DB status inspection
    status = storage.get_database_status()
    assert "telemetry.db" in status
    assert "baseline.db" in status
    assert "drift.db" in status
    assert "events.db" in status
    assert "results.db" in status


def test_classical_jsd_and_wasserstein():
    detector = ClassicalDriftDetector()
    rng = np.random.RandomState(42)

    w_ref = rng.normal(0, 1, size=(50, 16))
    w_same = w_ref.copy()
    w_shifted = rng.normal(3.0, 2.0, size=(50, 16))

    res_same = detector.analyze(w_ref, w_same)
    assert res_same["jsd"] < 0.15
    assert res_same["wasserstein"] < 0.15
    assert res_same["z_score_max"] < 1.0

    res_shift = detector.analyze(w_ref, w_shifted)
    assert res_shift["jsd"] > 0.40
    assert res_shift["wasserstein"] > 0.40
    assert res_shift["z_score_max"] > 2.0
    assert res_shift["classical_score"] > res_same["classical_score"]


def test_quantum_hermiticity_validation():
    detector = QuantumDriftDetector()
    rng = np.random.RandomState(42)

    w_ref = rng.normal(0, 1, size=(50, 16))
    rho = detector.window_density_matrix(w_ref)

    val = detector.validate_hermiticity(rho)
    assert val["is_hermitian"] is True
    assert val["is_unit_trace"] is True
    assert abs(val["trace"] - 1.0) < 1e-4
    assert val["is_positive_semidefinite"] is True


def test_hybrid_weights_configuration():
    detector = HybridDriftDetector(threshold=0.35, classical_weight=0.7, quantum_weight=0.3)
    assert detector.classical_weight == 0.7
    assert detector.quantum_weight == 0.3

    detector.set_weights(0.4, 0.6)
    assert abs(detector.classical_weight - 0.4) < 1e-5
    assert abs(detector.quantum_weight - 0.6) < 1e-5
