from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Intent(str, Enum):
    MAX_SPEED = "max_speed"
    BAD_QUALITY = "bad_quality"
    TWILIGHT_POSITION = "twilight_position"
    HARD_BRAKING = "hard_braking"
    M11_ROUTE = "m11_route"
    UNKNOWN = "unknown"


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language query")


class ParsedIntent(BaseModel):
    intent: Intent
    limit: int = Field(default=100, ge=1, le=1000)
    include_points: bool = True


class QueryResponse(BaseModel):
    status: str
    query: str
    intent: Intent
    result: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    status: str = "error"
    query: str
    error: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)