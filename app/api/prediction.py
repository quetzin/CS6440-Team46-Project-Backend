from fastapi import APIRouter
import joblib
import pandas as pd
import numpy as np
from pathlib import Path

router = APIRouter()

# -----------------------------------
# Load the saved joblib model bundle
# (Assumes the file is in the same directory or adjust the path)
# -----------------------------------
MODEL_PATH = Path("linear_models_all_metrics.joblib")

if MODEL_PATH.exists():
    bundle = joblib.load(MODEL_PATH)
    ranges   = bundle["ranges"]
    metrics  = bundle["metrics"]
    models   = bundle["models"]
    means    = bundle["df_means"]
    feat_ord = bundle["feature_order_per_target"]
else:
    bundle = None

# -------------------------------------------------------
# Helper: predict a target metric using feature snapshot
# -------------------------------------------------------
def predict_target(target: str, snapshot: dict):
    model = models[target]
    X = pd.DataFrame([snapshot])

    # fill missing features with mean
    for col in feat_ord[target]:
        if col not in X.columns:
            X[col] = means[col]

    X = X[feat_ord[target]]  # reorder columns
    pred = float(model.predict(X)[0])

    # Clip to normal range
    lo, hi = ranges[target]
    return max(lo, min(hi, pred))

# -------------------------------------------------------
# Hard-coded dummy histories (placeholder; change later)
# -------------------------------------------------------
dummy_histories = {
    "Troponin": [2, 3, 4, 6, 5, 7],
    "Heart rate": [78, 82, 85],
    "Lactate": [1.1, 1.2, 1.3],
    "pH": [7.40, 7.38, 7.39],
    "pO2 Arterial": [92, 95, 93],
    "pCO2 Arterial": [40, 38, 41],
    "Sodium": [140, 138, 141],
    "Potassium": [4.2, 4.0, 4.1],
    "Creatinine": [0.9, 1.0, 0.95],
    "BUN": [15, 16, 14],
}

# ensure all metrics exist
for m in (metrics if bundle else []):
    if m not in dummy_histories:
        dummy_histories[m] = [means[m]] if bundle else [0]

# -------------------------------------------------------
# API ROUTE: /predict-demo
# Returns a JSON dict of predictions for all metrics
# -------------------------------------------------------
@router.get("/predict-demo")
def predict_demo():
    if bundle is None:
        return {"error": "Model file not found. Please place linear_models_all_metrics.joblib"}

    # build snapshot from last value of each metric
    snapshot = {m: float(dummy_histories[m][-1]) for m in metrics}

    # run predictions
    results = {}
    for target in metrics:
        pred = predict_target(target, {k: v for k, v in snapshot.items() if k != target})
        results[target] = pred

    return {
        "message": "Dummy ML predictions",
        "predictions": results
    }
