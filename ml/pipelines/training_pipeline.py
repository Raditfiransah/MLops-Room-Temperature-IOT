"""ZenML training pipeline for end-to-end temperature forecasting."""

from zenml import pipeline
from configs.config_model import PipelineConfig
from steps import (
    load_data,
    validate_data,
    create_features,
    split_and_scale,
    optimize_hyperparameters,
    cross_validate_model,
    train_final_model,
    evaluate_model,
    save_plots,
)


@pipeline
def training_pipeline(config: PipelineConfig) -> None:
    """
    End-to-end temperature forecasting training pipeline.
    
    This pipeline orchestrates the complete ML workflow including:
    - Data loading and validation
    - Feature engineering
    - Data splitting and scaling
    - Hyperparameter optimization
    - Cross-validation
    - Final model training
    - Model evaluation
    - Visualization and plotting
    
    Args:
        config: PipelineConfig containing all configuration parameters
    """
    # Step 1: Load raw data
    raw_df = load_data(config=config)
    
    # Step 2: Validate the loaded data
    validated_df = validate_data(df=raw_df, config=config)
    
    # Step 3: Create features from validated data
    feat, feature_cols = create_features(df=validated_df, config=config)
    
    # Step 4: Split data and apply scaling
    X_train, X_test, y_train, y_test, scaler = split_and_scale(
        feat=feat, feature_cols=feature_cols, config=config
    )
    
    # Step 5: Optimize hyperparameters
    best_params, hpo_metrics = optimize_hyperparameters(
        X_train=X_train, y_train=y_train, config=config
    )
    
    # Step 6: Cross-validate the model
    cv_metrics = cross_validate_model(
        X_train=X_train, y_train=y_train, best_params=best_params, config=config
    )
    
    # Step 7: Train final model
    model = train_final_model(
        X_train=X_train, y_train=y_train, X_test=X_test, y_test=y_test, best_params=best_params
    )
    
    # Step 8: Evaluate the trained model
    metrics, predictions = evaluate_model(model=model, X_test=X_test, y_test=y_test)
    
    # Step 9: Save plots and visualizations
    save_plots(model=model, y_test=y_test, predictions=predictions, feature_cols=feature_cols)
