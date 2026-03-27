import json
import urllib.request
import urllib.error

payload = json.dumps({"readings": [
    {"recorded_at": "2026-03-27T15:50:00", "temperature": 28.2, "humidity": 66.0, "heat_index": 29.8},
    {"recorded_at": "2026-03-27T16:00:00", "temperature": 28.3, "humidity": 65.8, "heat_index": 29.9},
    {"recorded_at": "2026-03-27T16:10:00", "temperature": 28.4, "humidity": 65.5, "heat_index": 30.0},
    {"recorded_at": "2026-03-27T16:20:00", "temperature": 28.4, "humidity": 65.3, "heat_index": 30.0},
    {"recorded_at": "2026-03-27T16:30:00", "temperature": 28.5, "humidity": 65.1, "heat_index": 30.1},
    {"recorded_at": "2026-03-27T16:40:00", "temperature": 28.5, "humidity": 65.0, "heat_index": 30.1},
    {"recorded_at": "2026-03-27T16:50:00", "temperature": 28.6, "humidity": 64.8, "heat_index": 30.2},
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
]}).encode()

req = urllib.request.Request("http://localhost:8000/predict", data=payload, headers={"Content-Type": "application/json"})
try:
    resp = urllib.request.urlopen(req)
    result = json.loads(resp.read().decode())
    print(json.dumps(result, indent=2))
    print(f"\nPredicted: {result['predicted_temperature']} C in {result['forecast_horizon_minutes']} min")
except urllib.error.HTTPError as e:
    print(f"Status: {e.code}")
    print(e.read().decode())
