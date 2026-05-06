import json
from typing import Any

import httpx

from app.config import settings
from app.schemas import Intent, ParsedIntent


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class LLMIntentError(Exception):
    pass


SYSTEM_PROMPT = """
You are an intent classifier for a REST API over GNSS/INS navigation telemetry.

Your task is to map a user's natural language query to exactly one supported intent.

Supported intents:

1. max_speed
Description: maximum horizontal_speed, timestamp and coordinates.
Examples:
- "Какая была максимальная скорость?"
- "максималка"
- "top speed"
- "самая высокая скорость"

2. bad_quality
Description: rows where pos_type__type == 19, percentage of trip.
Examples:
- "Покажи все моменты, когда качество позиционирования было плохим"
- "где были проблемы с gps"
- "где fix терялся"
- "bad GNSS quality"

3. twilight_position
Description: positions between 16:00 and 19:00 Moscow UTC+3.
Examples:
- "Получить положение тягача в сумерках"
- "на закате"
- "вечером"
- "twilight"

4. hard_braking
Description: events where acceleration < -2 m/s^2.
Examples:
- "Найди участки, где тягач резко тормозил"
- "отрицательное ускорение больше 2 м/с2"
- "hard braking"
- "deceleration"

5. m11_route
Description: positions inside bbox latitude 55.5-60.0, longitude 30.0-37.5.
Examples:
- "Когда тягач находился в пределах трассы М11?"
- "по трассе М11"
- "M11 highway"

6. unknown
Description: query does not match any supported scenario.

Rules:
- Return only valid JSON.
- Do not use markdown.
- Do not explain your answer.
- Do not invent new intents.
- If the query is not covered by supported intents, return unknown.

JSON schema:
{
  "intent": "max_speed | bad_quality | twilight_position | hard_braking | m11_route | unknown",
  "limit": 100,
  "include_points": true
}
""".strip()


def _extract_json(content: str) -> dict[str, Any]:
    """
    Parses a JSON object from LLM response.
    The prompt asks for pure JSON, but this function is defensive.
    """
    content = content.strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        start = content.find("{")
        end = content.rfind("}")

        if start == -1 or end == -1 or end <= start:
            raise LLMIntentError("LLM response does not contain JSON object")

        try:
            return json.loads(content[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMIntentError(f"Invalid JSON from LLM: {exc}") from exc


def _validate_intent_payload(payload: dict[str, Any]) -> ParsedIntent:
    intent_value = payload.get("intent", Intent.UNKNOWN.value)

    try:
        intent = Intent(intent_value)
    except ValueError:
        intent = Intent.UNKNOWN

    limit = payload.get("limit", 100)
    include_points = payload.get("include_points", True)

    return ParsedIntent(
        intent=intent,
        limit=limit,
        include_points=include_points,
    )


async def classify_intent_with_llm(query: str) -> ParsedIntent:
    """
    Classifies natural language query into one of supported intents using OpenRouter.
    """
    if not settings.openrouter_api_key:
        raise LLMIntentError("OPENROUTER_API_KEY is not set")

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "GNSS INS Semantic Search Test Assignment",
    }

    body = {
        "model": settings.openrouter_model,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": query,
            },
        ],
        "temperature": 0,
        "max_tokens": 150,
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                OPENROUTER_URL,
                headers=headers,
                json=body,
            )
    except httpx.TimeoutException as exc:
        raise LLMIntentError("OpenRouter request timeout") from exc
    except httpx.HTTPError as exc:
        raise LLMIntentError(f"OpenRouter HTTP error: {exc}") from exc

    if response.status_code == 429:
        raise LLMIntentError("OpenRouter rate limit exceeded")

    if response.status_code >= 400:
        raise LLMIntentError(
            f"OpenRouter returned HTTP {response.status_code}: {response.text[:300]}"
        )

    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
    except Exception as exc:
        raise LLMIntentError("Unexpected OpenRouter response format") from exc

    payload = _extract_json(content)

    return _validate_intent_payload(payload)