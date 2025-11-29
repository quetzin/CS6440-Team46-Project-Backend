from fastapi import APIRouter, Body
import joblib
import pandas as pd
from pathlib import Path

TEST_INPUT = {
    "timeSeries": {
        "Troponin": [
            {"time": "2025-11-25T10:00:00Z", "value": 15},
            {"time": "2024-11-25T10:00:00Z", "value": 10},
            {"time": "2023-11-25T10:00:00Z", "value": 19},
            {"time": "2022-11-25T10:00:00Z", "value": 15},
            {"time": "2021-11-25T10:00:00Z", "value": 12},
        ],
        "Mixed VOS": [
            {"time": "2025-11-25T10:00:00Z", "value": 77},
            {"time": "2024-11-25T10:00:00Z", "value": 67},
            {"time": "2023-11-25T10:00:00Z", "value": 75},
            {"time": "2022-11-25T10:00:00Z", "value": 68},
            {"time": "2021-11-25T10:00:00Z", "value": 70},
        ],
        "Lactate": [
            {"time": "2025-11-25T10:00:00Z", "value": 2.2},
            {"time": "2024-11-25T10:00:00Z", "value": 0.55},
            {"time": "2023-11-25T10:00:00Z", "value": 1.9},
            {"time": "2022-11-25T10:00:00Z", "value": 1.7},
            {"time": "2021-11-25T10:00:00Z", "value": 1.5},
        ],
        "pH": [
            {"time": "2025-11-25T10:00:00Z", "value": 7.41},
            {"time": "2024-11-25T10:00:00Z", "value": 7.45},
            {"time": "2023-11-25T10:00:00Z", "value": 7.36},
            {"time": "2022-11-25T10:00:00Z", "value": 7.38},
            {"time": "2021-11-25T10:00:00Z", "value": 7.35},
        ],
        "pO2 Arterial": [
            {"time": "2021-11-25T10:00:00Z", "value": 86},
            {"time": "2021-11-25T10:00:00Z", "value": 92},
            {"time": "2021-11-25T10:00:00Z", "value": 75},
            {"time": "2021-11-25T10:00:00Z", "value": 81},
            {"time": "2021-11-25T10:00:00Z", "value": 80},
        ],
        "pCO2 Arterial": [
            {"time": "2025-11-25T10:00:00Z", "value": 30},
            {"time": "2024-11-25T10:00:00Z", "value": 45},
            {"time": "2023-11-25T10:00:00Z", "value": 35},
            {"time": "2022-11-25T10:00:00Z", "value": 37},
            {"time": "2021-11-25T10:00:00Z", "value": 35},
        ],
        "B Natr Peptide": [
            {"time": "2025-11-25T10:00:00Z", "value": 25},
            {"time": "2024-11-25T10:00:00Z", "value": 90},
            {"time": "2023-11-25T10:00:00Z", "value": 80},
            {"time": "2022-11-25T10:00:00Z", "value": 60},
            {"time": "2021-11-25T10:00:00Z", "value": 50},
        ],
        "Predicted": [
            {"time": "2025-09-11T14:30:00Z", "value": 1}
        ]
    }
}

router = APIRouter()

MODEL_PATH = Path("linear_models_all_metrics.joblib")

if MODEL_PATH.exists():
    bundle = joblib.load(MODEL_PATH)
    ranges = bundle["ranges"]
    metrics = bundle["metrics"]
    models = bundle["models"]
    means = bundle["df_means"]
    feat_ord = bundle["feature_order_per_target"]
else:
    bundle = None

DISPLAY_TO_INTERNAL = {
    "Mixed VOS": "Mixed Venous Oxygen Saturation",
    "B Natr Peptide": "B Natriuretic Peptide",
}

def to_internal(name: str) -> str:
    return DISPLAY_TO_INTERNAL.get(name, name)

def predict_target(target: str, snapshot: dict) -> float:
    model = models[target]
    df = pd.DataFrame([snapshot])
    for col in feat_ord[target]:
        if col not in df.columns:
            df[col] = means[col]
    df = df[feat_ord[target]]
    p = float(model.predict(df)[0])
    lo, hi = ranges[target]
    return max(lo, min(hi, p))

def build_snapshot(ts: dict) -> dict:
    snapshot = {}
    for internal_metric in metrics:
        display_key = None
        for k in ts.keys():
            if to_internal(k) == internal_metric:
                display_key = k
                break
        if display_key is not None and ts[display_key]:
            snapshot[internal_metric] = float(ts[display_key][0]["value"])
        else:
            snapshot[internal_metric] = float(means[internal_metric])
    return snapshot

@router.post("/predict-timeseries")
def predict_timeseries(payload: dict = Body(...)):
    if bundle is None:
        return {"error": "Model file not found."}

    ts = payload["timeSeries"]
    snapshot = build_snapshot(ts)

    predictions = {}
    for target in metrics:
        features = {k: v for k, v in snapshot.items() if k != target}
        predictions[target] = predict_target(target, features)

    future_date = "2026-11-25T10:00:00Z"
    new_ts = {}

    for display_key, series in ts.items():
        if display_key == "Predicted":
            new_ts[display_key] = list(series)
            continue

        series_copy = list(series)
        internal_name = to_internal(display_key)

        if internal_name in predictions:
            value_2026 = predictions[internal_name]
        else:
            if series_copy:
                value_2026 = float(series_copy[0]["value"])
            else:
                value_2026 = 0.0

        series_copy.insert(0, {"time": future_date, "value": value_2026})
        new_ts[display_key] = series_copy

    return {"timeSeries": new_ts}

if __name__ == "__main__":
    print("Running local test with hardcoded input...\n")
    result = predict_timeseries(TEST_INPUT)
    print(result)
