"""
Feature Engineering Layer (16 Traffic Features) for Web Application Telemetry.
As specified in Block 3 of the Design Framework:
1. Request rate (req/s)
2. Average response time (ms)
3. Status code 2xx ratio
4. Status code 4xx ratio
5. Status code 5xx ratio
6. Failed login count
7. Failed login rate
8. Unique IPs count
9. Unique users count
10. Error rate ((4xx+5xx)/total)
11. Average payload size (bytes)
12. Maximum payload size (bytes)
13. Endpoint-wise entropy (Shannon entropy of accessed URLs)
14. Login/auth endpoint ratio
15. Inter-arrival time variance (burstiness)
16. POST/mutation method ratio
"""

import math
import numpy as np
from typing import List, Dict, Any

FEATURE_NAMES = [
    "request_rate",
    "avg_response_time",
    "status_2xx_ratio",
    "status_4xx_ratio",
    "status_5xx_ratio",
    "failed_login_count",
    "failed_login_rate",
    "unique_ips",
    "unique_users",
    "error_rate",
    "avg_payload_size",
    "max_payload_size",
    "endpoint_entropy",
    "login_endpoint_ratio",
    "time_variance",
    "post_ratio"
]

class FeatureExtractor:
    @staticmethod
    def extract_16_features(requests: List[Dict[str, Any]], window_duration_s: float = 10.0) -> np.ndarray:
        """
        Computes the 16 numerical traffic features from a window of HTTP request records.
        Returns a 1D numpy array of shape (16,).
        """
        if not requests:
            return np.zeros(16, dtype=np.float64)

        N = len(requests)
        duration = max(1.0, float(window_duration_s))

        # 1. Request rate
        request_rate = float(N) / duration

        # 2. Response times
        r_times = [float(r.get("response_time_ms", 10.0)) for r in requests]
        avg_response_time = float(np.mean(r_times)) if r_times else 0.0

        # Status codes
        s_codes = [int(r.get("status_code", 200)) for r in requests]
        count_2xx = sum(1 for c in s_codes if 200 <= c < 300)
        count_4xx = sum(1 for c in s_codes if 400 <= c < 500)
        count_5xx = sum(1 for c in s_codes if 500 <= c < 600)

        # 3, 4, 5. Status code ratios
        status_2xx_ratio = float(count_2xx) / float(N)
        status_4xx_ratio = float(count_4xx) / float(N)
        status_5xx_ratio = float(count_5xx) / float(N)

        # 6, 7. Failed logins
        failed_logins = sum(1 for r in requests if r.get("is_login_fail", False) or (r.get("path") == "/login" and r.get("status_code") in [401, 403]))
        failed_login_rate = float(failed_logins) / float(N)

        # 8, 9. Unique IPs and Users
        unique_ips = len(set(r.get("client_ip", "127.0.0.1") for r in requests))
        unique_users = len(set(r.get("user_id", "guest") for r in requests))

        # 10. Combined Error rate
        error_rate = float(count_4xx + count_5xx) / float(N)

        # 11, 12. Payload sizes
        payloads = [float(r.get("payload_size", 0)) for r in requests]
        avg_payload_size = float(np.mean(payloads)) if payloads else 0.0
        max_payload_size = float(np.max(payloads)) if payloads else 0.0

        # 13. Endpoint-wise entropy (Shannon entropy)
        endpoints = [r.get("path", "/") for r in requests]
        endpoint_counts = {}
        for ep in endpoints:
            endpoint_counts[ep] = endpoint_counts.get(ep, 0) + 1
        
        entropy = 0.0
        for ep, count in endpoint_counts.items():
            p_ep = float(count) / float(N)
            if p_ep > 0:
                entropy -= p_ep * math.log2(p_ep)

        # 14. Login/auth endpoint ratio
        auth_count = sum(1 for ep in endpoints if ep in ["/login", "/register", "/auth"])
        login_endpoint_ratio = float(auth_count) / float(N)

        # 15. Inter-arrival time variance
        timestamps = sorted([float(r.get("timestamp", 0.0)) for r in requests])
        if len(timestamps) > 1:
            diffs = np.diff(timestamps)
            time_variance = float(np.var(diffs))
        else:
            time_variance = 0.0

        # 16. POST / mutation ratio
        post_count = sum(1 for r in requests if r.get("method") in ["POST", "PUT", "DELETE"])
        post_ratio = float(post_count) / float(N)

        feature_vector = np.array([
            request_rate,
            avg_response_time,
            status_2xx_ratio,
            status_4xx_ratio,
            status_5xx_ratio,
            float(failed_logins),
            failed_login_rate,
            float(unique_ips),
            float(unique_users),
            error_rate,
            avg_payload_size,
            max_payload_size,
            entropy,
            login_endpoint_ratio,
            time_variance,
            post_ratio
        ], dtype=np.float64)

        return feature_vector

    @staticmethod
    def normalize_features(features: np.ndarray) -> np.ndarray:
        """
        Normalizes the 16 features into standard [0, 1] range using realistic network bounds.
        """
        # Upper bounds for standard scaling
        bounds = np.array([
            100.0,   # request_rate (100 req/s)
            1000.0,  # avg_response_time (1000ms)
            1.0,     # status_2xx_ratio
            1.0,     # status_4xx_ratio
            1.0,     # status_5xx_ratio
            50.0,    # failed_login_count
            1.0,     # failed_login_rate
            50.0,    # unique_ips
            50.0,    # unique_users
            1.0,     # error_rate
            10000.0, # avg_payload_size (10KB)
            50000.0, # max_payload_size (50KB)
            4.0,     # endpoint_entropy (log2(16) = 4)
            1.0,     # login_endpoint_ratio
            10.0,    # time_variance
            1.0      # post_ratio
        ], dtype=np.float64)

        normalized = np.clip(features / (bounds + 1e-6), 0.0, 1.0)
        return normalized

    @staticmethod
    def features_to_dict(features: np.ndarray) -> Dict[str, float]:
        return {name: round(float(val), 4) for name, val in zip(FEATURE_NAMES, features)}
