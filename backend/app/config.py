"""
Configuration parameters for Hybrid Quantum-Classical Concept/Distribution Drift Detection Framework
"""

import os

# Base directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data")
CICIDS2017_DIR = os.path.join(DATA_DIR, "cicids2017")

# Window Management Parameters
DEFAULT_REFERENCE_WINDOW_SIZE = 50
DEFAULT_CURRENT_WINDOW_SIZE = 50
SLIDING_STEP = 1

# Drift Detection Hyperparameters
DEFAULT_DRIFT_THRESHOLD = 0.35

# Quantum Score Weights: D_quantum = 0.6(1 - Fidelity) + 0.4(Trace Distance)
QUANTUM_FIDELITY_WEIGHT = 0.6
QUANTUM_TRACE_DISTANCE_WEIGHT = 0.4

# Hybrid Score Weights: S_hybrid = 0.5(Classical) + 0.5(Quantum)
HYBRID_CLASSICAL_WEIGHT = 0.5
HYBRID_QUANTUM_WEIGHT = 0.5

# Synthetic Data Stream Parameters
SYNTHETIC_PHASE_LENGTH = 100
SYNTHETIC_FEATURE_DIM = 4

# Streaming ML
ONLINE_MODEL_TYPE = "HoeffdingTree"

# CICIDS2017 Replay Parameters
CICIDS2017_BATCH_SIZE = 2000
CICIDS2017_DEFAULT_FILE = "DDoS-Friday-no-metadata.parquet"
CICIDS2017_FEATURES = ["Flow Duration", "Total Fwd Packets", "Packet Length Mean", "Flow Packets/s"]
