"""FastAPI application for BioToken AI verification layer."""

import json
import subprocess
import tempfile
from pathlib import Path

from fastapi import FastAPI, HTTPException
from rdkit import Chem

from api.schemas import (
    ComputeFeaturesRequest,
    ComputeFeaturesResponse,
    HealthResponse,
    ProofRequest,
    ProofResponse,
    VerifyRequest,
    VerifyResponse,
)
from src.features import ALL_FEATURES, compute_features, features_dict_to_list
from src.verifier import get_classifier_info, models_loaded, verify_reagent

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_CIRCUITS_DIR = _PROJECT_ROOT / "circuits" / "build"

app = FastAPI(
    title="BioToken AI Verification API",
    description="AI verification layer for biochemical reagent authentication",
    version="1.0.0",
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Return service health and model metadata."""
    info = get_classifier_info() or {}
    return HealthResponse(
        status="ok" if models_loaded() else "degraded",
        models_loaded=models_loaded(),
        rt_predictor_r2=float(info.get("rt_predictor_r2", 0.0)),
        classifier_auc=float(info.get("auc", 0.0)),
    )


@app.post("/compute-features", response_model=ComputeFeaturesResponse)
def compute_features_endpoint(request: ComputeFeaturesRequest) -> ComputeFeaturesResponse:
    """Parse SMILES and compute 137 molecular features."""
    mol = Chem.MolFromSmiles(request.smiles.strip())
    if mol is None:
        raise HTTPException(status_code=422, detail="Unable to parse SMILES string")

    features = features_dict_to_list(compute_features(mol))
    return ComputeFeaturesResponse(
        features=features,
        observed_rt=request.observed_rt,
        smiles=request.smiles,
    )


@app.post("/verify", response_model=VerifyResponse)
def verify_endpoint(request: VerifyRequest) -> VerifyResponse:
    """Verify reagent authenticity from pre-computed features."""
    if len(request.features) != len(ALL_FEATURES):
        raise HTTPException(
            status_code=422,
            detail=f"Expected exactly {len(ALL_FEATURES)} features, got {len(request.features)}",
        )

    if not models_loaded():
        raise HTTPException(
            status_code=503,
            detail="Models not loaded. Run training notebooks first.",
        )

    try:
        result = verify_reagent(request.features, request.observed_rt)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return VerifyResponse(
        genuine=result["genuine"],
        anomaly_prob=result["anomaly_prob"],
        predicted_rt=result["predicted_rt"],
        observed_rt=result["observed_rt"],
        pct_deviation=result["pct_deviation"],
        result=result["result"],
    )


@app.post("/generate-proof", response_model=ProofResponse)
def generate_proof(request: ProofRequest) -> ProofResponse:
    """Generate Groth16 ZK proof via snarkjs CLI."""
    wasm_path = _CIRCUITS_DIR / "fingerprint.wasm"
    zkey_path = _CIRCUITS_DIR / "fingerprint_final.zkey"

    if not wasm_path.exists() or not zkey_path.exists():
        return ProofResponse(
            success=False,
            error="Circuit artifacts not found. Run circuit setup first.",
        )

    circuit_input = {
        "peaks": [str(p) for p in request.peaks],
        "threshold": str(request.threshold),
    }

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            input_path = tmp / "input.json"
            witness_path = tmp / "witness.wtns"
            proof_path = tmp / "proof.json"
            public_path = tmp / "public.json"

            input_path.write_text(json.dumps(circuit_input), encoding="utf-8")

            subprocess.run(
                ["snarkjs", "wtns", "calculate", str(wasm_path), str(input_path), str(witness_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    "snarkjs",
                    "groth16",
                    "prove",
                    str(zkey_path),
                    str(witness_path),
                    str(proof_path),
                    str(public_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            proof = json.loads(proof_path.read_text(encoding="utf-8"))
            public_signals = json.loads(public_path.read_text(encoding="utf-8"))

        return ProofResponse(success=True, proof=proof, public_signals=public_signals)
    except FileNotFoundError:
        return ProofResponse(success=False, error="snarkjs CLI not found in PATH")
    except subprocess.CalledProcessError as exc:
        return ProofResponse(success=False, error=exc.stderr or str(exc))


@app.post("/webhooks/courier")
def courier_webhook(payload: dict) -> dict:
    """Log courier webhook events (on-chain state transitions in production)."""
    event_type = payload.get("event_type", "unknown")
    token_id = payload.get("token_id", "unknown")
    print(f"[courier webhook] event_type={event_type}, token_id={token_id}")
    return {"status": "received", "event_type": event_type}
