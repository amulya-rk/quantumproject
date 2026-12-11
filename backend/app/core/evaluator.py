"""
Experimental Evaluator & Ablation Study Engine for Concept/Distribution Drift Detection.

Executes actual stream benchmark runs to calculate real metrics:
- Detection Rate (Recall)
- False Alarm Rate (FAR)
- Precision
- F1 Score
- Detection Delay (samples)
- Model Accuracy
- Processing Latency (ms)

Supports evaluation across:
1. 5-Phase Synthetic Stream (controlled benchmark)
2. CICIDS2017 Real-Time Dataset Replay (real network traffic benchmark)

Compares:
1. Classical Only (S_classical > threshold)
2. Quantum Only (D_quantum > threshold)
3. Hybrid 50/50 (S_hybrid > threshold)
"""

import time
import os
import numpy as np
from typing import Dict, Any, List, Optional
from backend.app.core.synthetic_stream import SyntheticStreamGenerator
from backend.app.core.dataset_adapter import CICIDS2017Adapter
from backend.app.core.window_manager import SlidingWindowManager
from backend.app.core.hybrid_drift import HybridDriftDetector
from backend.app.core.streaming_ml import OnlineStreamingClassifier


class StreamExperimentEvaluator:
    def __init__(
        self,
        threshold: float = 0.35,
        stream_length: int = 500,
        dataset_type: str = "synthetic",
        file_name: Optional[str] = None
    ):
        self.threshold = threshold
        self.stream_length = stream_length
        self.dataset_type = dataset_type
        self.file_name = file_name

    def evaluate_mode(self, mode: str, seed: int = 42) -> Dict[str, Any]:
        """
        Runs an actual experiment stream evaluation for a specific drift detection mode.
        mode in ["classical_only", "quantum_only", "hybrid_50_50"]
        """
        wm = SlidingWindowManager(ref_size=50, curr_size=50)
        hybrid_detector = HybridDriftDetector(threshold=self.threshold)
        classifier = OnlineStreamingClassifier()

        tp, fp, tn, fn = 0, 0, 0, 0
        latencies = []
        drift_detected_steps = []
        model_correct_history = []

        if self.dataset_type == "cicids2017":
            adapter = CICIDS2017Adapter()
            target = adapter._resolve_target_file(self.file_name)
            if not target:
                raise RuntimeError("No CICIDS2017 dataset file available for evaluation.")

            attack_offset = adapter.find_attack_transition_offset(target)
            # Begin 100 rows before the attack to establish a stable reference window
            start_offset = max(0, attack_offset - 100) if attack_offset > 0 else 0
            adapter.load_dataset(target, start_offset=start_offset)
            attack_relative_step = max(0, attack_offset - start_offset) if attack_offset > 0 else 50
            first_detected_step = None
        else:
            generator = SyntheticStreamGenerator(phase_length=100, seed=seed)
            phase2_start, phase2_detected = 100, None
            phase3_start, phase3_detected = 200, None

        for step in range(self.stream_length):
            if self.dataset_type == "cicids2017":
                sample = adapter.generate_sample()
            else:
                sample = generator.generate_sample(step)

            features = sample["features"]
            label = sample["label"]
            ground_truth_drift = sample["is_ground_truth_drift"]

            # Online ML Prediction & Learning
            ml_res = classifier.predict_and_learn(features, label)
            model_correct_history.append(1.0 if ml_res["is_correct"] else 0.0)

            wm.add_sample(features)

            if wm.is_ready():
                t0 = time.perf_counter()
                w_ref = wm.get_reference_window()
                w_curr = wm.get_current_window()

                drift_res = hybrid_detector.analyze(w_ref, w_curr)
                t1 = time.perf_counter()
                latencies.append((t1 - t0) * 1000.0)  # ms

                # Determine drift flag based on evaluation mode
                if mode == "classical_only":
                    is_detected = bool(drift_res["classical_score"] > self.threshold)
                elif mode == "quantum_only":
                    is_detected = bool(drift_res["quantum_score"] > self.threshold)
                else:  # hybrid_50_50
                    is_detected = bool(drift_res["hybrid_score"] > self.threshold)

                # Update online classifier adaptation on confirmed drift
                if is_detected:
                    classifier.adapt_to_drift()
                    wm.update_reference_from_current()
                    drift_detected_steps.append(step)

                    if self.dataset_type == "cicids2017":
                        if step >= attack_relative_step and first_detected_step is None:
                            first_detected_step = step
                    else:
                        if step >= phase2_start and phase2_detected is None and step < 200:
                            phase2_detected = step
                        if step >= phase3_start and phase3_detected is None and step < 300:
                            phase3_detected = step

                # Confusion Matrix metrics
                if ground_truth_drift and is_detected:
                    tp += 1
                elif not ground_truth_drift and is_detected:
                    fp += 1
                elif not ground_truth_drift and not is_detected:
                    tn += 1
                else:  # ground_truth_drift and not is_detected
                    fn += 1

        # Calculate actual metrics
        precision = float(tp / max(1, tp + fp))
        recall = float(tp / max(1, tp + fn))
        detection_rate = recall
        far = float(fp / max(1, fp + tn))
        f1_score = float(2.0 * precision * recall / max(1e-6, precision + recall))

        # Detection Delay calculation (steps)
        if self.dataset_type == "cicids2017":
            avg_detection_delay = (
                float(first_detected_step - attack_relative_step)
                if first_detected_step is not None
                else 50.0
            )
        else:
            delay_p2 = (phase2_detected - phase2_start) if phase2_detected is not None else 50
            delay_p3 = (phase3_detected - phase3_start) if phase3_detected is not None else 50
            avg_detection_delay = float(np.mean([delay_p2, delay_p3]))

        avg_latency = float(np.mean(latencies)) if latencies else 0.0
        model_accuracy = float(np.mean(model_correct_history))

        return {
            "mode": mode,
            "detection_rate": round(detection_rate, 4),
            "false_alarm_rate": round(far, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1_score, 4),
            "detection_delay_samples": round(avg_detection_delay, 2),
            "model_accuracy": round(model_accuracy, 4),
            "avg_latency_ms": round(avg_latency, 3),
            "total_drifts_detected": len(drift_detected_steps),
            "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn}
        }

    def run_ablation_study(self, seed: int = 42) -> Dict[str, Any]:
        """Runs complete ablation study comparing Classical Only, Quantum Only, and Hybrid 50/50."""
        res_classical = self.evaluate_mode("classical_only", seed=seed)
        res_quantum = self.evaluate_mode("quantum_only", seed=seed)
        res_hybrid = self.evaluate_mode("hybrid_50_50", seed=seed)

        dataset_label = (
            "CICIDS2017 Real-Time Dataset Replay"
            if self.dataset_type == "cicids2017"
            else "5-Phase Synthetic Stream"
        )

        return {
            "threshold": self.threshold,
            "stream_length": self.stream_length,
            "dataset_type": self.dataset_type,
            "dataset_label": dataset_label,
            "file_name": os.path.basename(self.file_name) if self.file_name else None,
            "modes": {
                "Classical Only": res_classical,
                "Quantum Only": res_quantum,
                "Hybrid 50/50": res_hybrid
            }
        }
