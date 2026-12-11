"""
Classical Statistical Distribution Drift Detection Module.
As specified in Block 5 (Classical Module) of the Design Framework:
1. Jensen-Shannon Divergence (JSD)
2. Wasserstein Distance (W1)
3. Z-Score Thresholds (Z_max, Z_mean)
Plus complementary statistical tests:
4. Kullback-Leibler (KL) Divergence
5. Population Stability Index (PSI)
6. Normalized Mean Shift (Delta mu)
7. Variance Ratio Shift (R_var)
"""

import numpy as np
from typing import Dict, Any

class ClassicalDriftDetector:
    def __init__(self, num_bins: int = 10, eps: float = 1e-6, z_threshold: float = 2.5):
        self.num_bins = num_bins
        self.eps = eps
        self.z_threshold = z_threshold

    def compute_kl_divergence(self, p: np.ndarray, q: np.ndarray) -> float:
        """Kullback-Leibler Divergence between two probability distributions."""
        p_safe = p + self.eps
        q_safe = q + self.eps
        kl = np.sum(p_safe * np.log(p_safe / q_safe))
        return float(np.maximum(0.0, kl))

    def compute_jsd(self, p: np.ndarray, q: np.ndarray) -> float:
        """
        Jensen-Shannon Divergence (JSD).
        JSD(P || Q) = 0.5 * KL(P || M) + 0.5 * KL(Q || M), where M = 0.5 * (P + Q).
        Bounded in [0, ln(2)] (normalized by ln(2) into [0, 1]).
        """
        p_safe = p + self.eps
        q_safe = q + self.eps
        m = 0.5 * (p_safe + q_safe)
        kl_pm = np.sum(p_safe * np.log(p_safe / m))
        kl_qm = np.sum(q_safe * np.log(q_safe / m))
        jsd_raw = 0.5 * (kl_pm + kl_qm)
        normalized_jsd = jsd_raw / np.log(2.0)
        return float(np.clip(normalized_jsd, 0.0, 1.0))

    def compute_wasserstein_1d(self, u: np.ndarray, v: np.ndarray) -> float:
        """
        1D First Wasserstein Distance (Earth Mover's Distance) using empirical quantile differences.
        """
        u_sorted = np.sort(u)
        v_sorted = np.sort(v)
        # Quantile interpolation
        quantiles = np.linspace(0.01, 0.99, 50)
        u_q = np.quantile(u_sorted, quantiles)
        v_q = np.quantile(v_sorted, quantiles)
        w1 = float(np.mean(np.abs(u_q - v_q)))
        # Normalize relative to reference standard deviation
        ref_scale = float(np.std(u_sorted)) + self.eps
        norm_w1 = float(1.0 - np.exp(-1.2 * (w1 / ref_scale)))
        return float(np.clip(norm_w1, 0.0, 1.0))

    def compute_psi(self, p: np.ndarray, q: np.ndarray) -> float:
        """Population Stability Index (PSI)."""
        p_safe = p + self.eps
        q_safe = q + self.eps
        psi = np.sum((p_safe - q_safe) * np.log(p_safe / q_safe))
        return float(np.maximum(0.0, psi))

    def analyze(self, w_ref: np.ndarray, w_curr: np.ndarray) -> Dict[str, Any]:
        """
        Calculates feature-level and overall classical statistical drift metrics.
        w_ref shape: (N, D), w_curr shape: (M, D)
        """
        w_ref = np.asarray(w_ref, dtype=np.float64)
        w_curr = np.asarray(w_curr, dtype=np.float64)

        if w_ref.ndim == 1:
            w_ref = w_ref.reshape(1, -1)
        if w_curr.ndim == 1:
            w_curr = w_curr.reshape(1, -1)

        N, D = w_ref.shape
        M, _ = w_curr.shape

        jsd_scores = []
        wasserstein_scores = []
        z_scores = []
        kl_scores = []
        psi_scores = []
        mean_shift_scores = []
        var_ratio_scores = []

        for d in range(D):
            ref_col = w_ref[:, d]
            curr_col = w_curr[:, d]

            # 1. Z-Score calculation
            ref_mean = float(np.mean(ref_col))
            ref_std = float(np.std(ref_col)) + self.eps
            curr_mean = float(np.mean(curr_col))
            z_val = abs(curr_mean - ref_mean) / ref_std
            z_scores.append(z_val)

            # 2. Wasserstein Distance
            w1_score = self.compute_wasserstein_1d(ref_col, curr_col)
            wasserstein_scores.append(w1_score)

            # Histograms for JSD, KL, and PSI
            min_val = min(float(np.min(ref_col)), float(np.min(curr_col)))
            max_val = max(float(np.max(ref_col)), float(np.max(curr_col)))

            if np.isclose(min_val, max_val):
                bins = np.linspace(min_val - 0.5, max_val + 0.5, self.num_bins + 1)
            else:
                bins = np.linspace(min_val, max_val, self.num_bins + 1)

            p_counts, _ = np.histogram(ref_col, bins=bins)
            q_counts, _ = np.histogram(curr_col, bins=bins)

            p = p_counts / float(max(1, N))
            q = q_counts / float(max(1, M))

            # 3. Jensen-Shannon Divergence
            jsd_scores.append(self.compute_jsd(p, q))

            # 4. KL Divergence
            raw_kl = self.compute_kl_divergence(p, q)
            kl_scores.append(float(1.0 - np.exp(-1.5 * raw_kl)))

            # 5. PSI
            raw_psi = self.compute_psi(p, q)
            psi_scores.append(float(min(1.0, raw_psi / 0.5)))

            # 6. Mean Shift
            mean_shift_scores.append(float(1.0 - np.exp(-1.0 * z_val)))

            # 7. Variance Ratio
            ref_var = float(np.var(ref_col)) + self.eps
            curr_var = float(np.var(curr_col)) + self.eps
            r_var = abs(np.log(curr_var / ref_var))
            var_ratio_scores.append(float(1.0 - np.exp(-0.8 * r_var)))

        avg_jsd = float(np.mean(jsd_scores))
        avg_w1 = float(np.mean(wasserstein_scores))
        max_z = float(np.max(z_scores)) if z_scores else 0.0
        avg_z = float(np.mean(z_scores)) if z_scores else 0.0
        z_normalized_score = float(1.0 - np.exp(-0.6 * max(0.0, max_z - 1.0)))

        avg_kl = float(np.mean(kl_scores))
        avg_psi = float(np.mean(psi_scores))
        avg_mean_shift = float(np.mean(mean_shift_scores))
        avg_var_ratio = float(np.mean(var_ratio_scores))

        # Overall Classical Drift Score S_classical in [0, 1]
        # Weighted combination of core framework metrics: JSD, Wasserstein, Z-Score, and PSI/KL
        classical_score = float(np.clip(
            0.35 * avg_jsd + 0.35 * avg_w1 + 0.20 * z_normalized_score + 0.10 * avg_psi,
            0.0, 1.0
        ))

        return {
            "jsd": avg_jsd,
            "wasserstein": avg_w1,
            "z_score_max": max_z,
            "z_score_mean": avg_z,
            "z_normalized_score": z_normalized_score,
            "kl_divergence": avg_kl,
            "psi": avg_psi,
            "mean_shift": avg_mean_shift,
            "variance_ratio": avg_var_ratio,
            "classical_score": classical_score
        }
