"""
Pipeline Configuration Model.

This module provides a single source of truth for pipeline configuration,
replacing the need for multiple config sources. It uses Pydantic for
validation and type safety.

Usage:
    from configs.config_model import PipelineConfig
    
    # Load config from YAML
    config = PipelineConfig.from_yaml()
    
    # Access configuration values
    print(config.data_path)
    print(config.target)
"""

import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import yaml
from pydantic import BaseModel, Field, field_validator

# Monkey patch for PyYAML < 6.0 compatibility with Python 3.10+
# (collections.Hashable, MutableMapping, etc. moved to collections.abc)
import collections
import collections.abc
for attr in ['Hashable', 'MutableMapping', 'Iterable', 'Mapping', 'Sequence', 'Callable']:
    if not hasattr(collections, attr):
        setattr(collections, attr, getattr(collections.abc, attr))


class ValueRanges(BaseModel):
    """
    Defines acceptable value ranges for each feature.
    
    This is used for data validation to ensure sensor readings
    are within physically plausible bounds.
    """
    temperature: Tuple[float, float] = Field(
        default=(-20, 60),
        description="Valid range for temperature in Celsius"
    )
    humidity: Tuple[float, float] = Field(
        default=(0, 100),
        description="Valid range for humidity percentage"
    )
    heat_index: Tuple[float, float] = Field(
        default=(-20, 80),
        description="Valid range for heat index in Celsius"
    )


class PipelineConfig(BaseModel):
    """
    Configuration model for the Temperature Forecasting Pipeline.
    
    This class provides a single source of truth for all pipeline configuration
    settings, with validation and type checking. It can be loaded from a YAML
    file using the from_yaml() classmethod.
    
    Attributes:
        data_path: Path to the input CSV data file (relative to project root)
        target: Target variable name for prediction (e.g., 'temperature')
        exog_features: List of exogenous feature names to use as predictors
        forecast_horizon: Number of time steps ahead to forecast
        lag_steps: List of lag periods to create for time series features
        rolling_windows: List of window sizes for rolling statistics
        test_size: Proportion of data to use for testing (0.0 to 1.0)
        cv_folds: Number of folds for cross-validation
        random_state: Random seed for reproducibility
        optuna_n_trials: Maximum number of Optuna optimization trials
        optuna_timeout: Timeout in seconds for Optuna optimization
        value_ranges: Dictionary of valid value ranges for each feature
    
    Example:
        >>> config = PipelineConfig.from_yaml()
        >>> print(config.forecast_horizon)
        3
    """
    
    # Data configuration
    data_path: str = Field(
        default="data/raw/sensor_logs_suhu.csv",
        description="Path to the input CSV data file"
    )
    
    # Model configuration
    target: str = Field(
        default="temperature",
        description="Target variable name for prediction"
    )
    exog_features: List[str] = Field(
        default=["humidity", "heat_index"],
        description="List of exogenous feature names"
    )
    forecast_horizon: int = Field(
        default=3,
        description="Number of time steps ahead to forecast"
    )
    
    # Feature engineering configuration
    lag_steps: List[int] = Field(
        default=[1, 2, 3, 6, 12],
        description="Lag periods to create for time series features"
    )
    rolling_windows: List[int] = Field(
        default=[3, 6, 12],
        description="Window sizes for rolling statistics"
    )
    
    # Training configuration
    test_size: float = Field(
        default=0.2,
        ge=0.0,
        le=1.0,
        description="Proportion of data to use for testing"
    )
    cv_folds: int = Field(
        default=3,
        ge=1,
        description="Number of folds for cross-validation"
    )
    random_state: int = Field(
        default=42,
        description="Random seed for reproducibility"
    )
    
    # Optuna optimization configuration
    optuna_n_trials: int = Field(
        default=50,
        ge=1,
        description="Maximum number of Optuna optimization trials"
    )
    optuna_timeout: int = Field(
        default=300,
        ge=0,
        description="Timeout in seconds for Optuna optimization"
    )
    
    # Validation configuration
    value_ranges: ValueRanges = Field(
        default=ValueRanges(),
        description="Valid value ranges for each feature"
    )
    
    @field_validator('data_path')
    @classmethod
    def resolve_data_path(cls, v: str) -> str:
        """
        Resolve relative data path to absolute path based on project root.
        
        This validator ensures that the data_path is resolved relative to
        the project root directory (where this config file is located).
        
        Args:
            v: The relative path string from the config
            
        Returns:
            Absolute path to the data file
        """
        # Get the project root directory (parent of configs/)
        current_file = Path(__file__).resolve()
        project_root = current_file.parent.parent
        
        # If path is already absolute, return as-is
        if Path(v).is_absolute():
            return v
        
        # Resolve relative path from project root
        resolved_path = project_root / v
        
        # Return the resolved absolute path
        return str(resolved_path)
    
    @classmethod
    def from_yaml(
        cls,
        config_path: Optional[Union[str, Path]] = None
    ) -> "PipelineConfig":
        """
        Create a PipelineConfig instance from a YAML configuration file.
        
        This classmethod reads configuration from the base_config.yaml file
        and creates a validated PipelineConfig instance. The YAML file should
        follow the structure defined in configs/base_config.yaml.
        
        Args:
            config_path: Optional path to the config file. If not provided,
                        defaults to configs/base_config.yaml relative to
                        the project root.
        
        Returns:
            A PipelineConfig instance with values loaded from the YAML file.
        
        Raises:
            FileNotFoundError: If the config file doesn't exist
            yaml.YAMLError: If the YAML file is malformed
        
        Example:
            >>> config = PipelineConfig.from_yaml()
            >>> print(config.target)
            temperature
        """
        # Determine the config file path
        if config_path is None:
            # Get project root (parent of configs/)
            current_file = Path(__file__).resolve()
            project_root = current_file.parent.parent
            config_path = project_root / "configs" / "base_config.yaml"
        else:
            config_path = Path(config_path)
        
        # Read and parse YAML file
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)
        
        # Flatten nested YAML structure to match PipelineConfig fields
        # The YAML has nested structure: data, model, features, train, optuna
        # We need to extract and flatten these values
        
        config_data = {}
        
        # Data section
        if 'data' in yaml_data:
            if 'data_path' in yaml_data['data']:
                config_data['data_path'] = yaml_data['data']['data_path']
        
        # Model section
        if 'model' in yaml_data:
            if 'target' in yaml_data['model']:
                config_data['target'] = yaml_data['model']['target']
            if 'exog_features' in yaml_data['model']:
                config_data['exog_features'] = yaml_data['model']['exog_features']
            if 'forecast_horizon' in yaml_data['model']:
                config_data['forecast_horizon'] = yaml_data['model']['forecast_horizon']
        
        # Features section
        if 'features' in yaml_data:
            if 'lag_steps' in yaml_data['features']:
                config_data['lag_steps'] = yaml_data['features']['lag_steps']
            if 'rolling_windows' in yaml_data['features']:
                config_data['rolling_windows'] = yaml_data['features']['rolling_windows']
        
        # Train section
        if 'train' in yaml_data:
            if 'test_size' in yaml_data['train']:
                config_data['test_size'] = yaml_data['train']['test_size']
            if 'cv_folds' in yaml_data['train']:
                config_data['cv_folds'] = yaml_data['train']['cv_folds']
            if 'random_state' in yaml_data['train']:
                config_data['random_state'] = yaml_data['train']['random_state']
        
        # Optuna section
        if 'optuna' in yaml_data:
            if 'n_trials' in yaml_data['optuna']:
                config_data['optuna_n_trials'] = yaml_data['optuna']['n_trials']
            if 'timeout' in yaml_data['optuna']:
                config_data['optuna_timeout'] = yaml_data['optuna']['timeout']
        
        # Value ranges section
        if 'value_ranges' in yaml_data:
            config_data['value_ranges'] = yaml_data['value_ranges']
        
        # Create and return the config instance
        return cls(**config_data)
    
    def get_feature_columns(self) -> List[str]:
        """
        Get the list of all feature column names.
        
        Returns:
            List containing the target plus all exogenous features
        """
        return [self.target] + self.exog_features
    
    def to_dict(self) -> Dict:
        """
        Convert the configuration to a dictionary.
        
        Returns:
            Dictionary representation of the configuration
        """
        return self.model_dump()


# Backward compatibility: optionally import a config instance
# Note: This is lazy-loaded to avoid YAML parsing at import time
# Use: from configs import config  or  from configs.config_model import config
def _get_default_config() -> "PipelineConfig":
    """Lazy-load the default config instance."""
    return PipelineConfig.from_yaml()


# For backward compatibility - will be lazy-loaded on first access
class _LazyConfig:
    """Lazy proxy for config to avoid loading at import time."""
    _instance: Optional[PipelineConfig] = None
    
    def __getattr__(self, name: str):
        if self._instance is None:
            self._instance = PipelineConfig.from_yaml()
        return getattr(self._instance, name)
    
    def __iter__(self):
        if self._instance is None:
            self._instance = PipelineConfig.from_yaml()
        return iter(self._instance)
    
    def __repr__(self):
        if self._instance is None:
            self._instance = PipelineConfig.from_yaml()
        return repr(self._instance)


config = _LazyConfig()
