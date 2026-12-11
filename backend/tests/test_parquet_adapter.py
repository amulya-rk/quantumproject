"""
Unit tests for CICIDS2017 Parquet Adapter and Real-Time Dataset Replay Integration.
"""

import pytest
import numpy as np
from backend.app.core.dataset_adapter import CICIDS2017Adapter
from backend.app.core.window_manager import SlidingWindowManager
from backend.app.core.hybrid_drift import HybridDriftDetector
from backend.app.core.evaluator import StreamExperimentEvaluator
from backend.app.pipeline import StreamPipelineController

def test_parquet_file_discovery():
    adapter = CICIDS2017Adapter()
    scan = adapter.scan_dataset()
    assert scan["available"] is True
    assert scan["file_count"] >= 8
    # Ensure all files have metadata loaded without crashing
    for f in scan["files"]:
        assert f["format"] == "parquet"
        assert f["num_rows"] > 0
        assert f["size_mb"] > 0

def test_parquet_feature_isolation_and_normalization():
    adapter = CICIDS2017Adapter()
    loaded = adapter.load_dataset("DDoS-Friday-no-metadata.parquet")
    assert loaded is True

    # Generate 20 samples and verify schema & values
    for i in range(20):
        s = adapter.generate_sample(i)
        assert "features" in s
        assert "label" in s
        assert "attack_name" in s
        assert "phase" in s

        feats = s["features"]
        assert len(feats) == 4
        # Verify no NaN or Inf
        for val in feats:
            assert isinstance(val, (int, float))
            assert not np.isnan(val)
            assert not np.isinf(val)
            assert 0.0 <= val <= 1.0

        # Verify ground truth label is separated and not in features
        assert s["label"] in [0, 1]
        assert s["attack_name"] in ["Benign", "DDoS"]

def test_attack_transition_offset_detection():
    adapter = CICIDS2017Adapter()
    target = adapter._resolve_target_file("DDoS-Friday-no-metadata.parquet")
    offset = adapter.find_attack_transition_offset(target)
    # In DDoS-Friday-no-metadata.parquet, the DDoS attack starts at row 18244
    assert offset == 18244

def test_pipeline_controller_cicids2017_replay():
    pipeline = StreamPipelineController()
    success = pipeline.set_dataset("cicids2017", "DDoS-Friday-no-metadata.parquet")
    assert success is True
    assert pipeline.dataset_type == "cicids2017"

    # Step through 60 samples
    last_step = None
    for _ in range(60):
        last_step = pipeline.step_next()

    assert last_step is not None
    assert last_step["dataset_mode_label"] == "Real-Time Dataset Replay"
    assert len(last_step["features"]) == 4
    assert last_step["step"] == 59
    assert last_step["density_matrices"] is not None
    assert "fidelity" in last_step["density_matrices"]
    assert "trace_distance" in last_step["density_matrices"]

def test_real_data_ablation_evaluator():
    evaluator = StreamExperimentEvaluator(
        threshold=0.35,
        stream_length=60,
        dataset_type="cicids2017",
        file_name="DDoS-Friday-no-metadata.parquet"
    )
    res = evaluator.run_ablation_study()
    assert res["dataset_type"] == "cicids2017"
    assert res["dataset_label"] == "CICIDS2017 Real-Time Dataset Replay"
    assert "Classical Only" in res["modes"]
    assert "Quantum Only" in res["modes"]
    assert "Hybrid 50/50" in res["modes"]

    hybrid_m = res["modes"]["Hybrid 50/50"]
    assert 0.0 <= hybrid_m["model_accuracy"] <= 1.0
    assert hybrid_m["avg_latency_ms"] >= 0.0
