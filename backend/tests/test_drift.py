"""
Unit tests for Classical, Quantum, and Hybrid Concept/Distribution Drift Detection modules.
"""

import pytest
import numpy as np
from backend.app.core.classical_drift import ClassicalDriftDetector
from backend.app.core.quantum_drift import QuantumDriftDetector
from backend.app.core.hybrid_drift import HybridDriftDetector

def test_classical_drift_identical_windows():
    detector = ClassicalDriftDetector()
    rng = np.random.RandomState(42)
    w_ref = rng.normal(0, 1, size=(50, 4))
    w_curr = w_ref.copy()

    res = detector.analyze(w_ref, w_curr)
    # Identical distributions should yield low drift scores near 0
    assert res["classical_score"] < 0.15
    assert res["kl_divergence"] < 0.15
    assert res["mean_shift"] < 0.10

def test_classical_drift_shifted_windows():
    detector = ClassicalDriftDetector()
    rng = np.random.RandomState(42)
    w_ref = rng.normal(0, 1, size=(50, 4))
    w_curr = rng.normal(3.0, 2.0, size=(50, 4))

    res = detector.analyze(w_ref, w_curr)
    # Shifted distributions should yield high drift scores
    assert res["classical_score"] > 0.45
    assert res["mean_shift"] > 0.50

def test_quantum_drift_properties():
    detector = QuantumDriftDetector()
    rng = np.random.RandomState(42)
    w_ref = rng.normal(0, 1, size=(50, 4))
    w_curr = w_ref.copy()

    res_same = detector.analyze(w_ref, w_curr)
    # Identical windows should yield Fidelity near 1.0, Trace Distance near 0.0, Quantum Score near 0.0
    assert res_same["fidelity"] > 0.95
    assert res_same["trace_distance"] < 0.05
    assert res_same["quantum_score"] < 0.10

    w_shifted = rng.normal(4.0, 1.0, size=(50, 4))
    res_shift = detector.analyze(w_ref, w_shifted)
    # Shifted windows should have lower fidelity, higher trace distance, higher quantum score
    assert res_shift["fidelity"] < res_same["fidelity"]
    assert res_shift["trace_distance"] > res_same["trace_distance"]
    assert res_shift["quantum_score"] > 0.30

def test_hybrid_drift_detection():
    detector = HybridDriftDetector(threshold=0.35)
    rng = np.random.RandomState(42)

    w_ref = rng.normal(0, 1, size=(50, 4))
    w_stable = rng.normal(0.05, 0.95, size=(50, 4))
    w_drift = rng.normal(3.0, 2.0, size=(50, 4))

    res_stable = detector.analyze(w_ref, w_stable)
    assert not res_stable["is_drift"]

    res_drift = detector.analyze(w_ref, w_drift)
    assert res_drift["is_drift"]
    assert res_drift["hybrid_score"] > 0.35
