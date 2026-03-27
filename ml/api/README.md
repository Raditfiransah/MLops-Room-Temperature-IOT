# Temperature Forecast API

REST API untuk memprediksi suhu ruangan 30 menit ke depan menggunakan model XGBoost yang sudah dilatih.

## Setup

```bash
# Install dependencies
pip install -r ml/api/requirements.txt
```

## Menjalankan API

```bash
# Dari root project
cd ml
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

## Endpoints

| Method | Path              | Deskripsi                                |
|--------|-------------------|------------------------------------------|
| GET    | `/`               | Info dasar API                           |
| GET    | `/health`         | Health check + metadata model            |
| POST   | `/predict`        | Prediksi suhu 30 menit ke depan          |
| GET    | `/model/info`     | Full metadata model (params, metrics)    |
| GET    | `/model/features` | Daftar fitur yang digunakan model        |
| GET    | `/docs`           | Swagger UI (auto-generated)              |

## Contoh Request Prediksi

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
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
      {"recorded_at": "2026-03-27T18:50:00", "temperature": 28.6, "humidity": 64.5, "heat_index": 30.2}
    ]
  }'
```

## Contoh Response

```json
{
  "predicted_temperature": 28.45,
  "forecast_horizon_minutes": 30,
  "prediction_time": "2026-03-27T19:20:00",
  "model_run": "run_20260327_184604",
  "model_metrics": {
    "test_mae": 0.1706,
    "test_rmse": 0.2219,
    "test_mape": 0.604
  }
}
```
