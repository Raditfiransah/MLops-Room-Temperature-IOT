"""
Temperature Forecasting API
============================
REST API for predicting room temperature using the latest trained XGBoost model.
"""

import os
import json
import glob
from datetime import datetime, timedelta

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ──────────────────────────────────────────────────────────────
# Model loading helpers
# ──────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "model")


def _get_latest_run_dir() -> str:
    """Return the path of the most recent model run directory."""
    run_dirs = sorted(glob.glob(os.path.join(MODEL_DIR, "run_*")))
    if not run_dirs:
        raise FileNotFoundError("No model runs found in " + MODEL_DIR)
    return run_dirs[-1]


def _load_artifacts(run_dir: str):
    """Load model, scaler, and metadata from a run directory."""
    model_path = os.path.join(run_dir, "model.pkl")
    scaler_path = os.path.join(run_dir, "scaler.pkl")
    metadata_path = os.path.join(run_dir, "metadata.json")

    model = joblib.load(model_path)
    scaler = joblib.load(scaler_path)
    with open(metadata_path, "r") as f:
        metadata = json.load(f)

    return model, scaler, metadata


# Load artifacts on startup
_run_dir = _get_latest_run_dir()
MODEL, SCALER, METADATA = _load_artifacts(_run_dir)
FEATURE_COLS = METADATA["feature_cols"]
FORECAST_HORIZON = METADATA["forecast_horizon"]
FORECAST_HORIZON_MINUTES = METADATA["forecast_horizon_minutes"]
 
# ──────────────────────────────────────────────────────────────
# FastAPI app
# ──────────────────────────────────────────────────────────────

app = FastAPI(
    title="🌡️ Temperature Forecast API",
    description=(
        "Predict room temperature 30 minutes into the future using an "
        "XGBoost model trained on IoT sensor data."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────────────────────
# Pydantic schemas
# ──────────────────────────────────────────────────────────────


class SensorReading(BaseModel):
    """A single sensor reading with timestamp."""
    recorded_at: datetime = Field(..., description="Timestamp of the reading (ISO 8601)")
    temperature: float = Field(..., description="Temperature in °C")
    humidity: float = Field(..., description="Relative humidity in %")
    heat_index: float = Field(..., description="Heat index in °C")


class PredictRequest(BaseModel):
    """Request body: at least 12 recent sensor readings (10-min intervals)."""
    readings: list[SensorReading] = Field(
        ...,
        min_length=13,
        description=(
            "List of recent sensor readings sorted by time (ascending). "
            "At least 13 readings (10-min intervals) are required to compute "
            "lag-12 and rolling-12 features."
        ),
    )


class PredictResponse(BaseModel):
    """Prediction result."""
    predicted_temperature: float = Field(..., description="Predicted temperature in °C")
    forecast_horizon_minutes: int = Field(..., description="How many minutes ahead the prediction is")
    prediction_time: datetime = Field(..., description="The timestamp this prediction targets")
    model_run: str = Field(..., description="Model run directory name")
    model_metrics: dict = Field(..., description="Test metrics from training")


class HealthResponse(BaseModel):
    status: str
    model_run: str
    trained_at: str
    feature_count: int
    forecast_horizon: int
    forecast_horizon_minutes: int
    test_mae: float
    test_rmse: float


# ──────────────────────────────────────────────────────────────
# Feature engineering (mirrors ml/steps/create_features.py)
# ──────────────────────────────────────────────────────────────

LAG_STEPS = [1, 2, 3, 6, 12]
ROLLING_WINDOWS = [3, 6, 12]
TARGET = "temperature"
EXOG_FEATURES = ["humidity", "heat_index"]


def _build_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Replicate the feature-engineering pipeline for a single prediction.
    Expects a DataFrame indexed by datetime with columns:
    [temperature, humidity, heat_index].
    Returns a single-row DataFrame with the required feature columns.
    """
    feat = df.copy()

    # Lag features
    for lag in LAG_STEPS:
        feat[f"{TARGET}_lag{lag}"] = feat[TARGET].shift(lag)
        for col in EXOG_FEATURES:
            feat[f"{col}_lag{lag}"] = feat[col].shift(lag)

    # Rolling features (shifted by 1 to avoid data leakage)
    for window in ROLLING_WINDOWS:
        feat[f"{TARGET}_roll_mean{window}"] = feat[TARGET].shift(1).rolling(window).mean()
        feat[f"{TARGET}_roll_std{window}"] = feat[TARGET].shift(1).rolling(window).std()
        feat[f"{TARGET}_roll_min{window}"] = feat[TARGET].shift(1).rolling(window).min()
        feat[f"{TARGET}_roll_max{window}"] = feat[TARGET].shift(1).rolling(window).max()

    # Time-based features
    feat["hour"] = feat.index.hour
    feat["minute"] = feat.index.minute
    feat["hour_sin"] = np.sin(2 * np.pi * feat.index.hour / 24)
    feat["hour_cos"] = np.cos(2 * np.pi * feat.index.hour / 24)
    feat["dayofweek"] = feat.index.dayofweek

    # Take only the last row (latest) and required columns
    feat = feat.dropna()
    if feat.empty:
        raise ValueError(
            "Not enough data to compute all features. "
            "Provide at least 12 sensor readings."
        )

    last_row = feat.iloc[[-1]][FEATURE_COLS]
    return last_row


# ──────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────


@app.get("/", tags=["General"])
def root():
    """API root – redirect info."""
    return {
        "message": "🌡️ Temperature Forecast API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthResponse, tags=["General"])
def health():
    """Health-check with model metadata."""
    return HealthResponse(
        status="healthy",
        model_run=os.path.basename(_run_dir),
        trained_at=METADATA["trained_at"],
        feature_count=len(FEATURE_COLS),
        forecast_horizon=FORECAST_HORIZON,
        forecast_horizon_minutes=FORECAST_HORIZON_MINUTES,
        test_mae=METADATA["metrics"]["test_mae"],
        test_rmse=METADATA["metrics"]["test_rmse"],
    )


@app.post("/predict", response_model=PredictResponse, tags=["Prediction"])
def predict(req: PredictRequest):
    """
    Predict room temperature 30 minutes into the future.

    Send at least **12 recent sensor readings** (10-minute intervals)
    with `temperature`, `humidity`, and `heat_index` values.
    """
    try:
        # Build DataFrame from request
        records = [
            {
                "recorded_at": r.recorded_at,
                "temperature": r.temperature,
                "humidity": r.humidity,
                "heat_index": r.heat_index,
            }
            for r in req.readings
        ]
        df = pd.DataFrame(records)
        df["recorded_at"] = pd.to_datetime(df["recorded_at"])
        df = df.set_index("recorded_at").sort_index()

        # Feature engineering
        features = _build_features(df)

        # Scale features
        features_scaled = pd.DataFrame(
            SCALER.transform(features),
            columns=features.columns,
            index=features.index,
        )

        # Predict
        prediction = MODEL.predict(features_scaled)[0]
        prediction = float(round(prediction, 2))

        # The prediction timestamp = last reading + forecast_horizon_minutes
        last_ts = df.index[-1]
        prediction_time = last_ts + timedelta(minutes=FORECAST_HORIZON_MINUTES)

        return PredictResponse(
            predicted_temperature=prediction,
            forecast_horizon_minutes=FORECAST_HORIZON_MINUTES,
            prediction_time=prediction_time,
            model_run=os.path.basename(_run_dir),
            model_metrics=METADATA["metrics"],
        )

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.get("/model/info", tags=["Model"])
def model_info():
    """Return full model metadata including hyperparameters and metrics."""
    return {
        "run_directory": os.path.basename(_run_dir),
        "feature_columns": FEATURE_COLS,
        "forecast_horizon": FORECAST_HORIZON,
        "forecast_horizon_minutes": FORECAST_HORIZON_MINUTES,
        "best_params": METADATA["best_params"],
        "metrics": METADATA["metrics"],
        "trained_at": METADATA["trained_at"],
    }


@app.get("/model/features", tags=["Model"])
def model_features():
    """List of feature columns expected by the model."""
    return {
        "feature_count": len(FEATURE_COLS),
        "features": FEATURE_COLS,
    }
