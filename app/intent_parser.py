from app.llm_client import LLMIntentError, classify_intent_with_llm
from app.schemas import Intent, ParsedIntent


def build_parsed_intent(intent: Intent) -> ParsedIntent:
    return ParsedIntent(intent=intent)


def fallback_parse_intent(query: str) -> ParsedIntent:
    """
    Rule-based fallback intent parser.

    It is used when LLM is not configured or unavailable.
    The main LLM parser is responsible for mapping natural language
    queries to one of the supported intents.
    """
    normalized = query.lower().strip()

    if any(
        phrase in normalized
        for phrase in [
            "максимальная скорость",
            "максималка",
            "максимум скорости",
            "max speed",
            "top speed",
            "maximum speed",
            "самая высокая скорость",
        ]
    ):
        return build_parsed_intent(Intent.MAX_SPEED)

    if any(
        phrase in normalized
        for phrase in [
            "плохое качество",
            "качество позиционирования",
            "проблемы с gps",
            "fix терялся",
            "фикс терялся",
            "gps",
            "gnss",
            "плохой сигнал",
            "позиционирование было плохим",
            "bad quality",
            "bad positioning",
            "positioning quality",
        ]
    ):
        return build_parsed_intent(Intent.BAD_QUALITY)

    if any(
        phrase in normalized
        for phrase in [
            "сумерки",
            "в сумерках",
            "вечером",
            "на закате",
            "закат",
            "twilight",
            "16:00",
            "19:00",
        ]
    ):
        return build_parsed_intent(Intent.TWILIGHT_POSITION)

    if any(
        phrase in normalized
        for phrase in [
            "резко тормозил",
            "тормозил",
            "торможение",
            "торможения",
            "отрицательное ускорение",
            "braking",
            "hard braking",
            "deceleration",
        ]
    ):
        return build_parsed_intent(Intent.HARD_BRAKING)

    if any(
        phrase in normalized
        for phrase in [
            "м11",
            "m11",
            "трасса",
            "трассы м11",
            "пределах трассы",
            "по трассе м11",
            "route m11",
            "highway m11",
        ]
    ):
        return build_parsed_intent(Intent.M11_ROUTE)

    return build_parsed_intent(Intent.UNKNOWN)


async def parse_intent(query: str) -> tuple[ParsedIntent, dict]:
    """
    Main intent parsing function.

    First tries OpenRouter LLM.
    Falls back to rule-based parser on any LLM failure.
    """
    try:
        parsed = await classify_intent_with_llm(query)

        return parsed, {
            "llm_used": True,
            "fallback_used": False,
            "parser": "openrouter",
        }

    except LLMIntentError as exc:
        parsed = fallback_parse_intent(query)

        return parsed, {
            "llm_used": False,
            "fallback_used": True,
            "parser": "rule_based_fallback",
            "fallback_reason": str(exc),
        }