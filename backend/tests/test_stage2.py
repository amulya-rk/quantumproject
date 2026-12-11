"""
Unit tests for Stage 2 modules:
- Online Streaming ML (River Hoeffding Tree)
- CICIDS2017 Adapter
- Qiskit Aer Validation
- Stream Experiments Evaluator & Ablation Study
"""

import pytest
import numpy as np
from backend.app.core.streaming_ml import OnlineStreamingClassifier
from backend.app.core.dataset_adapter import CICIDS2017Adapter
from backend.app.core.qiskit_validator import QiskitQuantumValidator
from backend.app.core.evaluator import StreamExperimentEvaluator

def test_online_streaming_classifier():
    classifier = OnlineStreamingClassifier()

    for i in range(20):
        features = [float(i * 0.1), float(-i * 0.1), 0.5, -0.5]
        label = 1 if i > 10 else 0
        res = classifier.predict_and_learn(features, label)
        assert "rolling_accuracy" in res
        assert "cumulative_accuracy" in res

    # Verify adaptation on drift
    classifier.adapt_to_drift()
    assert len(classifier.recent_accuracy_window) == 0

def test_cicids2017_adapter_fallback():
    adapter = CICIDS2017Adapter()
    status = adapter.scan_dataset()
    assert "available" in status
    assert "message" in status

def test_qiskit_quantum_validator():
    validator = QiskitQuantumValidator()
    rng = np.random.RandomState(42)

    w_ref = rng.normal(0, 1, size=(50, 4))
    w_curr = rng.normal(1.0, 1.5, size=(50, 4))

    val_res = validator.validate_windows(w_ref, w_curr)
    assert val_res["is_validated"]
    assert val_res["fidelity_diff"] < 1e-3
    assert val_res["trace_distance_diff"] < 1e-3

def test_evaluator_ablation_study():
    evaluator = StreamExperimentEvaluator(threshold=0.35, stream_length=150)
    res = evaluator.run_ablation_study()

    assert "modes" in res
    assert "Classical Only" in res["modes"]
    assert "Quantum Only" in res["modes"]
    assert "Hybrid 50/50" in res["modes"]

    hybrid_res = res["modes"]["Hybrid 50/50"]
    assert hybrid_res["detection_rate"] >= 0.0
    assert hybrid_res["f1_score"] >= 0.0
    assert hybrid_res["avg_latency_ms"] >= 0.0
