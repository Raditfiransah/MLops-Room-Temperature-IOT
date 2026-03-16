"""Step: Evaluate model."""

from typing import Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error
from xgboost import XGBRegressor
from zenml import step


@step
def evaluate_model(
    model: XGBRegressor,
    X_test: pd.DataFrame,
    y_test: pd.Series,
) -> Tuple[Dict, np.ndarray]:
    """Calculate test metrics (MAE, RMSE, MAPE)."""
    print("\n" + "=" * 70)
    print("📊 STEP: EVALUATE MODEL")
    print("=" * 70)

    predictions = model.predict(X_test)
    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    denom = np.abs(y_test.values) + 1e-9
    mape = np.mean(np.abs((y_test.values - predictions) / denom)) * 100

    metrics = {"test_mae": float(mae), "test_rmse": float(rmse), "test_mape": float(mape)}
    print(f"✓ MAE: {mae:.4f} °C, RMSE: {rmse:.4f} °C, MAPE: {mape:.2f} %")
    return metrics, predictions
