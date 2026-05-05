from fastapi import FastAPI

app = FastAPI(
    title="Semantic Search Engine for GNSS/INS Data",
    description="REST API for natural language analytics over navigation telemetry data.",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}