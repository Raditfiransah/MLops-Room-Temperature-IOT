#!/bin/bash

set -e

# ZenML path - using ml conda environment
ZENML=/home/radit/.conda/envs/ml/bin/zenml

# Initialize ZenML
echo "🚀 Initializing ZenML..."
$ZENML init 2>/dev/null || echo "ℹ️  ZenML already initialized"

# Install integrations
echo "📦 Installing integrations..."
$ZENML integration install mlflow xgboost sklearn -y

# Register MLflow experiment tracker
echo "🔧 Registering MLflow experiment tracker..."
$ZENML experiment-tracker register mlflow_tracker \
    --flavor=mlflow 2>/dev/null || echo "ℹ️  mlflow_tracker already registered"

# Register stack
echo "📐 Registering stack..."
$ZENML stack register temperature_stack \
    -o default \
    -a default \
    -e mlflow_tracker 2>/dev/null || echo "ℹ️  temperature_stack already registered"

# Set the stack
$ZENML stack set temperature_stack

# Success message
echo ""
echo "✅ ZenML stack ready!"
echo "   Run pipeline : python run.py"
echo "   View UI      : zenml up"
