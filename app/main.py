from fastapi import FastAPI, HTTPException

from app.config import settings
from app.data_loader import DataValidationError, load_navigation_data

app = FastAPI(
    title="Semantic Search Engine for GNSS/INS Data",
    description="REST API for natural language analytics over navigation telemetry data.",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.get("/data/summary")
def data_summary() -> dict:
    try:
        df = load_navigation_data(settings.data_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except DataValidationError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "status": "ok",
        "rows": len(df),
        "columns": len(df.columns),
        "timestamp_min": str(df["datetime_moscow"].min()),
        "timestamp_max": str(df["datetime_moscow"].max()),
        "max_speed_kmh": round(float(df["horizontal_speed_kmh"].max()), 3),
        "min_acceleration_ms2": round(float(df["acceleration_ms2"].min()), 3),
        "max_acceleration_ms2": round(float(df["acceleration_ms2"].max()), 3),
    }