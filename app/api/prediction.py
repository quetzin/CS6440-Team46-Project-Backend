from fastapi import APIRouter, HTTPException
import joblib
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple

router = APIRouter()

# -----------------------------------
# Load the saved joblib model bundle
# -----------------------------------
MODEL_PATH = Path(__file__).parent / "linear_models_all_metrics.joblib"

bundle = None
ranges = metrics = models = means = feat_ord = None

if MODEL_PATH.exists():
    bundle = joblib.load(MODEL_PATH)
    ranges   = bundle["ranges"]
    metrics  = bundle["metrics"]
    models   = bundle["models"]
    means    = bundle["df_means"]
    feat_ord = bundle["feature_order_per_target"]

# -------------------------------------------------------
# Helpers to access stored observations
# -------------------------------------------------------
def _safe_import_observations_db():
    try:
        from api.observation import observations_db
        return observations_db
    except Exception:
        return None

def _safe_import_monitored_labs():
    try:
        from api.monitoring import monitored_labs
        return monitored_labs
    except Exception:
        return {}

def _get_effective_date(obs: Dict[str, Any]) -> Optional[datetime]:
    if "effectiveDateTime" in obs and obs["effectiveDateTime"]:
        try:
            return datetime.fromisoformat(obs["effectiveDateTime"])
        except Exception:
            return None

    if "effectivePeriod" in obs and isinstance(obs["effectivePeriod"], dict):
        start = obs["effectivePeriod"].get("start")
        if start:
            try:
                return datetime.fromisoformat(start)
            except Exception:
                return None

    return None

def _get_display_and_value(obs: Dict[str, Any]) -> Tuple[Optional[str], Optional[float]]:
    code = obs.get("code", {})
    display = None

    if isinstance(code, dict):
        codings = code.get("coding") or []
        if codings and isinstance(codings[0], dict):
            display = codings[0].get("display") or codings[0].get("code")

    vq = obs.get("valueQuantity")
    val = None
    if isinstance(vq, dict):
        val = vq.get("value")

    try:
        val = float(val) if val is not None else None
    except Exception:
        val = None

    return display, val

def build_histories_for_patient(patient_id: str) -> Dict[str, List[Dict[str, Any]]]:
    observations_db = _safe_import_observations_db()
    monitored_labs = _safe_import_monitored_labs()

    patient_obs: List[Dict[str, Any]] = []

    # Observations stored as dict: { patient_id: [obs, obs] }
    if isinstance(observations_db, dict):
        patient_obs = observations_db.get(patient_id, []) or []

    # Observations stored as a flat list
    elif isinstance(observations_db, list):
        for o in observations_db:
            try:
                subj = (o.get("subject") or {}).get("reference", "")
                if subj.endswith(f"/{patient_id}"):
                    patient_obs.append(o)
            except Exception:
                continue

    allowed_displays = set(metrics or [])
    monitored_codes = (
        set(monitored_labs.get(patient_id, []))
        if isinstance(monitored_labs, dict)
        else set()
    )

    histories: Dict[str, List[Dict[str, Any]]] = {}

    for obs in patient_obs:
        display, val = _get_display_and_value(obs)
        if display is None or val is None:
            continue

        loinc_code = None
        try:
            codings = (obs.get("code") or {}).get("coding") or []
            if codings and isinstance(codings[0], dict):
                loinc_code = codings[0].get("code")
        except Exception:
            loinc_code = None

        if display not in allowed_displays and (loinc_code not in monitored_codes):
            continue

        dt = _get_effective_date(obs)
        if dt is None:
            continue

        histories.setdefault(display, []).append({
            "date": dt.isoformat(),
            "value": val,
            "loinc": loinc_code
        })

    for k in histories.keys():
        histories[k].sort(key=lambda x: x["date"])

    return histories

# -------------------------------------------------------
# Prediction helpers
# -------------------------------------------------------
def predict_target(target: str, snapshot: dict) -> float:
    if bundle is None:
        raise RuntimeError("Model not loaded")

    model = models[target]
    X = pd.DataFrame([snapshot])

    for col in feat_ord[target]:
        if col not in X.columns:
            X[col] = means[col]

    X = X[feat_ord[target]]
    pred = float(model.predict(X)[0])

    lo, hi = ranges[target]
    return max(lo, min(hi, pred))

def build_snapshot_from_histories(histories: Dict[str, List[Dict[str, Any]]]) -> Dict[str, float]:
    snap: Dict[str, float] = {}

    for m in (metrics or []):
        if m in histories and histories[m]:
            snap[m] = float(histories[m][-1]["value"])
        else:
            snap[m] = float(means.get(m, 0.0))

    return snap

def build_graph_series(
    histories: Dict[str, List[Dict[str, Any]]],
    predicted_points: Dict[str, Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    For each metric, return one list of points:
      - actual data
      - predicted point (diamond on graph)
    """
    series = {}

    for m in (metrics or []):
        pts = []

        for h in histories.get(m, []):
            pts.append({
                "date": h["date"],
                "value": h["value"],
                "type": "actual"
            })

        if m in predicted_points:
            pp = predicted_points[m]
            pts.append({
                "date": pp["date"],
                "value": pp["value"],
                "type": "predicted"
            })

        series[m] = pts

    return series

# -------------------------------------------------------
# Routes
# -------------------------------------------------------

@router.get("/patient/{patient_id}/predict")
def predict_for_patient(patient_id: str):
    if bundle is None:
        raise HTTPException(
            status_code=500,
            detail="Model file not found. Place linear_models_all_metrics.joblib in app/api/"
        )

    histories = build_histories_for_patient(patient_id)
    snapshot = build_snapshot_from_histories(histories)

    predictions = {}
    predicted_points = {}

    for target in metrics:
        features = {k: v for k, v in snapshot.items() if k != target}
        pred_val = predict_target(target, features)

        predictions[target] = pred_val

        # 1-time-step-ahead point
        if target in histories and histories[target]:
            last_dt = datetime.fromisoformat(histories[target][-1]["date"])
        else:
            last_dt = datetime.now()

        pred_dt = last_dt + timedelta(days=1)

        predicted_points[target] = {
            "date": pred_dt.isoformat(),
            "value": pred_val
        }

    graph_series = build_graph_series(histories, predicted_points)

    return {
        "message": "ML predictions from patient history",
        "patient_id": patient_id,
        "histories": histories,
        "predicted_points": predicted_points,
        "graph_series": graph_series,
        "predictions": predictions
    }

@router.get("/predict-demo")
def predict_demo():
    if bundle is None:
        return {
            "error": "Model file not found. Place linear_models_all_metrics.joblib in app/api/"
        }

    snapshot = {m: float(means.get(m, 0.0)) for m in metrics}

    results = {}
    for target in metrics:
        pred = predict_target(target, {k: v for k, v in snapshot.items() if k != target})
        results[target] = pred

    return {
        "message": "Demo ML predictions (mean-only)",
        "predictions": results
    }
