"""
FastAPI Router for Hybrid Quantum-Classical Concept Drift Detection Endpoints.
Implements the Backend API Layer (Block 7) specified in the Design Framework:
- /api/telemetry (latest traffic stats & 16 features)
- /api/drift (current drift metrics: JSD, Wasserstein, Z-Score, Fidelity, Trace Distance, S_hybrid)
- /api/history (historical measurements)
- /api/events (security events & drift alerts)
- /api/baseline (baseline control & window sizing)
Plus simulation controls, ablation benchmarking, and Qiskit validation.
"""

import time
import numpy as np
from fastapi import APIRouter, HTTPException, Query
from backend.app.pipeline import pipeline_instance
from backend.app.api.models import (
    SimulationConfigRequest,
    ExperimentsRequest,
    QiskitValidationRequest,
    BaselineControlRequest,
    TrafficSimulateRequest
)
from backend.app.core.evaluator import StreamExperimentEvaluator
from backend.app.core.qiskit_validator import QiskitQuantumValidator
from backend.app.core.feature_extractor import FEATURE_NAMES
from backend.app.core.db import storage_instance
from backend.app.flask_app.app import trigger_traffic_simulation

router = APIRouter(prefix="/api")

# ---------------------------------------------------------------------------
# Block 7 Core API Endpoints (as defined in Slide 8)
# ---------------------------------------------------------------------------

@router.get("/telemetry")
def get_telemetry():
    """
    Returns latest traffic statistics and 16-feature vector from the sliding time window,
    along with recent requests from telemetry.db.
    """
    tw_info = pipeline_instance.time_window_mgr.update_feature_windows()
    raw_feats = tw_info["raw_features"]
    norm_feats = tw_info["norm_features"]

    features_dict = {name: round(float(val), 4) for name, val in zip(FEATURE_NAMES, raw_feats)}
    norm_dict = {name: round(float(val), 4) for name, val in zip(FEATURE_NAMES, norm_feats)}
    recent_requests = storage_instance.get_recent_telemetry(limit=25)

    return {
        "status": "active",
        "window_size_seconds": tw_info["window_size_s"],
        "requests_in_window": tw_info["request_count_in_window"],
        "total_requests_buffered": tw_info["total_buffer_count"],
        "features_16": features_dict,
        "features_16_normalized": norm_dict,
        "feature_names": FEATURE_NAMES,
        "recent_requests": recent_requests
    }

@router.get("/drift")
def get_current_drift():
    """
    Returns current real-time drift metrics:
    Classical (JSD, Wasserstein, Z-Score), Quantum (Fidelity, Trace Distance, Hermiticity), and Hybrid.
    """
    with pipeline_instance.lock:
        latest = pipeline_instance.metric_history[-1] if pipeline_instance.metric_history else None
        if not latest:
            # Execute one step to initialize
            latest = pipeline_instance.step_next()

        classical = latest.get("classical_details") or {}
        density_matrices = latest.get("density_matrices") or {}

        return {
            "step": latest.get("step", 0),
            "timestamp": latest.get("timestamp"),
            "dataset_mode": latest.get("dataset_mode_label"),
            "traffic_phase": latest.get("phase"),
            "hybrid_score": latest.get("hybrid_score", 0.0),
            "drift_threshold": latest.get("threshold", 0.35),
            "is_drift_detected": latest.get("is_drift", False),
            "alpha_classical_weight": pipeline_instance.alpha_weight,
            "beta_quantum_weight": pipeline_instance.beta_weight,
            "classical_module": {
                "classical_score": latest.get("classical_score", 0.0),
                "jensen_shannon_divergence": classical.get("jsd", 0.0),
                "wasserstein_distance": classical.get("wasserstein", 0.0),
                "z_score_max": classical.get("z_score_max", 0.0),
                "z_score_mean": classical.get("z_score_mean", 0.0),
                "kl_divergence": classical.get("kl_divergence", 0.0),
                "psi": classical.get("psi", 0.0)
            },
            "quantum_module": {
                "quantum_score": latest.get("quantum_score", 0.0),
                "quantum_state_fidelity": density_matrices.get("fidelity", 1.0),
                "trace_distance": density_matrices.get("trace_distance", 0.0),
                "rho_ref": density_matrices.get("rho_ref", [[0.5, 0.0], [0.0, 0.5]]),
                "rho_curr": density_matrices.get("rho_curr", [[0.5, 0.0], [0.0, 0.5]]),
                "hermiticity_validation": density_matrices.get("hermiticity_curr", {
                    "is_hermitian": True,
                    "is_unit_trace": True,
                    "trace": 1.0
                })
            },
            "online_ml": {
                "rolling_accuracy": latest.get("rolling_accuracy", 1.0),
                "cumulative_accuracy": latest.get("cumulative_accuracy", 1.0),
                "is_correct": latest.get("is_correct", True),
                "prediction": latest.get("prediction", 0)
            }
        }

@router.get("/history")
def get_history(limit: int = Query(100, ge=10, le=500)):
    """Returns historical drift measurements from drift.db and memory."""
    db_measurements = storage_instance.get_recent_drift(limit=limit)
    with pipeline_instance.lock:
        mem_history = list(pipeline_instance.metric_history)

    return {
        "count": len(db_measurements),
        "measurements": db_measurements if db_measurements else mem_history
    }

@router.get("/events")
def get_security_events(limit: int = Query(50, ge=1, le=100)):
    """Returns logged security events and drift alerts from events.db."""
    events = storage_instance.get_recent_events(limit=limit)
    with pipeline_instance.lock:
        mem_events = list(pipeline_instance.drift_event_log)

    return {
        "total_events": pipeline_instance.total_drift_events,
        "events": events if events else mem_events
    }

@router.get("/baseline")
def get_baseline_status():
    """Returns status of baseline learning window."""
    with pipeline_instance.lock:
        tw = pipeline_instance.time_window_mgr
        ref_matrix = tw.get_reference_matrix()
        return {
            "window_size_seconds": tw.window_size_s,
            "is_capturing": tw.is_capturing_baseline,
            "baseline_captured": tw.baseline_captured,
            "reference_sample_count": len(tw.ref_feature_history),
            "reference_mean": [round(float(v), 4) for v in np.mean(ref_matrix, axis=0)],
            "features_names": FEATURE_NAMES
        }

@router.post("/baseline/control")
def control_baseline(req: BaselineControlRequest):
    """Controls baseline learning: start_capture, stop_capture, reset, and set window size."""
    action = req.action.lower()
    tw = pipeline_instance.time_window_mgr

    if req.window_size_s:
        pipeline_instance.set_window_size(req.window_size_s)

    if action == "start_capture":
        tw.start_baseline_capture()
        msg = f"Started capturing baseline with {tw.window_size_s}s window."
    elif action == "stop_capture":
        tw.stop_baseline_capture()
        msg = "Baseline capture completed and active."
    elif action == "reset":
        tw.reset()
        pipeline_instance._seed_telemetry_if_needed()
        msg = "Baseline and telemetry buffers reset."
    else:
        raise HTTPException(status_code=400, detail="Action must be start_capture, stop_capture, or reset.")

    return {"status": "success", "message": msg, "baseline_status": get_baseline_status()}

# ---------------------------------------------------------------------------
# Traffic Generation & Attack Simulator Endpoint (Block 1 Normal / Abnormal)
# ---------------------------------------------------------------------------

@router.post("/traffic/simulate")
def simulate_traffic(req: TrafficSimulateRequest):
    """
    Triggers simulated traffic bursts to demonstrate concept drift:
    - normal: Standard browsing traffic (status 200, low latency)
    - bruteforce: Credential stuffing on /login (status 401s, high login endpoint ratio)
    - dos: High-rate volumetric request flood on /api/orders and /api/search
    - errors: Error storm with 404, 500, 502 status codes
    """
    valid_modes = ["normal", "bruteforce", "dos", "errors"]
    if req.mode not in valid_modes:
        raise HTTPException(status_code=400, detail=f"Mode must be one of {valid_modes}")

    count = min(150, max(10, req.count or 35))
    pipeline_instance.dataset_type = "flask_telemetry"
    trigger_traffic_simulation(mode=req.mode, count=count)

    # Immediately execute step so drift detection evaluates this traffic burst on the spot!
    step_res = pipeline_instance.step_next()

    return {
        "status": "success",
        "message": f"Injected {count} '{req.mode}' requests. S_hybrid: {step_res.get('hybrid_score')}, Drift: {step_res.get('is_drift')}",
        "mode": req.mode,
        "count": count,
        "step_result": step_res
    }

# ---------------------------------------------------------------------------
# Simulation Lifecycle Endpoints
# ---------------------------------------------------------------------------

@router.post("/simulation/start")
def start_simulation():
    pipeline_instance.start()
    return {"status": "success", "message": "Simulation started", "pipeline_status": pipeline_instance.get_status()}

@router.post("/simulation/stop")
def stop_simulation():
    pipeline_instance.stop()
    return {"status": "success", "message": "Simulation stopped", "pipeline_status": pipeline_instance.get_status()}

@router.post("/simulation/reset")
def reset_simulation():
    pipeline_instance.reset()
    return {"status": "success", "message": "Simulation reset", "pipeline_status": pipeline_instance.get_status()}

@router.post("/simulation/config")
def update_config(config: SimulationConfigRequest):
    if config.dataset_type or config.file_name:
        ds_type = config.dataset_type or pipeline_instance.dataset_type
        success = pipeline_instance.set_dataset(ds_type, file_name=config.file_name)
        if not success and ds_type == "cicids2017":
            raise HTTPException(
                status_code=404,
                detail="CICIDS2017 dataset file missing or unreadable in data/cicids2017/."
            )
    if config.speed_ms is not None:
        pipeline_instance.set_speed(config.speed_ms)
    if config.drift_threshold is not None:
        pipeline_instance.set_threshold(config.drift_threshold)
    if config.alpha_weight is not None and config.beta_weight is not None:
        pipeline_instance.set_weights(config.alpha_weight, config.beta_weight)
    if config.window_size_s is not None:
        pipeline_instance.set_window_size(config.window_size_s)

    return {"status": "success", "message": "Configuration updated", "pipeline_status": pipeline_instance.get_status()}

@router.get("/stream/next")
def get_next_stream_step():
    step_data = pipeline_instance.step_next()
    return step_data

@router.get("/status")
def get_status():
    return pipeline_instance.get_status()

@router.get("/metrics")
def get_metrics():
    with pipeline_instance.lock:
        if pipeline_instance.dataset_type == "flask_telemetry":
            dataset_mode_label = "Local Web App Telemetry (localhost:8001)"
        elif pipeline_instance.dataset_type == "cicids2017":
            dataset_mode_label = "Real-Time Dataset Replay (CICIDS2017)"
        else:
            dataset_mode_label = "5-Phase Synthetic Stream"

        return {
            "current_step": pipeline_instance.current_step,
            "total_drift_events": pipeline_instance.total_drift_events,
            "status": pipeline_instance.status,
            "dataset_type": pipeline_instance.dataset_type,
            "dataset_mode_label": dataset_mode_label,
            "active_file": pipeline_instance.active_file,
            "drift_threshold": pipeline_instance.drift_threshold,
            "alpha_weight": pipeline_instance.alpha_weight,
            "beta_weight": pipeline_instance.beta_weight,
            "window_size_s": pipeline_instance.time_window_mgr.window_size_s,
            "metric_history": pipeline_instance.metric_history
        }

@router.get("/drift-events")
def get_drift_events():
    with pipeline_instance.lock:
        return {
            "total_events": pipeline_instance.total_drift_events,
            "drift_events": pipeline_instance.drift_event_log
        }

@router.get("/dataset/status")
def get_dataset_status():
    scan_res = pipeline_instance.cicids_adapter.scan_dataset()
    if pipeline_instance.dataset_type == "flask_telemetry":
        dataset_mode_label = "Local Web App Telemetry (localhost:8001)"
    elif pipeline_instance.dataset_type == "cicids2017":
        dataset_mode_label = "Real-Time Dataset Replay (CICIDS2017)"
    else:
        dataset_mode_label = "5-Phase Synthetic Stream"

    return {
        "active_dataset": pipeline_instance.dataset_type,
        "dataset_mode_label": dataset_mode_label,
        "active_file": pipeline_instance.active_file or "Flask Web App (localhost:8001)",
        "web_telemetry_info": {
            "port": 8001,
            "features_extracted": 16,
            "window_options_seconds": [5, 10, 30, 60],
            "database_storage": ["telemetry.db", "baseline.db", "drift.db", "events.db", "results.db"]
        },
        "synthetic_info": {
            "phases": [
                "1. Stable Baseline",
                "2. Gradual Drift",
                "3. Sudden Drift",
                "4. Recovery",
                "5. Stable New Distribution"
            ],
            "feature_dim": 4,
            "phase_length": 100
        },
        "cicids2017_status": scan_res
    }

@router.post("/experiments/run")
def run_experiments(req: ExperimentsRequest):
    threshold = req.threshold if req.threshold is not None else pipeline_instance.drift_threshold
    stream_length = req.stream_length if req.stream_length else 500
    dataset_type = req.dataset_type or "synthetic"
    file_name = req.file_name

    evaluator = StreamExperimentEvaluator(
        threshold=threshold,
        stream_length=stream_length,
        dataset_type=dataset_type,
        file_name=file_name
    )
    ablation_res = evaluator.run_ablation_study()
    return ablation_res

@router.post("/quantum/validate")
def validate_quantum(req: QiskitValidationRequest):
    validator = QiskitQuantumValidator()
    rng = np.random.RandomState(42)

    shift = req.sample_shift if req.sample_shift is not None else 2.0
    w_ref = rng.normal(0, 1, size=(50, 4))
    w_curr = rng.normal(shift, 1.5, size=(50, 4))

    val_res = validator.validate_windows(w_ref, w_curr)
    return val_res
