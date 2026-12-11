"""
Synthetic Data Stream Generator for Concept/Distribution Drift Detection.

Phases:
1. Stable Baseline (0-99)
2. Gradual Drift (100-199)
3. Sudden Drift (200-299)
4. Recovery (300-399)
5. Stable New Distribution (400-499)
"""

import numpy as np
from typing import Dict, Any, Generator

class SyntheticStreamGenerator:
    def __init__(self, phase_length: int = 100, feature_dim: int = 4, seed: int = 42):
        self.phase_length = phase_length
        self.feature_dim = feature_dim
        self.rng = np.random.RandomState(seed)
        self.current_step = 0

    def reset(self, seed: int = 42):
        self.current_step = 0
        self.rng = np.random.RandomState(seed)

    def get_phase_info(self, step: int) -> tuple[str, bool]:
        phase_idx = (step // self.phase_length) % 5
        sub_step = step % self.phase_length

        if phase_idx == 0:
            return "1. Stable Baseline", False
        elif phase_idx == 1:
            # Gradual drift starts becoming significant in second half of phase 2
            is_drift = sub_step >= (self.phase_length // 2)
            return "2. Gradual Drift", is_drift
        elif phase_idx == 2:
            # Sudden drift active throughout phase 3
            return "3. Sudden Drift", True
        elif phase_idx == 3:
            # Recovery phase - transitioning
            is_drift = sub_step < (self.phase_length // 2)
            return "4. Recovery", is_drift
        else:
            return "5. Stable New Distribution", False

    def generate_sample(self, step: int = None) -> Dict[str, Any]:
        if step is None:
            step = self.current_step
            self.current_step += 1

        phase_name, is_ground_truth_drift = self.get_phase_info(step)
        phase_idx = (step // self.phase_length) % 5
        sub_step = step % self.phase_length

        if phase_idx == 0:
            # Stable Baseline: mean=0, std=1
            features = self.rng.normal(loc=0.0, scale=1.0, size=self.feature_dim)
        elif phase_idx == 1:
            # Gradual Drift: mean shifts 0.0 -> 1.5 linearly
            alpha = sub_step / float(self.phase_length)
            mean_shift = alpha * 1.5
            features = self.rng.normal(loc=mean_shift, scale=1.0, size=self.feature_dim)
        elif phase_idx == 2:
            # Sudden Drift: mean=3.0, scale=2.0
            features = self.rng.normal(loc=3.0, scale=2.0, size=self.feature_dim)
        elif phase_idx == 3:
            # Recovery: mean transitions 3.0 -> 0.5
            alpha = sub_step / float(self.phase_length)
            mean_shift = 3.0 - alpha * (3.0 - 0.5)
            scale = 2.0 - alpha * (2.0 - 1.2)
            features = self.rng.normal(loc=mean_shift, scale=scale, size=self.feature_dim)
        else:
            # Stable New Distribution: mean=0.5, scale=1.2
            features = self.rng.normal(loc=0.5, scale=1.2, size=self.feature_dim)

        # Synthetic classification label: y = 1 if sum(features) > mean_threshold else 0
        # Decision boundary also experiences drift in phase 2 and 3
        bias = 0.0 if phase_idx in [0, 4] else (1.0 if phase_idx == 1 else 2.0)
        label = 1 if (np.sum(features) > bias) else 0

        return {
            "step": step,
            "features": features.tolist(),
            "label": int(label),
            "phase": phase_name,
            "is_ground_truth_drift": is_ground_truth_drift
        }

    def stream_generator(self, num_samples: int = 500) -> Generator[Dict[str, Any], None, None]:
        for i in range(num_samples):
            yield self.generate_sample(i)
