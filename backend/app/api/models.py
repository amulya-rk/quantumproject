"""
Pydantic API Data Schemas for FastAPI Endpoints.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class SimulationConfigRequest(BaseModel):
    dataset_type: Optional[str] = Field(None, description="flask_telemetry, cicids2017, or synthetic")
    file_name: Optional[str] = Field(None, description="Specific CICIDS2017 Parquet/CSV file name")
    speed_ms: Optional[int] = Field(None, description="Step interval in ms")
    drift_threshold: Optional[float] = Field(None, description="Hybrid drift score threshold")
    alpha_weight: Optional[float] = Field(None, description="Classical score weight alpha")
    beta_weight: Optional[float] = Field(None, description="Quantum score weight beta")
    window_size_s: Optional[int] = Field(None, description="Sliding window size in seconds (5, 10, 30, 60)")

class SimulationActionResponse(BaseModel):
    status: str
    message: str
    dataset_type: str
    dataset_mode_label: str
    drift_threshold: float
    current_step: int

class BaselineControlRequest(BaseModel):
    action: str = Field(..., description="start_capture, stop_capture, or reset")
    window_size_s: Optional[int] = Field(10, description="Window size in seconds: 5, 10, 30, 60")

class TrafficSimulateRequest(BaseModel):
    mode: str = Field("normal", description="normal, bruteforce, dos, or errors")
    count: Optional[int] = Field(30, description="Number of requests to generate")

class ExperimentsRequest(BaseModel):
    threshold: Optional[float] = 0.35
    stream_length: Optional[int] = 500
    dataset_type: Optional[str] = Field("synthetic", description="synthetic, cicids2017, or flask_telemetry")
    file_name: Optional[str] = Field(None, description="Specific CICIDS2017 Parquet/CSV file name")

class QiskitValidationRequest(BaseModel):
    sample_shift: Optional[float] = 2.0
