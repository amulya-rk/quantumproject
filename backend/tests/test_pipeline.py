"""
Unit tests for Synthetic Stream Generator and Sliding Window Manager.
"""

import pytest
from backend.app.core.synthetic_stream import SyntheticStreamGenerator
from backend.app.core.window_manager import SlidingWindowManager
from backend.app.core.hybrid_drift import HybridDriftDetector

def test_synthetic_stream_phases():
    gen = SyntheticStreamGenerator(phase_length=100)
    samples = [gen.generate_sample(i) for i in range(500)]

    assert len(samples) == 500
    assert samples[0]["phase"] == "1. Stable Baseline"
    assert samples[150]["phase"] == "2. Gradual Drift"
    assert samples[250]["phase"] == "3. Sudden Drift"
    assert samples[350]["phase"] == "4. Recovery"
    assert samples[450]["phase"] == "5. Stable New Distribution"

def test_window_pipeline_integration():
    gen = SyntheticStreamGenerator(phase_length=100)
    wm = SlidingWindowManager(ref_size=50, curr_size=50)
    detector = HybridDriftDetector(threshold=0.35)

    drift_events = []

    for step in range(300):
        sample = gen.generate_sample(step)
        wm.add_sample(sample["features"])

        if wm.is_ready():
            w_ref = wm.get_reference_window()
            w_curr = wm.get_current_window()
            res = detector.analyze(w_ref, w_curr)

            if res["is_drift"]:
                drift_events.append((step, sample["phase"], res["hybrid_score"]))

    # Verify that drift events are correctly detected in Phase 2/3 (drift phases)
    assert len(drift_events) > 0
    # First drift should happen after step 100 when distribution shifts
    first_drift_step = drift_events[0][0]
    assert first_drift_step >= 100
