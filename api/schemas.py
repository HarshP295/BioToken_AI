"""Pydantic request/response models for BioToken API."""

from pydantic import BaseModel, Field


class ComputeFeaturesRequest(BaseModel):
    smiles: str
    observed_rt: float


class ComputeFeaturesResponse(BaseModel):
    features: list[float]
    observed_rt: float
    smiles: str


class VerifyRequest(BaseModel):
    features: list[float]
    observed_rt: float


class VerifyResponse(BaseModel):
    genuine: bool
    anomaly_prob: float
    predicted_rt: float
    observed_rt: float
    pct_deviation: float
    result: str


class ProofRequest(BaseModel):
    peaks: list[int] = Field(..., min_length=10, max_length=10)
    threshold: int = 10


class ProofResponse(BaseModel):
    success: bool
    proof: dict | None = None
    public_signals: list[str] | None = None
    error: str | None = None


class HealthResponse(BaseModel):
    status: str
    models_loaded: bool
    rt_predictor_r2: float
    classifier_auc: float
