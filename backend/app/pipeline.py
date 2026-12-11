"""
Real-Time Streaming Pipeline Controller for Hybrid Quantum-Classical Concept Drift Framework.
Integrates:
1. Local Web Application Telemetry (localhost:8001) with 16 Traffic Features & Time Windows (5s, 10s, 30s, 60s)
2. CICIDS2017 Network Replay & 5-Phase Synthetic Streams
3. Classical Module (JSD, Wasserstein, Z-Scores, KL, PSI)
4. Quantum Module (Statevector, Density Matrices, Fidelity, Trace Distance, Hermiticity)
5. Configurable Hybrid Fusion S_hybrid = alpha * S_classical + beta * S_quantum
6. Online River Hoeffding Tree ML Adaptation
7. SQLite Storage Layer (telemetry.db, baseline.db, drift.db, events.db, results.db)
"""

import time
import os
import threading
import random
import numpy as np
from typing import Dict, Any, List, Optional

from backend.app.config import DEFAULT_DRIFT_THRESHOLD, DEFAULT_REFERENCE_WINDOW_SIZE, DEFAULT_CURRENT_WINDOW_SIZE
from backend.app.core.synthetic_stream import SyntheticStreamGenerator
from backend.app.core.dataset_adapter import CICIDS2017Adapter
from backend.app.core.window_manager import SlidingWindowManager
from backend.app.core.time_window_manager import TimeWindowManager
from backend.app.core.feature_extractor import FeatureExtractor
from backend.app.core.hybrid_drift import HybridDriftDetector
from backend.app.core.streaming_ml import OnlineStreamingClassifier
from backend.app.core.qiskit_validator import QiskitQuantumValidator
from backend.app.core.db import storage_instance
from backend.app.flask_app.app import register_telemetry_listener, trigger_traffic_simulation


class StreamPipelineController:
    def __init__(self):
        self.lock = threading.RLock()  # Re-entrant lock prevents self-deadlock on reset/step

        self.status = "STOPPED"  # Initial state is STOPPED until user clicks Start
        # Supported sources: 'flask_telemetry' (Local Web App localhost:8001), 'cicids2017', 'synthetic'
        self.dataset_type = "flask_telemetry"
        self.active_file: Optional[str] = None
        self.speed_ms = 250
        self.drift_threshold = DEFAULT_DRIFT_THRESHOLD
        self.alpha_weight = 0.5  # Classical weight
        self.beta_weight = 0.5   # Quantum weight

        self.current_step = 0
        self.total_drift_events = 0
        self.drift_event_log = []
        self.metric_history = []
        self.max_history_len = 200

        # Data stream components
        self.synthetic_gen = SyntheticStreamGenerator()
        self.cicids_adapter = CICIDS2017Adapter()
        self.sample_window_mgr = SlidingWindowManager(ref_size=DEFAULT_REFERENCE_WINDOW_SIZE, curr_size=DEFAULT_CURRENT_WINDOW_SIZE)
        self.time_window_mgr = TimeWindowManager(window_size_s=10)

        # Connect Flask request broadcast into time window manager
        register_telemetry_listener(self.time_window_mgr.add_request)

        # Drift & ML components
        self.hybrid_detector = HybridDriftDetector(
            threshold=self.drift_threshold,
            classical_weight=self.alpha_weight,
            quantum_weight=self.beta_weight
        )
        self.streaming_ml = OnlineStreamingClassifier()
        self.qiskit_validator = QiskitQuantumValidator()

        self._thread = None
        self._stop_event = threading.Event()
        self._seed_telemetry_if_needed()
        # Stream starts ONLY when user clicks 'Start Stream' (no autostart)

    def _seed_telemetry_if_needed(self):
        """Generates initial baseline telemetry records so time windows have immediate data."""
        now = time.time()
        for i in range(25):
            rec = {
                "timestamp": now - (25 - i) * 0.1,
                "client_ip": f"192.168.1.{random.randint(10, 30)}",
                "method": "GET",
                "path": random.choice(["/", "/dashboard", "/api/items", "/profile"]),
                "status_code": 200,
                "response_time_ms": round(random.uniform(15.0, 35.0), 2),
                "payload_size": random.randint(120, 400),
                "user_id": f"user_{random.randint(1, 5)}",
                "is_login_fail": False,
                "is_error": False,
                "traffic_type": "normal"
            }
            self.time_window_mgr.add_request(rec)
        self.time_window_mgr.update_feature_windows()
        # Seed an initial step so metrics & graph are never blank
        if not self.metric_history:
            self.step_next()

    def set_dataset(self, dataset_type: str, file_name: Optional[str] = None) -> bool:
        with self.lock:
            if dataset_type == "cicids2017":
                success = self.cicids_adapter.load_dataset(file_path=file_name)
                if not success:
                    return False
                self.active_file = (
                    os.path.basename(self.cicids_adapter.current_file)
                    if self.cicids_adapter.current_file
                    else None
                )
            elif dataset_type == "flask_telemetry":
                self.active_file = "Flask Web App (localhost:8001)"
            else:
                self.active_file = None

            self.dataset_type = dataset_type
            self.reset_pipeline_state()
            return True

    def set_threshold(self, threshold: float):
        with self.lock:
            self.drift_threshold = float(threshold)
            self.hybrid_detector.set_threshold(self.drift_threshold)

    def set_weights(self, alpha: float, beta: float):
        with self.lock:
            self.alpha_weight = float(alpha)
            self.beta_weight = float(beta)
            self.hybrid_detector.set_weights(alpha, beta)

    def set_window_size(self, seconds: int):
        with self.lock:
            self.time_window_mgr.set_window_size(seconds)

    def set_speed(self, speed_ms: int):
        with self.lock:
            self.speed_ms = max(50, int(speed_ms))

    def reset_pipeline_state(self):
        """Resets stream step, window buffers, and streaming ML model."""
        self.current_step = 0
        self.total_drift_events = 0
        self.drift_event_log.clear()
        self.metric_history.clear()
        self.sample_window_mgr.reset()
        self.time_window_mgr.reset()
        self.synthetic_gen.reset()
        self.cicids_adapter.reset()
        self.streaming_ml.reset_model()
        self._seed_telemetry_if_needed()

    def start(self):
        with self.lock:
            if self.status == "RUNNING" and self._thread is not None and self._thread.is_alive():
                return
            if self._thread is not None and self._thread.is_alive():
                self._stop_event.set()

        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=0.6)

        with self.lock:
            self._stop_event.clear()
            self.status = "RUNNING"
            self._thread = threading.Thread(target=self._run_loop, daemon=True, name="DriftStreamThread")
            self._thread.start()

    def stop(self):
        thread_to_join = None
        with self.lock:
            if self.status == "STOPPED":
                return
            self.status = "STOPPED"
            self._stop_event.set()
            thread_to_join = self._thread
            self._thread = None

        if thread_to_join is not None and thread_to_join.is_alive():
            thread_to_join.join(timeout=1.0)

    def reset(self):
        self.stop()
        with self.lock:
            self.reset_pipeline_state()

    def _run_loop(self):
        while not self._stop_event.is_set():
            with self.lock:
                if self.status != "RUNNING":
                    break
                ds_type = self.dataset_type
                speed = self.speed_ms

            # If in Web App Telemetry mode, add slight background browsing activity
            if ds_type == "flask_telemetry" and random.random() > 0.4:
                rec = {
                    "timestamp": time.time(),
                    "client_ip": f"192.168.1.{random.randint(10, 40)}",
                    "method": "GET",
                    "path": random.choice(["/", "/dashboard", "/api/items", "/api/search"]),
                    "status_code": 200,
                    "response_time_ms": round(random.uniform(15.0, 45.0), 2),
                    "payload_size": random.randint(100, 450),
                    "user_id": f"user_{random.randint(1, 8)}",
                    "is_login_fail": False,
                    "is_error": False,
                    "traffic_type": "normal"
                }
                self.time_window_mgr.add_request(rec)

            self.step_next()

            # Sleep via wait on _stop_event so that STOP wakes up INSTANTLY
            sleep_sec = max(0.05, speed / 1000.0)
            if self._stop_event.wait(timeout=sleep_sec):
                break

    def step_next(self) -> Dict[str, Any]:
        """Executes a single streaming step across the full pipeline."""
        with self.lock:
            step_idx = self.current_step
            self.current_step += 1
            ds_type = self.dataset_type
            act_file = self.active_file
            threshold = self.drift_threshold
            alpha_w = self.alpha_weight
            beta_w = self.beta_weight

        # 1. Fetch sample / feature vector from selected data source
        if ds_type == "flask_telemetry":
            tw_info = self.time_window_mgr.update_feature_windows()
            features = tw_info["norm_features"].tolist()
            label = 0 if tw_info["raw_features"][9] < 0.2 else 1  # 1 if error/attack rate high
            attack_name = "Live Normal Traffic" if label == 0 else "Abnormal Traffic / Attack"
            file_name = "Flask Web App (localhost:8001)"
            phase_name = f"Web Telemetry ({tw_info['window_size_s']}s Window)"
            global_row = step_idx
            w_ref = self.time_window_mgr.get_reference_matrix()
            w_curr = self.time_window_mgr.get_current_matrix()
            is_ready = self.time_window_mgr.is_ready()

        elif ds_type == "cicids2017":
            if not self.cicids_adapter.is_loaded:
                self.cicids_adapter.load_dataset(act_file)
            sample = self.cicids_adapter.generate_sample(step_idx)
            attack_name = sample.get("attack_name", "Benign")
            file_name = sample.get("file_name", act_file or "CICIDS2017")
            global_row = sample.get("global_row", step_idx)
            features = sample["features"]
            label = sample["label"]
            phase_name = sample["phase"]
            self.sample_window_mgr.add_sample(features)
            is_ready = self.sample_window_mgr.is_ready()
            w_ref = self.sample_window_mgr.get_reference_window() if is_ready else None
            w_curr = self.sample_window_mgr.get_current_window() if is_ready else None

        else:  # synthetic
            sample = self.synthetic_gen.generate_sample(step_idx)
            attack_name = "Synthetic Normal" if sample["label"] == 0 else "Synthetic Drift"
            file_name = "5-Phase Synthetic Stream"
            global_row = step_idx
            features = sample["features"]
            label = sample["label"]
            phase_name = sample["phase"]
            self.sample_window_mgr.add_sample(features)
            is_ready = self.sample_window_mgr.is_ready()
            w_ref = self.sample_window_mgr.get_reference_window() if is_ready else None
            w_curr = self.sample_window_mgr.get_current_window() if is_ready else None

        # 2. Online ML Prediction & Incremental Learning
        ml_res = self.streaming_ml.predict_and_learn(features, label)

        classical_score = 0.0
        quantum_score = 0.0
        hybrid_score = 0.0
        is_drift = False
        latency_ms = 0.0
        density_matrices = None
        classical_details = None
        quantum_details = None

        # 3. Hybrid Concept Drift Detection
        if is_ready and w_ref is not None and w_curr is not None:
            t0 = time.perf_counter()
            drift_res = self.hybrid_detector.analyze(w_ref, w_curr)
            t1 = time.perf_counter()
            latency_ms = (t1 - t0) * 1000.0

            classical_score = drift_res["classical_score"]
            quantum_score = drift_res["quantum_score"]
            hybrid_score = drift_res["hybrid_score"]
            is_drift = drift_res["is_drift"]
            classical_details = drift_res["classical_details"]
            quantum_details = drift_res["quantum_details"]

            density_matrices = {
                "fidelity": quantum_details["fidelity"],
                "trace_distance": quantum_details["trace_distance"],
                "rho_ref": quantum_details["rho_ref"],
                "rho_curr": quantum_details["rho_curr"],
                "hermiticity_ref": quantum_details.get("hermiticity_ref", {}),
                "hermiticity_curr": quantum_details.get("hermiticity_curr", {})
            }

            # 4. Log to SQLite drift.db
            storage_instance.log_drift_measurement({
                "timestamp": time.time(),
                "step": step_idx,
                "classical_score": round(classical_score, 4),
                "quantum_score": round(quantum_score, 4),
                "hybrid_score": round(hybrid_score, 4),
                "threshold": threshold,
                "is_drift": is_drift,
                "jsd": round(classical_details.get("jsd", 0.0), 4),
                "wasserstein": round(classical_details.get("wasserstein", 0.0), 4),
                "z_score_max": round(classical_details.get("z_score_max", 0.0), 4),
                "quantum_fidelity": round(quantum_details["fidelity"], 4),
                "trace_distance": round(quantum_details["trace_distance"], 4),
                "model_accuracy": round(ml_res["rolling_accuracy"], 4),
                "traffic_label": attack_name
            })

            # 5. On confirmed Concept Drift detection
            if is_drift:
                severity = "CRITICAL" if hybrid_score > 0.6 else ("HIGH" if hybrid_score > 0.45 else "MEDIUM")
                event_info = {
                    "id": step_idx,
                    "step": step_idx,
                    "global_row": global_row,
                    "timestamp": time.strftime("%H:%M:%S"),
                    "phase": phase_name,
                    "attack_name": attack_name,
                    "file_name": file_name,
                    "hybrid_score": round(hybrid_score, 4),
                    "classical_score": round(classical_score, 4),
                    "quantum_score": round(quantum_score, 4),
                    "threshold": threshold,
                    "severity": severity,
                    "action": "Model Adaptation & Reference Window Reset"
                }

                # Log to SQLite events.db
                storage_instance.log_security_event({
                    "timestamp": time.time(),
                    "severity": severity,
                    "event_type": "CONCEPT_DRIFT_ALERT",
                    "hybrid_score": round(hybrid_score, 4),
                    "threshold": threshold,
                    "traffic_signature": f"{attack_name} ({phase_name})",
                    "action_taken": "River Hoeffding Tree Retrained & Reference Window Updated",
                    "details": event_info
                })

                # Trigger online River ML model adaptation and reset reference window
                self.streaming_ml.adapt_to_drift()
                if ds_type == "flask_telemetry":
                    self.time_window_mgr.update_reference_from_current()
                else:
                    self.sample_window_mgr.update_reference_from_current()

        if ds_type == "flask_telemetry":
            dataset_mode_label = "Local Web App Telemetry (localhost:8001)"
        elif ds_type == "cicids2017":
            dataset_mode_label = "Real-Time Dataset Replay (CICIDS2017)"
        else:
            dataset_mode_label = "5-Phase Synthetic Stream"

        step_data = {
            "step": step_idx,
            "global_row": global_row,
            "timestamp": time.strftime("%H:%M:%S"),
            "features": [round(f, 4) for f in features],
            "label": label,
            "attack_name": attack_name,
            "file_name": file_name,
            "dataset_mode_label": dataset_mode_label,
            "prediction": ml_res["prediction"],
            "is_correct": ml_res["is_correct"],
            "phase": phase_name,
            "classical_score": round(classical_score, 4),
            "quantum_score": round(quantum_score, 4),
            "hybrid_score": round(hybrid_score, 4),
            "threshold": threshold,
            "alpha_weight": alpha_w,
            "beta_weight": beta_w,
            "is_drift": is_drift,
            "rolling_accuracy": round(ml_res["rolling_accuracy"], 4),
            "cumulative_accuracy": round(ml_res["cumulative_accuracy"], 4),
            "latency_ms": round(latency_ms, 3),
            "density_matrices": density_matrices,
            "classical_details": classical_details
        }

        # 6. Update shared history under short lock
        with self.lock:
            if is_drift:
                self.total_drift_events += 1
                self.drift_event_log.insert(0, event_info)
                if len(self.drift_event_log) > 50:
                    self.drift_event_log.pop()

            self.metric_history.append(step_data)
            if len(self.metric_history) > self.max_history_len:
                self.metric_history.pop(0)

        return step_data

    def get_status(self) -> Dict[str, Any]:
        with self.lock:
            latest_step = self.metric_history[-1] if self.metric_history else None
            if self.dataset_type == "flask_telemetry":
                dataset_mode_label = "Local Web App Telemetry (localhost:8001)"
            elif self.dataset_type == "cicids2017":
                dataset_mode_label = "Real-Time Dataset Replay (CICIDS2017)"
            else:
                dataset_mode_label = "5-Phase Synthetic Stream"

            available_files = [f["file_name"] for f in self.cicids_adapter.available_files]
            db_status = storage_instance.get_database_status()

            return {
                "status": self.status,
                "dataset_type": self.dataset_type,
                "dataset_mode_label": dataset_mode_label,
                "active_file": self.active_file,
                "available_files": available_files,
                "speed_ms": self.speed_ms,
                "drift_threshold": self.drift_threshold,
                "alpha_weight": self.alpha_weight,
                "beta_weight": self.beta_weight,
                "window_size_s": self.time_window_mgr.window_size_s,
                "current_step": self.current_step,
                "total_drift_events": self.total_drift_events,
                "current_phase": latest_step["phase"] if latest_step else "Initializing",
                "database_status": db_status,
                "latest_step": latest_step
            }


# Global pipeline instance
pipeline_instance = StreamPipelineController()
