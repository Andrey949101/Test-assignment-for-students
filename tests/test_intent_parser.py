from app.intent_parser import fallback_parse_intent
from app.schemas import Intent


def test_parse_max_speed_query():
    parsed = fallback_parse_intent("какая была максималка?")
    assert parsed.intent == Intent.MAX_SPEED


def test_parse_top_speed_query():
    parsed = fallback_parse_intent("show top speed")
    assert parsed.intent == Intent.MAX_SPEED


def test_parse_bad_quality_query():
    parsed = fallback_parse_intent("где fix терялся?")
    assert parsed.intent == Intent.BAD_QUALITY


def test_parse_gps_problem_query():
    parsed = fallback_parse_intent("где были проблемы с gps?")
    assert parsed.intent == Intent.BAD_QUALITY


def test_parse_twilight_query():
    parsed = fallback_parse_intent("покажи положение на закате")
    assert parsed.intent == Intent.TWILIGHT_POSITION


def test_parse_hard_braking_query():
    parsed = fallback_parse_intent("найди резкие торможения")
    assert parsed.intent == Intent.HARD_BRAKING


def test_parse_m11_query():
    parsed = fallback_parse_intent("когда тягач был на трассе м11?")
    assert parsed.intent == Intent.M11_ROUTE


def test_parse_unknown_query():
    parsed = fallback_parse_intent("посчитай среднюю температуру двигателя")
    assert parsed.intent == Intent.UNKNOWN