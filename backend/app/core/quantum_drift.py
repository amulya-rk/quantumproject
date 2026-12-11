"""
Quantum-Information Distribution Drift Detection Module (NumPy Implementation).

Calculates:
1. Sigmoid/Arctan angle encoding
2. Single-qubit statevector and density matrix per sample
3. Window ensemble density matrices rho_ref and rho_curr
4. Quantum Fidelity F(rho_ref, rho_curr)
5. Trace Distance D_trace(rho_ref, rho_curr)
6. Quantum Drift Score D_quantum = 0.6 * (1 - Fidelity) + 0.4 * Trace_Distance
"""

import numpy as np
from typing import Dict, Any, Tuple

class QuantumDriftDetector:
    def __init__(self, fidelity_weight: float = 0.6, trace_distance_weight: float = 0.4):
        self.fidelity_weight = fidelity_weight
        self.trace_distance_weight = trace_distance_weight

    @staticmethod
    def encode_sample_to_angle(sample: np.ndarray) -> float:
        """
        Encodes feature sample vector x into quantum rotation angle theta in [0, pi].
        Uses Sigmoid mapping on the mean feature value theta = pi / (1 + exp(-mean(x))).
        """
        sample = np.asarray(sample, dtype=np.float64)
        mean_val = float(np.mean(sample))
        # Sigmoid mapping to [0, pi]
        sigmoid_val = 1.0 / (1.0 + np.exp(-mean_val))
        theta = float(np.pi * sigmoid_val)
        return theta

    @staticmethod
    def statevector_from_angle(theta: float) -> np.ndarray:
        """Computes single-qubit pure state vector |psi(theta)> = cos(theta/2)|0> + sin(theta/2)|1>."""
        return np.array([np.cos(theta / 2.0), np.sin(theta / 2.0)], dtype=np.complex128)

    @classmethod
    def sample_density_matrix(cls, sample: np.ndarray) -> np.ndarray:
        """Computes 2x2 density matrix rho_k = |psi_k><psi_k| for a single sample."""
        theta = cls.encode_sample_to_angle(sample)
        psi = cls.statevector_from_angle(theta)
        rho = np.outer(psi, np.conj(psi))
        return rho

    @classmethod
    def window_density_matrix(cls, window: np.ndarray) -> np.ndarray:
        """
        Computes window ensemble density matrix rho = (1/N) * sum_k |psi_k><psi_k|.
        window shape: (N, D)
        """
        N = len(window)
        if N == 0:
            return np.eye(2, dtype=np.complex128) * 0.5

        rho_sum = np.zeros((2, 2), dtype=np.complex128)
        for i in range(N):
            rho_sum += cls.sample_density_matrix(window[i])

        rho_window = rho_sum / float(N)
        # Ensure unit trace and Hermiticity for numerical robustness
        rho_window = (rho_window + np.conj(rho_window.T)) / 2.0
        trace_val = np.trace(rho_window)
        if not np.isclose(trace_val, 0):
            rho_window = rho_window / trace_val

        return rho_window

    @staticmethod
    def compute_quantum_fidelity(rho1: np.ndarray, rho2: np.ndarray) -> float:
        """
        Computes Quantum Fidelity F(rho1, rho2).
        For 2x2 density matrices: F = Tr(rho1 * rho2) + 2 * sqrt(det(rho1) * det(rho2))
        """
        tr_prod = float(np.real(np.trace(np.dot(rho1, rho2))))
        det1 = float(np.real(np.linalg.det(rho1)))
        det2 = float(np.real(np.linalg.det(rho2)))

        det1_safe = max(0.0, det1)
        det2_safe = max(0.0, det2)

        fidelity = tr_prod + 2.0 * np.sqrt(det1_safe * det2_safe)
        # Clip fidelity to valid probability range [0.0, 1.0]
        return float(np.clip(fidelity, 0.0, 1.0))

    @staticmethod
    def compute_trace_distance(rho1: np.ndarray, rho2: np.ndarray) -> float:
        """
        Computes Trace Distance D_trace(rho1, rho2) = 0.5 * Tr|rho1 - rho2|.
        0.5 * sum(|lambda_i|) where lambda_i are eigenvalues of (rho1 - rho2).
        """
        diff = rho1 - rho2
        eigenvalues = np.linalg.eigvalsh(diff)
        trace_distance = 0.5 * np.sum(np.abs(eigenvalues))
        return float(np.clip(trace_distance, 0.0, 1.0))

    @staticmethod
    def validate_hermiticity(rho: np.ndarray) -> Dict[str, Any]:
        """
        Validates the mathematical properties of a density matrix:
        1. Hermiticity: rho == conjugate_transpose(rho)
        2. Unit Trace: Tr(rho) == 1.0
        3. Positive semi-definiteness: all eigenvalues >= 0
        """
        is_hermitian = bool(np.allclose(rho, np.conj(rho.T), atol=1e-5))
        trace_val = float(np.real(np.trace(rho)))
        is_unit_trace = bool(np.isclose(trace_val, 1.0, atol=1e-4))
        eigenvalues = [float(v) for v in np.linalg.eigvalsh(rho)]
        is_psd = bool(all(ev >= -1e-5 for ev in eigenvalues))

        return {
            "is_hermitian": is_hermitian,
            "is_unit_trace": is_unit_trace,
            "trace": round(trace_val, 4),
            "is_positive_semidefinite": is_psd,
            "eigenvalues": [round(ev, 4) for ev in eigenvalues]
        }

    def analyze(self, w_ref: np.ndarray, w_curr: np.ndarray) -> Dict[str, Any]:
        """
        Calculates density matrices, quantum fidelity, trace distance, and quantum drift score.
        w_ref shape: (N, D), w_curr shape: (M, D)
        """
        rho_ref = self.window_density_matrix(w_ref)
        rho_curr = self.window_density_matrix(w_curr)

        fidelity = self.compute_quantum_fidelity(rho_ref, rho_curr)
        trace_dist = self.compute_trace_distance(rho_ref, rho_curr)

        # D_quantum = 0.6 * (1 - Fidelity) + 0.4 * (Trace Distance)
        quantum_score = float(np.clip(
            self.fidelity_weight * (1.0 - fidelity) + self.trace_distance_weight * trace_dist,
            0.0, 1.0
        ))

        return {
            "fidelity": fidelity,
            "trace_distance": trace_dist,
            "quantum_score": quantum_score,
            "rho_ref": [[float(np.real(rho_ref[i, j])) for j in range(2)] for i in range(2)],
            "rho_curr": [[float(np.real(rho_curr[i, j])) for j in range(2)] for i in range(2)],
            "hermiticity_ref": self.validate_hermiticity(rho_ref),
            "hermiticity_curr": self.validate_hermiticity(rho_curr)
        }
