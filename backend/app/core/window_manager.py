"""
Sliding Window Manager for Concept/Distribution Drift Detection.

Maintains reference window W_ref and current sliding window W_curr.
"""

from collections import deque
import numpy as np
from typing import Optional, Tuple

class SlidingWindowManager:
    def __init__(self, ref_size: int = 50, curr_size: int = 50):
        self.ref_size = ref_size
        self.curr_size = curr_size
        self.ref_window = deque(maxlen=ref_size)
        self.curr_window = deque(maxlen=curr_size)

    def reset(self):
        self.ref_window.clear()
        self.curr_window.clear()

    def add_sample(self, features: list[float] | np.ndarray):
        features = np.asarray(features, dtype=np.float64)

        # Fill reference window first
        if len(self.ref_window) < self.ref_size:
            self.ref_window.append(features)

        # Continually fill current sliding window
        self.curr_window.append(features)

    def is_ready(self) -> bool:
        return len(self.ref_window) >= self.ref_size and len(self.curr_window) >= self.curr_size

    def get_reference_window(self) -> np.ndarray:
        return np.array(self.ref_window, dtype=np.float64)

    def get_current_window(self) -> np.ndarray:
        return np.array(self.curr_window, dtype=np.float64)

    def update_reference_from_current(self):
        """On confirmed drift adaptation, reset reference window to the recent current window state."""
        curr_arr = list(self.curr_window)
        self.ref_window.clear()
        for sample in curr_arr:
            self.ref_window.append(sample)
