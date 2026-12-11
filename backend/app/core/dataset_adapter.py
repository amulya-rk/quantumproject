"""
CICIDS2017 Network Dataset Adapter for Real-Time Dataset Replay.

Supports Parquet (*.parquet) and CSV (*.csv) files from data/cicids2017/.
Replays recorded network traffic records sequentially using chunked batch iteration
to maintain a minimal memory footprint (< 25MB).

Input features for drift detection are strictly numeric network flow metrics.
Ground-truth attack labels are isolated for ML training and evaluation only,
and NEVER injected into drift detection feature vectors.
"""

import os
import glob
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Generator
import pyarrow.parquet as pq

from backend.app.config import (
    CICIDS2017_DIR,
    CICIDS2017_BATCH_SIZE,
    CICIDS2017_DEFAULT_FILE,
    CICIDS2017_FEATURES
)

# Standard logarithmic scaling upper bounds for network flow metrics:
# [Flow Duration, Total Fwd Packets, Packet Length Mean, Flow Packets/s]
FEATURE_LOG_BOUNDS = np.array([19.0, 13.0, 9.0, 15.0], dtype=np.float32)


class CICIDS2017Adapter:
    def __init__(self, data_dir: str = CICIDS2017_DIR, batch_size: int = CICIDS2017_BATCH_SIZE):
        self.data_dir = data_dir
        self.batch_size = batch_size
        self.available_files: List[Dict[str, Any]] = []
        self.current_file: Optional[str] = None
        self.is_loaded = False

        # Parquet / Batch Streaming State
        self.parquet_file: Optional[pq.ParquetFile] = None
        self.total_rows = 0
        self.feature_names = CICIDS2017_FEATURES
        self.label_col = "Label"

        self.current_batch_df: Optional[pd.DataFrame] = None
        self.current_batch_features: Optional[np.ndarray] = None
        self.current_batch_labels: Optional[np.ndarray] = None
        self.current_batch_attack_names: Optional[List[str]] = None
        self.current_batch_row_idx = 0
        self.batch_start_offset = 0
        self.current_step = 0
        self.start_offset = 0

        self.scan_dataset()

    def scan_dataset(self) -> Dict[str, Any]:
        """Scans data/cicids2017 for Parquet and CSV files and extracts metadata without full loading."""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir, exist_ok=True)

        parquet_files = sorted(glob.glob(os.path.join(self.data_dir, "*.parquet")))
        csv_files = sorted(glob.glob(os.path.join(self.data_dir, "*.csv")))
        all_files = parquet_files + csv_files

        file_infos = []
        for f in all_files:
            file_name = os.path.basename(f)
            file_size_mb = round(os.path.getsize(f) / (1024 * 1024), 2)
            num_rows = 0
            fmt = "parquet" if f.endswith(".parquet") else "csv"

            if fmt == "parquet":
                try:
                    meta = pq.ParquetFile(f).metadata
                    num_rows = meta.num_rows
                except Exception:
                    num_rows = 0

            file_infos.append({
                "file_name": file_name,
                "file_path": f,
                "format": fmt,
                "size_mb": file_size_mb,
                "num_rows": num_rows,
                "label": file_name.replace("-no-metadata", "").replace(".parquet", "").replace(".csv", "")
            })

        self.available_files = file_infos

        if file_infos:
            return {
                "available": True,
                "file_count": len(file_infos),
                "files": file_infos,
                "message": f"Discovered {len(file_infos)} CICIDS2017 dataset file(s) ({len(parquet_files)} Parquet, {len(csv_files)} CSV)."
            }
        else:
            return {
                "available": False,
                "file_count": 0,
                "files": [],
                "message": "No CICIDS2017 dataset files found in data/cicids2017/. Supported formats: .parquet, .csv"
            }

    def _resolve_target_file(self, file_path_or_name: Optional[str] = None) -> Optional[str]:
        """Resolves target file path from name, path, or default fallback."""
        if not self.available_files:
            self.scan_dataset()
            if not self.available_files:
                return None

        if file_path_or_name:
            # Check if direct path exists
            if os.path.exists(file_path_or_name):
                return file_path_or_name
            # Check if filename in data_dir
            joined = os.path.join(self.data_dir, os.path.basename(file_path_or_name))
            if os.path.exists(joined):
                return joined
            # Match by basename in available files
            for fi in self.available_files:
                if fi["file_name"] == file_path_or_name or fi["label"] == file_path_or_name:
                    return fi["file_path"]

        # Prefer default file if present
        for fi in self.available_files:
            if fi["file_name"] == CICIDS2017_DEFAULT_FILE:
                return fi["file_path"]

        # Fallback to first discovered file
        return self.available_files[0]["file_path"]

    def find_attack_transition_offset(self, file_path: str, search_limit: int = 50000) -> int:
        """
        Locates the first non-benign attack row index in a Parquet dataset file.
        Useful for benchmark experiments spanning normal-to-attack drift transitions.
        """
        if not file_path.endswith(".parquet"):
            return 0

        try:
            pf = pq.ParquetFile(file_path)
            offset = 0
            for batch in pf.iter_batches(batch_size=5000, columns=["Label"]):
                labels = batch.column(0).to_pylist()
                for idx, lbl in enumerate(labels):
                    clean_lbl = str(lbl).strip().upper()
                    if clean_lbl not in ["BENIGN", "NORMAL"]:
                        return offset + idx
                offset += len(labels)
                if offset >= search_limit:
                    break
            return 0
        except Exception:
            return 0

    def load_dataset(self, file_path: Optional[str] = None, start_offset: int = 0) -> bool:
        """
        Initializes real-time streaming replay for the target dataset file.
        Does NOT load the entire file into memory; sets up on-demand batch iteration.
        """
        target = self._resolve_target_file(file_path)
        if not target or not os.path.exists(target):
            self.is_loaded = False
            return False

        self.current_file = target
        self.start_offset = max(0, start_offset)
        self.current_step = 0
        self.batch_start_offset = self.start_offset
        self.current_batch_row_idx = 0

        try:
            if target.endswith(".parquet"):
                self.parquet_file = pq.ParquetFile(target)
                self.total_rows = self.parquet_file.metadata.num_rows

                # Confirm column names
                schema_cols = self.parquet_file.schema.names
                self.feature_names = [f for f in CICIDS2017_FEATURES if f in schema_cols]
                if len(self.feature_names) < 4:
                    # Fallback to first 4 numeric columns if standard names differ
                    numeric_candidates = [
                        c for c in schema_cols
                        if c != "Label" and not any(k in c.lower() for k in ["ip", "time", "date", "id", "port"])
                    ]
                    self.feature_names = numeric_candidates[:4]

                self.label_col = "Label" if "Label" in schema_cols else schema_cols[-1]
            else:
                # CSV support fallback
                self.parquet_file = None
                df_sample = pd.read_csv(target, nrows=5)
                cols = [c.strip() for c in df_sample.columns]
                self.feature_names = [f for f in CICIDS2017_FEATURES if f in cols]
                if len(self.feature_names) < 4:
                    self.feature_names = df_sample.select_dtypes(include=[np.number]).columns.tolist()[:4]
                self.label_col = "Label" if "Label" in cols else cols[-1]
                with open(target, "r", encoding="utf-8", errors="ignore") as f:
                    self.total_rows = sum(1 for _ in f) - 1

            # Pre-load first batch
            success = self._load_batch(self.batch_start_offset)
            self.is_loaded = success
            return success

        except Exception as e:
            print(f"Error initializing CICIDS2017 stream: {e}")
            self.is_loaded = False
            return False

    def _load_batch(self, start_idx: int) -> bool:
        """Loads a slice of size `batch_size` starting at `start_idx` into memory."""
        if not self.current_file or self.total_rows == 0:
            return False

        start_row = start_idx % self.total_rows
        end_row = min(start_row + self.batch_size, self.total_rows)

        try:
            cols_to_read = list(self.feature_names) + [self.label_col]

            if self.current_file.endswith(".parquet"):
                # Read table slice with only required columns
                tbl = pq.read_table(self.current_file, columns=cols_to_read)
                batch_tbl = tbl.slice(start_row, end_row - start_row)
                df = batch_tbl.to_pandas()
            else:
                df = pd.read_csv(
                    self.current_file,
                    skiprows=range(1, start_row + 1) if start_row > 0 else None,
                    nrows=end_row - start_row,
                    usecols=cols_to_read
                )

            # 1. Clean feature columns: replace inf with NaN, fill NaN with 0.0
            feat_df = df[self.feature_names].copy()
            feat_df = feat_df.replace([np.inf, -np.inf], np.nan).fillna(0.0)
            raw_matrix = np.maximum(0.0, feat_df.to_numpy(dtype=np.float32))

            # 2. Log1p transformation and normalize into [0.0, 1.0]
            log_matrix = np.log1p(raw_matrix)
            scaled_matrix = np.clip(log_matrix / FEATURE_LOG_BOUNDS, 0.0, 1.0)
            self.current_batch_features = scaled_matrix

            # 3. Clean labels: strictly separate from features
            raw_labels = df[self.label_col].astype(str).tolist()
            binary_labels = []
            attack_names = []

            for lbl in raw_labels:
                cleaned_str = lbl.replace("\ufffd", "-").strip()
                is_benign = cleaned_str.upper() in ["BENIGN", "NORMAL"]
                binary_labels.append(0 if is_benign else 1)
                attack_names.append("Benign" if is_benign else cleaned_str)

            self.current_batch_labels = np.array(binary_labels, dtype=int)
            self.current_batch_attack_names = attack_names
            self.current_batch_df = df
            self.current_batch_row_idx = 0
            self.batch_start_offset = start_row
            return True

        except Exception as e:
            print(f"Error loading batch from {self.current_file}: {e}")
            return False

    def generate_sample(self, step: Optional[int] = None) -> Dict[str, Any]:
        """
        Replays the next sequential sample from the real network dataset stream.
        """
        if not self.is_loaded:
            success = self.load_dataset()
            if not success:
                raise RuntimeError("CICIDS2017 dataset is not loaded and could not be initialized.")

        if step is not None:
            self.current_step = step
        else:
            self.current_step += 1

        # Check if current in-memory batch is exhausted
        if (
            self.current_batch_features is None
            or self.current_batch_row_idx >= len(self.current_batch_features)
        ):
            next_offset = self.batch_start_offset + (
                len(self.current_batch_features) if self.current_batch_features is not None else 0
            )
            self._load_batch(next_offset)

        idx = self.current_batch_row_idx
        feats = self.current_batch_features[idx].tolist()
        label = int(self.current_batch_labels[idx])
        attack_name = self.current_batch_attack_names[idx]
        global_row = (self.batch_start_offset + idx) % max(1, self.total_rows)

        self.current_batch_row_idx += 1
        file_basename = os.path.basename(self.current_file) if self.current_file else "CICIDS2017"

        return {
            "step": self.current_step,
            "global_row": global_row,
            "features": [round(float(f), 4) for f in feats],
            "label": label,
            "attack_name": attack_name,
            "file_name": file_basename,
            "phase": f"CICIDS2017 Replay: {file_basename} [{attack_name}]",
            "is_ground_truth_drift": bool(label == 1)
        }

    def reset(self, start_offset: Optional[int] = None):
        """Resets the streaming iterator to the initial or given offset."""
        if start_offset is not None:
            self.start_offset = start_offset
        self.current_step = 0
        self.batch_start_offset = self.start_offset
        self.current_batch_row_idx = 0
        if self.is_loaded:
            self._load_batch(self.batch_start_offset)
