"""Tests for src/verifier.py (requires trained models)."""

from pathlib import Path

import pandas as pd
import pytest

from src.verifier import verify_from_smiles, verify_reagent

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MODELS_PRESENT = (
    (MODELS_DIR / "rt_predictor.pkl").exists()
    and (MODELS_DIR / "scaler.pkl").exists()
    and (MODELS_DIR / "anomaly_classifier.pkl").exists()
    and (MODELS_DIR / "scaler_classifier.pkl").exists()
)

CAFFEINE_SMILES = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"


def _metlin_caffeine_rt() -> float:
    """Load caffeine RT from SMRT dataset (structural match; CID 2519 is not in SMRT)."""
    smrt_path = Path(__file__).resolve().parent.parent / "data" / "SMRT_dataset.csv"
    if smrt_path.exists():
        df = pd.read_csv(smrt_path, sep=";")
        row = df[df["pubchem"] == 2519]
        if len(row) == 0:
            row = df[df["inchi"].str.contains("C8H10N4O2", na=False)]
        if len(row):
            return float(row["rt"].iloc[0])
    return 643.8


METLIN_CAFFEINE_RT = _metlin_caffeine_rt()


pytestmark = pytest.mark.skipif(not MODELS_PRESENT, reason="Trained models not present")


def test_verify_reagent_returns_required_keys():
    from src.features import compute_features, features_dict_to_list, smiles_to_mol

    mol = smiles_to_mol(CAFFEINE_SMILES)
    features = features_dict_to_list(compute_features(mol))
    result = verify_reagent(features, METLIN_CAFFEINE_RT)

    required = {
        "predicted_rt",
        "observed_rt",
        "pct_deviation",
        "anomaly_prob",
        "threshold",
        "genuine",
        "result",
    }
    assert required.issubset(result.keys())


def test_caffeine_genuine_at_correct_rt():
    result = verify_from_smiles(CAFFEINE_SMILES, METLIN_CAFFEINE_RT)
    assert result["genuine"] is True
    assert result["result"] == "GENUINE"


def test_large_rt_shift_flagged_as_anomaly():
    result = verify_from_smiles(CAFFEINE_SMILES, METLIN_CAFFEINE_RT * 1.35)
    assert result["genuine"] is False
    assert result["result"] == "ANOMALY"
