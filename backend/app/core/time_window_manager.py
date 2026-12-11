"""
Sliding Time Window Manager for Web Application Telemetry.
As specified in Block 4 of the Design Framework:
- Reference Window (baseline data)
- Current Window (recent data)
- Configurable window sizes: 5s / 10s / 30s / 60s
"""

import time
import threading
import numpy as np
from collections import deque
from typing import List, Dict, Any, Optional
from backend.app.core.feature_extractor import FeatureExtractor

VALID_WINDOW_SIZES = [5, 10, 30, 60]

class TimeWindowManager:
    def __init__(self, window_size_s: int = 10, max_buffer_duration_s: int = 300):
        self.lock = threading.Lock()
        self.window_size_s = window_size_s if window_size_s in VALID_WINDOW_SIZES else 10
        self.max_buffer_duration_s = max_buffer_duration_s

        # In-memory buffer of captured raw HTTP requests
        self.request_buffer = deque()

        # Matrices of 16-dimensional normalized feature vectors:
        # ref_window_features: (N, 16) representing baseline normal traffic
        # curr_window_features: (M, 16) representing recent window traffic
        self.ref_feature_history = deque(maxlen=50)
        self.curr_feature_history = deque(maxlen=50)

        # Baseline capture state
        self.is_capturing_baseline = False
        self.baseline_captured = False

    def set_window_size(self, seconds: int):
        with self.lock:
            if seconds in VALID_WINDOW_SIZES:
                self.window_size_s = seconds

    def add_request(self, req: Dict[str, Any]):
        """Adds a captured request to the in-memory ring buffer with automatic pruning."""
        with self.lock:
            now = req.get("timestamp", time.time())
            self.request_buffer.append(req)

            # Prune requests older than max_buffer_duration_s
            cutoff = now - self.max_buffer_duration_s
            while self.request_buffer and self.request_buffer[0].get("timestamp", 0) < cutoff:
                self.request_buffer.popleft()

    def update_feature_windows(self) -> Dict[str, Any]:
        """
        Extracts recent features using current window_size_s and updates
        reference and current feature history windows.
        """
        with self.lock:
            now = time.time()
            cutoff_curr = now - self.window_size_s

            # Current window requests
            curr_requests = [r for r in self.request_buffer if r.get("timestamp", 0) >= cutoff_curr]
            if not curr_requests and len(self.request_buffer) > 0:
                # Fallback to most recent requests in buffer so window never shows empty 0s
                curr_requests = list(self.request_buffer)[-25:]

            # Extract 16 features for the current time slice
            raw_features = FeatureExtractor.extract_16_features(curr_requests, float(self.window_size_s))
            norm_features = FeatureExtractor.normalize_features(raw_features)

            self.curr_feature_history.append(norm_features)

            # If capturing baseline or no baseline exists yet, also populate reference window
            if self.is_capturing_baseline or len(self.ref_feature_history) < 20:
                self.ref_feature_history.append(norm_features)
                if len(self.ref_feature_history) >= 20:
                    self.baseline_captured = True

            return {
                "raw_features": raw_features,
                "norm_features": norm_features,
                "request_count_in_window": len(curr_requests),
                "window_size_s": self.window_size_s,
                "total_buffer_count": len(self.request_buffer)
            }

    def is_ready(self) -> bool:
        with self.lock:
            return len(self.ref_feature_history) >= 10 and len(self.curr_feature_history) >= 10

    def get_reference_matrix(self) -> np.ndarray:
        with self.lock:
            if not self.ref_feature_history:
                return np.zeros((1, 16), dtype=np.float64)
            return np.array(self.ref_feature_history, dtype=np.float64)

    def get_current_matrix(self) -> np.ndarray:
        with self.lock:
            if not self.curr_feature_history:
                return np.zeros((1, 16), dtype=np.float64)
            return np.array(self.curr_feature_history, dtype=np.float64)

    def start_baseline_capture(self):
        with self.lock:
            self.ref_feature_history.clear()
            self.is_capturing_baseline = True
            self.baseline_captured = False

    def stop_baseline_capture(self):
        with self.lock:
            self.is_capturing_baseline = False
            if len(self.ref_feature_history) > 0:
                self.baseline_captured = True

    def reset(self):
        with self.lock:
            self.request_buffer.clear()
            self.ref_feature_history.clear()
            self.curr_feature_history.clear()
            self.is_capturing_baseline = False
            self.baseline_captured = False

    def update_reference_from_current(self):
        """On confirmed drift adaptation, updates reference window to match current distribution."""
        with self.lock:
            curr_list = list(self.curr_feature_history)
            self.ref_feature_history.clear()
            for feat in curr_list:
                self.ref_feature_history.append(feat)
