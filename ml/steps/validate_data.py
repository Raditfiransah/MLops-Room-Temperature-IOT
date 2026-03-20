"""Step: Data validation."""

import json
from pathlib import Path

import pandas as pd
import pandera as pa


def validate_data(df, config):
    """Run data quality checks: schema, timestamps, gaps, missing values, ranges, outliers."""
    print("\n" + "=" * 70)
    print("🧪 DATA VALIDATION")
    print("=" * 70)

    # 1. PANDERA FORMAL SCHEMA VALIDATION
    required_cols = [config["target"]] + config.get("exog_features", [])
    value_ranges = config.get("value_ranges", {}) or {}

    schema_cols = {}
    for col in required_cols:
        checks = []
        if col in value_ranges:
            vmin, vmax = value_ranges[col]
            checks.append(pa.Check.in_range(vmin, vmax, error=f"{col} out of range [{vmin}, {vmax}]"))

        schema_cols[col] = pa.Column(
            float,
            checks=checks,
            nullable=False,
            required=True
        )

    # Pandera Schema untuk tipe index dan valuenya
    index_schema = pa.Index(
        pa.DateTime,
        checks=[
            pa.Check(lambda s: s.is_monotonic_increasing, error="Timestamp index is not monotonic increasing."),
            pa.Check(lambda s: not s.has_duplicates, error="Duplicate timestamps found.")
        ],
        required=True
    )

    schema = pa.DataFrameSchema(
        columns=schema_cols,
        index=index_schema,
        strict=False
    )

    try:
        df = schema.validate(df, lazy=True)
        print("✓ Pandera formal schema validation passed.")
    except pa.errors.SchemaErrors as err:
        print("⚠️  PANDERA SCHEMA ERRORS:")
        print(err.failure_cases)
        raise ValueError("Data validation with Pandera failed. See failure cases above.")

    # 2. CUSTOM / WARNING CHECKS
    # (Pengecekan gap 10-menit)
    try:
        inferred_freq = pd.infer_freq(df.index)
    except Exception:
        inferred_freq = None
    if inferred_freq is None or inferred_freq.lower() != "10t":
        print("⚠️  Could not infer 10-minute frequency; potential gaps.")
    
    expected_step = pd.Timedelta(minutes=10)
    gaps = (df.index.to_series().diff().dropna() > expected_step).sum()
    if gaps > 0:
        print(f"⚠️  Detected {gaps} gaps > 10 minutes.")

    # (Deteksi Outlier sekadar warning, tidak gagal jika strict)
    numeric_cols = [c for c in required_cols if pd.api.types.is_numeric_dtype(df[c])]
    if numeric_cols:
        std = df[numeric_cols].std(ddof=0)
        if (std > 0).any():
            z_scores = (df[numeric_cols] - df[numeric_cols].mean()) / std.replace(0, 1e-9)
            outlier_mask = z_scores.abs() > 3
            total_outliers = int(outlier_mask.sum().sum())
            if total_outliers > 0:
                outlier_counts = outlier_mask.sum()
                print(f"⚠️  Potential outliers (|z|>3): {total_outliers}")
                for col in numeric_cols:
                    if outlier_counts[col] > 0:
                        print(f"    - {col}: {int(outlier_counts[col])}")

    print("✓ warnings check finished.")


def validate_feature_consistency(feature_cols, output_dir):
    """Compare current features with metadata (train vs inference consistency)."""
    output_dir = Path(output_dir)
    metadata_path = output_dir / "metadata.json"

    if not metadata_path.exists():
        print("\nℹ️  No metadata.json for feature consistency check.")
        return

    try:
        with open(metadata_path, "r") as f:
            metadata = json.load(f)
    except Exception as e:
        print(f"\n⚠️  Failed to read metadata.json: {e}")
        return

    previous_features = metadata.get("feature_cols", [])
    if not previous_features:
        print("\nℹ️  metadata.json has no feature list.")
        return

    current_set = set(feature_cols)
    previous_set = set(previous_features)
    missing_in_current = sorted(previous_set - current_set)
    new_in_current = sorted(current_set - previous_set)

    print("\n" + "=" * 70)
    print("🔄 TRAIN vs INFERENCE FEATURE CONSISTENCY")
    print("=" * 70)

    if not missing_in_current and not new_in_current:
        print("✓ Features consistent with metadata.json")
        return

    if missing_in_current:
        print(f"⚠️  Features in previous metadata but missing now: {missing_in_current}")
    if new_in_current:
        print(f"⚠️  New features not in previous metadata: {new_in_current}")
