#!/usr/bin/env python3
"""
Entry point to run the ZenML training pipeline.

This script initializes the pipeline configuration and executes the
training pipeline for the Room Temperature IOT prediction project.
"""

import sys
import warnings
from pathlib import Path

# Suppress all warnings for cleaner output
warnings.filterwarnings("ignore")

# Add the ml root to sys.path to ensure imports work correctly
_ML_ROOT = Path(__file__).resolve().parent
if str(_ML_ROOT) not in sys.path:
    sys.path.insert(0, str(_ML_ROOT))

from configs.config_model import PipelineConfig
from pipelines.training_pipeline import training_pipeline


def main():
    """Load configuration and run the training pipeline."""
    config = PipelineConfig.from_yaml()
    training_pipeline(config=config)


if __name__ == "__main__":
    main()
