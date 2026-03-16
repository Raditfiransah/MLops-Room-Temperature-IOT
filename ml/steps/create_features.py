"""Step: Feature engineering."""

from typing import List, Tuple

import numpy as np
import pandas as pd
from zenml import step

from configs.config_model import PipelineConfig


@step
def create_features(df: pd.DataFrame, config: PipelineConfig) -> Tuple[pd.DataFrame, List[str]]:
    """Create lag, rolling, and time-based features.
    
    Args:
        df: Validated data from previous step.
        config: Pipeline configuration.
    
    Returns:
        Tuple containing:
            - feature_df: DataFrame with engineered features
            - feature_cols: List of feature column names
    """
    print("\n" + "=" * 70)
    print("🛠️  STEP: CREATE FEATURES")
    print("=" * 70)

    feat = df.copy()
    target = config.target

    # Create lag features for target and exog_features
    for lag in config.lag_steps:
        feat[f"{target}_lag{lag}"] = feat[target].shift(lag)
        for col in config.exog_features:
            feat[f"{col}_lag{lag}"] = feat[col].shift(lag)

    # Create rolling statistics (mean, std, min, max)
    for window in config.rolling_windows:
        feat[f"{target}_roll_mean{window}"] = feat[target].shift(1).rolling(window).mean()
        feat[f"{target}_roll_std{window}"] = feat[target].shift(1).rolling(window).std()
        feat[f"{target}_roll_min{window}"] = feat[target].shift(1).rolling(window).min()
        feat[f"{target}_roll_max{window}"] = feat[target].shift(1).rolling(window).max()

    # Create time features: hour, minute, hour_sin, hour_cos, dayofweek
    feat["hour"] = feat.index.hour
    feat["minute"] = feat.index.minute
    feat["hour_sin"] = np.sin(2 * np.pi * feat.index.hour / 24)
    feat["hour_cos"] = np.cos(2 * np.pi * feat.index.hour / 24)
    feat["dayofweek"] = feat.index.dayofweek

    # Shift target by forecast_horizon to create the prediction target
    feat["target"] = feat[target].shift(-config.forecast_horizon)
    
    # Drop NA rows
    feat = feat.dropna()

    # Extract feature column names (excluding original columns and target)
    feature_cols = [
        c for c in feat.columns
        if c not in [target] + config.exog_features + ["target"]
    ]

    print(f"✓ Created {len(feature_cols)} features, rows: {len(feat)}")
    return feat, feature_cols
