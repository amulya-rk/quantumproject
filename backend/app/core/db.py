"""
Storage Layer (SQLite) for Hybrid Quantum-Classical Concept Drift Detection Framework.
Manages the 5 persistent SQLite databases specified in the design framework:
1. telemetry.db  - Raw HTTP request/response telemetry logs
2. baseline.db   - Baseline window feature distributions & reference vectors
3. drift.db      - Real-time drift measurements (classical, quantum, hybrid)
4. events.db     - Detected security events and drift alerts
5. results.db    - Experimental evaluation & ablation study benchmark logs
"""

import os
import sqlite3
import json
import time
from typing import Dict, Any, List, Optional

SQLITE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
    "data", "sqlite"
)

class SQLiteStorageManager:
    def __init__(self, db_dir: str = SQLITE_DIR):
        self.db_dir = db_dir
        os.makedirs(self.db_dir, exist_ok=True)

        self.telemetry_db = os.path.join(self.db_dir, "telemetry.db")
        self.baseline_db = os.path.join(self.db_dir, "baseline.db")
        self.drift_db = os.path.join(self.db_dir, "drift.db")
        self.events_db = os.path.join(self.db_dir, "events.db")
        self.results_db = os.path.join(self.db_dir, "results.db")

        self._init_all_dbs()

    def _get_connection(self, db_path: str) -> sqlite3.Connection:
        conn = sqlite3.connect(db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_all_dbs(self):
        """Initializes tables across all 5 SQLite databases."""
        # 1. telemetry.db
        with self._get_connection(self.telemetry_db) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    iso_time TEXT,
                    client_ip TEXT,
                    method TEXT,
                    path TEXT,
                    status_code INTEGER,
                    response_time_ms REAL,
                    payload_size INTEGER,
                    user_id TEXT,
                    is_login_fail INTEGER DEFAULT 0,
                    is_error INTEGER DEFAULT 0,
                    traffic_type TEXT DEFAULT 'normal'
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_ts ON requests(timestamp)")

        # 2. baseline.db
        with self._get_connection(self.baseline_db) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS baselines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at REAL,
                    window_size_seconds INTEGER,
                    sample_count INTEGER,
                    features_mean_json TEXT,
                    features_std_json TEXT,
                    density_matrix_json TEXT,
                    is_active INTEGER DEFAULT 1
                )
            """)

        # 3. drift.db
        with self._get_connection(self.drift_db) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS measurements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    iso_time TEXT,
                    step INTEGER,
                    classical_score REAL,
                    quantum_score REAL,
                    hybrid_score REAL,
                    threshold REAL,
                    is_drift INTEGER,
                    jsd REAL,
                    wasserstein REAL,
                    z_score_max REAL,
                    quantum_fidelity REAL,
                    trace_distance REAL,
                    model_accuracy REAL,
                    traffic_label TEXT
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_drift_ts ON measurements(timestamp)")

        # 4. events.db
        with self._get_connection(self.events_db) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS security_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    iso_time TEXT,
                    severity TEXT,
                    event_type TEXT,
                    hybrid_score REAL,
                    threshold REAL,
                    traffic_signature TEXT,
                    action_taken TEXT,
                    details_json TEXT
                )
            """)

        # 5. results.db
        with self._get_connection(self.results_db) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS evaluation_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    dataset_name TEXT,
                    stream_length INTEGER,
                    threshold REAL,
                    classical_f1 REAL,
                    classical_detection_rate REAL,
                    classical_far REAL,
                    quantum_f1 REAL,
                    quantum_detection_rate REAL,
                    quantum_far REAL,
                    hybrid_f1 REAL,
                    hybrid_detection_rate REAL,
                    hybrid_far REAL,
                    detection_delay REAL,
                    summary_json TEXT
                )
            """)

    # --- Telemetry Operations ---
    def log_telemetry(self, req: Dict[str, Any]):
        """Persists a captured HTTP request to telemetry.db."""
        ts = req.get("timestamp", time.time())
        iso = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
        with self._get_connection(self.telemetry_db) as conn:
            conn.execute("""
                INSERT INTO requests (
                    timestamp, iso_time, client_ip, method, path,
                    status_code, response_time_ms, payload_size, user_id,
                    is_login_fail, is_error, traffic_type
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ts, iso, req.get("client_ip", "127.0.0.1"),
                req.get("method", "GET"), req.get("path", "/"),
                req.get("status_code", 200), req.get("response_time_ms", 10.0),
                req.get("payload_size", 0), req.get("user_id", "guest"),
                1 if req.get("is_login_fail") else 0,
                1 if req.get("is_error") else 0,
                req.get("traffic_type", "normal")
            ))

    def get_recent_telemetry(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._get_connection(self.telemetry_db) as conn:
            cursor = conn.execute("SELECT * FROM requests ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def get_telemetry_count(self) -> int:
        with self._get_connection(self.telemetry_db) as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM requests")
            return cursor.fetchone()[0]

    # --- Baseline Operations ---
    def save_baseline(self, window_size_s: int, sample_count: int, mean: List[float], std: List[float], dm: List[List[float]]):
        with self._get_connection(self.baseline_db) as conn:
            conn.execute("UPDATE baselines SET is_active = 0")
            conn.execute("""
                INSERT INTO baselines (
                    created_at, window_size_seconds, sample_count,
                    features_mean_json, features_std_json, density_matrix_json, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, 1)
            """, (
                time.time(), window_size_s, sample_count,
                json.dumps(mean), json.dumps(std), json.dumps(dm)
            ))

    def get_active_baseline(self) -> Optional[Dict[str, Any]]:
        with self._get_connection(self.baseline_db) as conn:
            cursor = conn.execute("SELECT * FROM baselines WHERE is_active = 1 ORDER BY id DESC LIMIT 1")
            row = cursor.fetchone()
            if not row:
                return None
            res = dict(row)
            res["features_mean"] = json.loads(res["features_mean_json"])
            res["features_std"] = json.loads(res["features_std_json"])
            res["density_matrix"] = json.loads(res["density_matrix_json"])
            return res

    # --- Drift Operations ---
    def log_drift_measurement(self, m: Dict[str, Any]):
        ts = m.get("timestamp", time.time())
        iso = time.strftime("%H:%M:%S", time.localtime(ts))
        with self._get_connection(self.drift_db) as conn:
            conn.execute("""
                INSERT INTO measurements (
                    timestamp, iso_time, step, classical_score, quantum_score, hybrid_score,
                    threshold, is_drift, jsd, wasserstein, z_score_max, quantum_fidelity,
                    trace_distance, model_accuracy, traffic_label
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ts, iso, m.get("step", 0),
                m.get("classical_score", 0.0), m.get("quantum_score", 0.0), m.get("hybrid_score", 0.0),
                m.get("threshold", 0.35), 1 if m.get("is_drift") else 0,
                m.get("jsd", 0.0), m.get("wasserstein", 0.0), m.get("z_score_max", 0.0),
                m.get("quantum_fidelity", 1.0), m.get("trace_distance", 0.0),
                m.get("model_accuracy", 1.0), m.get("traffic_label", "normal")
            ))

    def get_recent_drift(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._get_connection(self.drift_db) as conn:
            cursor = conn.execute("SELECT * FROM measurements ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()][::-1]

    # --- Security Events Operations ---
    def log_security_event(self, evt: Dict[str, Any]):
        ts = evt.get("timestamp", time.time())
        iso = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
        with self._get_connection(self.events_db) as conn:
            conn.execute("""
                INSERT INTO security_events (
                    timestamp, iso_time, severity, event_type, hybrid_score,
                    threshold, traffic_signature, action_taken, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ts, iso, evt.get("severity", "MEDIUM"),
                evt.get("event_type", "CONCEPT_DRIFT_ALERT"),
                evt.get("hybrid_score", 0.0), evt.get("threshold", 0.35),
                evt.get("traffic_signature", "Unknown"),
                evt.get("action_taken", "Reference Window Reset & ML Adaptation"),
                json.dumps(evt.get("details", {}))
            ))

    def get_recent_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._get_connection(self.events_db) as conn:
            cursor = conn.execute("SELECT * FROM security_events ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]

    # --- Results Operations ---
    def log_evaluation_run(self, run: Dict[str, Any]):
        with self._get_connection(self.results_db) as conn:
            conn.execute("""
                INSERT INTO evaluation_runs (
                    timestamp, dataset_name, stream_length, threshold,
                    classical_f1, classical_detection_rate, classical_far,
                    quantum_f1, quantum_detection_rate, quantum_far,
                    hybrid_f1, hybrid_detection_rate, hybrid_far,
                    detection_delay, summary_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                time.time(), run.get("dataset_name", "CICIDS2017"),
                run.get("stream_length", 300), run.get("threshold", 0.35),
                run.get("classical_f1", 0.0), run.get("classical_detection_rate", 0.0), run.get("classical_far", 0.0),
                run.get("quantum_f1", 0.0), run.get("quantum_detection_rate", 0.0), run.get("quantum_far", 0.0),
                run.get("hybrid_f1", 0.0), run.get("hybrid_detection_rate", 0.0), run.get("hybrid_far", 0.0),
                run.get("detection_delay", 0.0), json.dumps(run)
            ))

    def get_database_status(self) -> Dict[str, Any]:
        """Returns row counts and file sizes for the 5 SQLite databases."""
        dbs = {
            "telemetry.db": self.telemetry_db,
            "baseline.db": self.baseline_db,
            "drift.db": self.drift_db,
            "events.db": self.events_db,
            "results.db": self.results_db
        }
        res = {}
        for name, path in dbs.items():
            size_bytes = os.path.getsize(path) if os.path.exists(path) else 0
            count = 0
            try:
                table_map = {
                    "telemetry.db": "requests",
                    "baseline.db": "baselines",
                    "drift.db": "measurements",
                    "events.db": "security_events",
                    "results.db": "evaluation_runs"
                }
                with self._get_connection(path) as conn:
                    cur = conn.execute(f"SELECT COUNT(*) FROM {table_map[name]}")
                    count = cur.fetchone()[0]
            except Exception:
                count = 0

            res[name] = {
                "size_kb": round(size_bytes / 1024, 2),
                "record_count": count,
                "status": "connected"
            }
        return res

# Global storage instance
storage_instance = SQLiteStorageManager()
