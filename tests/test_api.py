"""Tests for FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)

CAFFEINE_SMILES = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"


def test_health_endpoint_returns_200():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "models_loaded" in data


def test_compute_features_valid_smiles():
    response = client.post(
        "/compute-features",
        json={"smiles": CAFFEINE_SMILES, "observed_rt": 437.1},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["features"]) == 137
    assert data["smiles"] == CAFFEINE_SMILES


def test_compute_features_invalid_smiles_returns_422():
    response = client.post(
        "/compute-features",
        json={"smiles": "not_valid_smiles", "observed_rt": 100.0},
    )
    assert response.status_code == 422


def test_verify_endpoint_returns_no_zk_proof_field():
    features_response = client.post(
        "/compute-features",
        json={"smiles": CAFFEINE_SMILES, "observed_rt": 437.1},
    )
    features = features_response.json()["features"]

    response = client.post(
        "/verify",
        json={"features": features, "observed_rt": 437.1},
    )

    if response.status_code == 503:
        pytest.skip("Models not loaded")

    assert response.status_code == 200
    data = response.json()
    assert "zk_proof" not in data
    assert "genuine" in data
    assert "result" in data
