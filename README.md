# BioToken AI Verification Layer

Standalone Python prototype for the AI verification pipeline of BioToken — a biochemical reagent authentication system. This module handles molecular feature extraction, retention time prediction, anomaly classification, and API endpoints for verification. It does **not** include blockchain, frontend, or smart contract code.

## Requirements

- **Python 3.11** (3.12+ may break XGBoost in some environments)
- pip

## Setup

```bash
# Create and activate virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Dataset

Download the METLIN SMRT dataset and place it at `data/SMRT_dataset.csv`:

```bash
# Windows (PowerShell) — use ndownloader subdomain (avoids figshare WAF)
curl.exe -L "https://ndownloader.figshare.com/files/18130628" -o data/SMRT_dataset.csv

# macOS/Linux
curl -L "https://ndownloader.figshare.com/files/18130628" -o data/SMRT_dataset.csv
```

Format: semicolon-delimited CSV with columns `pubchem`, `rt`, `inchi`.

## Notebook Run Order

Run notebooks sequentially after placing the dataset:

1. `notebooks/01_eda.ipynb` — Exploratory analysis, feature extraction → `data/SMRT_features_v2.csv`
2. `notebooks/02_rt_predictor.ipynb` — Train RT predictor → `models/rt_predictor.pkl`, `models/scaler.pkl`
3. `notebooks/03_anomaly_classifier.ipynb` — Train anomaly classifier → `models/anomaly_classifier.pkl`, etc.
4. `notebooks/04_validation.ipynb` — Validate on real experimental literature data

```bash
jupyter notebook notebooks/
```

## Run the API

After training models (notebooks 02 and 03):

```bash
uvicorn api.main:app --reload
```

Endpoints:

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Service health and model metadata |
| POST | `/compute-features` | SMILES → 137 molecular features |
| POST | `/verify` | Features + RT → genuine/anomaly verdict |
| POST | `/generate-proof` | ZK proof generation (requires snarkjs + circuit artifacts) |
| POST | `/webhooks/courier` | Courier event webhook (logs for now) |

API docs: http://127.0.0.1:8000/docs

## Run Tests

```bash
pytest tests/
```

Verifier tests require trained models in `models/` and are skipped automatically if absent.

## Blockchain Integration

The `src/verifier.py` module is the handoff point for the blockchain backend:

```python
from src.verifier import verify_reagent

result = verify_reagent(features_list_137, observed_rt_seconds)

if result["genuine"]:
    # trigger ZK proof generation
    pass
else:
    # block — reagent is anomalous
    pass
```

Convenience wrapper for SMILES input:

```python
from src.verifier import verify_from_smiles

result = verify_from_smiles("CN1C=NC2=C1C(=O)N(C(=O)N2C)C", observed_rt=437.1)
```

## Architecture: AI and ZK Are Decoupled

The `/verify` endpoint intentionally returns **no** `zk_proof` field. It answers only one question: *is this reagent genuine?*

Proof generation is triggered **separately** by the caller — either via `POST /generate-proof` (server-side snarkjs) or client-side (browser snarkjs) after receiving a genuine result. This keeps the AI inference layer independent from the ZK circuit.

## Project Structure

```
biotoken-ai/
├── data/              # Dataset and processed features (gitignored)
├── models/            # Trained .pkl files (gitignored)
├── notebooks/         # EDA, training, validation
├── src/
│   ├── features.py    # RDKit feature computation
│   ├── verifier.py    # Main inference interface
│   └── peaks_extractor.py  # HPLC → ZK circuit input
├── api/
│   ├── main.py        # FastAPI app
│   └── schemas.py     # Pydantic models
└── tests/
```

## Peak Extraction for ZK Circuit

```python
from src.peaks_extractor import extract_peaks, peaks_to_circuit_input

peaks = extract_peaks(chromatogram_signal, time_axis)
circuit_input = peaks_to_circuit_input(peaks, threshold=10)
```

Circuit artifacts expected at `circuits/build/fingerprint.wasm` and `circuits/build/fingerprint_final.zkey`.
