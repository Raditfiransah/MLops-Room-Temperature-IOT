"""Quick test script for the Temperature Forecast API."""

import json
import urllib.request

BASE_URL = "http://localhost:8000"


def test_health():
    print("=== Testing /health ===")
    req = urllib.request.Request(f"{BASE_URL}/health")
    resp = urllib.request.urlopen(req)
    data = json.loads(resp.read())
    print(json.dumps(data, indent=2))
    assert data["status"] == "healthy"
    print("✓ Health check passed\n")


def test_model_info():
    print("=== Testing /model/info ===")
    req = urllib.request.Request(f"{BASE_URL}/model/info")
    resp = urllib.request.urlopen(req)
    data = json.loads(resp.read())
    print(f"Model run: {data['run_directory']}")
    print(f"Features: {data['feature_count'] if 'feature_count' in data else len(data['feature_columns'])}")
    print(f"Test MAE: {data['metrics']['test_mae']:.4f}")
    print("✓ Model info passed\n")


def test_predict():
    print("=== Testing /predict ===")
    payload = {
        "readings": [
            {"recorded_at": "2026-03-27T17:00:00", "temperature": 28.5, "humidity": 65.0, "heat_index": 30.1},
            {"recorded_at": "2026-03-27T17:10:00", "temperature": 28.6, "humidity": 64.5, "heat_index": 30.2},
            {"recorded_at": "2026-03-27T17:20:00", "temperature": 28.7, "humidity": 64.0, "heat_index": 30.3},
            {"recorded_at": "2026-03-27T17:30:00", "temperature": 28.8, "humidity": 63.5, "heat_index": 30.4},
            {"recorded_at": "2026-03-27T17:40:00", "temperature": 28.9, "humidity": 63.0, "heat_index": 30.5},
            {"recorded_at": "2026-03-27T17:50:00", "temperature": 29.0, "humidity": 62.5, "heat_index": 30.6},
            {"recorded_at": "2026-03-27T18:00:00", "temperature": 29.1, "humidity": 62.0, "heat_index": 30.7},
            {"recorded_at": "2026-03-27T18:10:00", "temperature": 29.0, "humidity": 62.5, "heat_index": 30.6},
            {"recorded_at": "2026-03-27T18:20:00", "temperature": 28.9, "humidity": 63.0, "heat_index": 30.5},
            {"recorded_at": "2026-03-27T18:30:00", "temperature": 28.8, "humidity": 63.5, "heat_index": 30.4},
            {"recorded_at": "2026-03-27T18:40:00", "temperature": 28.7, "humidity": 64.0, "heat_index": 30.3},
            {"recorded_at": "2026-03-27T18:50:00", "temperature": 28.6, "humidity": 64.5, "heat_index": 30.2},
        ]
    }

    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/predict",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    resp = urllib.request.urlopen(req)
    result = json.loads(resp.read())
    print(json.dumps(result, indent=2))
    assert "predicted_temperature" in result
    print(f"\n🌡️ Predicted temperature: {result['predicted_temperature']}°C")
    print(f"⏰ Prediction for: {result['prediction_time']}")
    print("✓ Prediction passed\n")


if __name__ == "__main__":
    test_health()
    test_model_info()
    test_predict()
    print("🎉 All tests passed!")
