"""
Hybrid Quantum-Classical Concept/Distribution Drift Detector.

Combines Classical statistical score and Quantum-information score into S_hybrid:
S_hybrid = 0.5 * S_classical + 0.5 * D_quantum
"""

import numpy as np
from typing import Dict, Any
from backend.app.core.classical_drift import ClassicalDriftDetector
from backend.app.core.quantum_drift import QuantumDriftDetector

class HybridDriftDetector:
    def __init__(
        self,
        threshold: float = 0.35,
        classical_weight: float = 0.5,
        quantum_weight: float = 0.5
    ):
        self.threshold = threshold
        self.classical_weight = classical_weight
        self.quantum_weight = quantum_weight
        self.classical_detector = ClassicalDriftDetector()
        self.quantum_detector = QuantumDriftDetector()

    def set_threshold(self, threshold: float):
        self.threshold = float(threshold)

    def set_weights(self, alpha: float, beta: float):
        """Sets configurable weights alpha (classical) and beta (quantum)."""
        total = float(alpha + beta)
        if total > 0:
            self.classical_weight = float(alpha / total)
            self.quantum_weight = float(beta / total)
        else:
            self.classical_weight = 0.5
            self.quantum_weight = 0.5

    def analyze(self, w_ref: np.ndarray, w_curr: np.ndarray) -> Dict[str, Any]:
        """
        Executes both Classical and Quantum drift detection modules and computes S_hybrid.
        """
        classical_res = self.classical_detector.analyze(w_ref, w_curr)
        quantum_res = self.quantum_detector.analyze(w_ref, w_curr)

        s_classical = classical_res["classical_score"]
        d_quantum = quantum_res["quantum_score"]

        # S_hybrid = 0.5 * S_classical + 0.5 * D_quantum
        s_hybrid = float(np.clip(
            self.classical_weight * s_classical + self.quantum_weight * d_quantum,
            0.0, 1.0
        ))

        is_drift_detected = bool(s_hybrid > self.threshold)

        return {
            "classical_score": s_classical,
            "quantum_score": d_quantum,
            "hybrid_score": s_hybrid,
            "is_drift": is_drift_detected,
            "threshold": self.threshold,
            "classical_details": classical_res,
            "quantum_details": quantum_res
        }
