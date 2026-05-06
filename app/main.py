from fastapi import FastAPI, HTTPException

from app.config import settings
from app.data_loader import DataValidationError, load_navigation_data
from app.intent_parser import parse_intent
from app.query_engine import execute_query
from app.schemas import ErrorResponse, Intent, QueryRequest, QueryResponse

app = FastAPI(
    title="Semantic Search Engine for GNSS/INS Data",
    description="REST API for natural language analytics over navigation telemetry data.",
    version="0.1.0",
)


@app.on_event("startup")
def startup_event() -> None:
    app.state.df = load_navigation_data(settings.data_path)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.get("/data/summary")
def data_summary() -> dict:
    try:
        df = app.state.df
    except AttributeError:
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


@app.post("/query", response_model=QueryResponse | ErrorResponse)
async def query_navigation_data(request: QueryRequest) -> QueryResponse | ErrorResponse:
    parsed_intent, metadata = await parse_intent(request.query)

    if parsed_intent.intent == Intent.UNKNOWN:
        return ErrorResponse(
            query=request.query,
            error={
                "code": "unsupported_query",
                "message": "Запрос не относится к поддерживаемым сценариям аналитики.",
                "supported_intents": [
                    "max_speed",
                    "bad_quality",
                    "twilight_position",
                    "hard_braking",
                    "m11_route",
                ],
                "examples": [
                    "Какая была максимальная скорость?",
                    "Покажи все моменты, когда качество позиционирования было плохим",
                    "Получить положение тягача в сумерках",
                    "Найди участки, где тягач резко тормозил",
                    "Когда тягач находился в пределах трассы М11?",
                ],
            },
            metadata=metadata,
        )

    result = execute_query(app.state.df, parsed_intent)

    return QueryResponse(
        status="success",
        query=request.query,
        intent=parsed_intent.intent,
        result=result,
        metadata=metadata,
    )