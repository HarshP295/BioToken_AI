"""Tests for src/features.py."""

import pytest
from rdkit import Chem

from src.features import ALL_FEATURES, FP_FEATURES, PHYS_FEATURES, compute_features, smiles_to_mol


CAFFEINE_SMILES = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"


def test_compute_features_returns_137_keys():
    mol = Chem.MolFromSmiles(CAFFEINE_SMILES)
    features = compute_features(mol)
    assert len(features) == 137


def test_feature_key_order_matches_all_features_list():
    mol = Chem.MolFromSmiles(CAFFEINE_SMILES)
    features = compute_features(mol)
    assert list(features.keys()) == ALL_FEATURES
    assert len(PHYS_FEATURES) == 9
    assert len(FP_FEATURES) == 128
    assert len(ALL_FEATURES) == 137


def test_caffeine_features_are_correct():
    mol = Chem.MolFromSmiles(CAFFEINE_SMILES)
    features = compute_features(mol)
    assert abs(features["mol_weight"] - 194.19) < 0.1
    assert features["hbd"] == 0
    assert features["logp"] < 0


def test_invalid_smiles_returns_none():
    assert smiles_to_mol("not_a_smiles") is None
    assert smiles_to_mol("") is None
