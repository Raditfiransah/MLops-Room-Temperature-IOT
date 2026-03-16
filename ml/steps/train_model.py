"""Step: Train model."""

from typing import Dict

import pandas as pd
from xgboost import XGBRegressor
from zenml import step


@step
def train_final_model(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    best_params: Dict,
) -> XGBRegressor:
    """Train final XGBoost model."""
    print("\n" + "=" * 70)
    print("🚂 STEP: TRAIN MODEL")
    print("=" * 70)

    model = XGBRegressor(**best_params)
    model.fit(
        X_train, y_train,
        eval_set=[(X_train, y_train), (X_test, y_test)],
        verbose=False,
    )
    print(f"✓ Trained with {len(X_train.columns)} features, {len(X_train)} samples")
    return model
