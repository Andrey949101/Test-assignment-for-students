from typing import Any

import pandas as pd

from app.schemas import Intent, ParsedIntent


BAD_POSITIONING_TYPE = 19

TWILIGHT_START_HOUR = 16
TWILIGHT_END_HOUR = 19

HARD_BRAKING_THRESHOLD_MS2 = -2.0

M11_LAT_MIN = 55.5
M11_LAT_MAX = 60.0
M11_LON_MIN = 30.0
M11_LON_MAX = 37.5


def format_timestamp(value: Any) -> str:
    return str(value).replace("T", " ")


def row_to_point(row: pd.Series) -> dict[str, Any]:
    pos_type = int(row["pos_type__type"])

    return {
        "timestamp": format_timestamp(row["datetime_moscow"]),
        "latitude": round(float(row["latitude"]), 9),
        "longitude": round(float(row["longitude"]), 9),
        "status": pos_type,
        "pos_type": pos_type,
        "horizontal_speed": round(float(row["horizontal_speed_kmh"]), 3),
        "speed_units": "km/h",
    }

def limited_points(df: pd.DataFrame, limit: int) -> list[dict[str, Any]]:
    return [row_to_point(row) for _, row in df.head(limit).iterrows()]


def get_max_speed(df: pd.DataFrame) -> dict[str, Any]:
    idx = df["horizontal_speed_kmh"].idxmax()
    row = df.loc[idx]

    return {
        "max_speed": round(float(row["horizontal_speed_kmh"]), 3),
        "units": "km/h",
        "timestamp": format_timestamp(row["datetime_moscow"]),
        "latitude": round(float(row["latitude"]), 9),
        "longitude": round(float(row["longitude"]), 9),
    }


def get_bad_positioning(df: pd.DataFrame, limit: int) -> dict[str, Any]:
    filtered = df[df["pos_type__type"] == BAD_POSITIONING_TYPE]

    total_points = int(len(filtered))
    total_rows = max(len(df), 1)

    return {
        "total_points": total_points,
        "returned_points": int(min(total_points, limit)),
        "limit": limit,
        "percentage_of_trip": round(total_points / total_rows * 100, 3),
        "condition": f"pos_type__type == {BAD_POSITIONING_TYPE}",
        "points": limited_points(filtered, limit),
    }


def get_twilight_positions(df: pd.DataFrame, limit: int) -> dict[str, Any]:
    filtered = df[
        (df["hour_moscow"] >= TWILIGHT_START_HOUR)
        & (df["hour_moscow"] < TWILIGHT_END_HOUR)
    ]

    total_points = int(len(filtered))

    return {
        "total_points": total_points,
        "returned_points": int(min(total_points, limit)),
        "limit": limit,
        "time_window": "16:00-19:00 Moscow UTC+3",
        "points": limited_points(filtered, limit),
    }


def get_m11_area(df: pd.DataFrame, limit: int) -> dict[str, Any]:
    filtered = df[
        (df["latitude"].between(M11_LAT_MIN, M11_LAT_MAX))
        & (df["longitude"].between(M11_LON_MIN, M11_LON_MAX))
    ]

    total_points = int(len(filtered))
    total_rows = max(len(df), 1)

    result = {
        "total_points": total_points,
        "returned_points": int(min(total_points, limit)),
        "limit": limit,
        "percentage_of_trip": round(total_points / total_rows * 100, 3),
        "bbox_used": {
            "latitude_min": M11_LAT_MIN,
            "latitude_max": M11_LAT_MAX,
            "longitude_min": M11_LON_MIN,
            "longitude_max": M11_LON_MAX,
        },
        "points": limited_points(filtered, limit),
    }

    if total_points > 0:
        result["first_timestamp"] = format_timestamp(filtered.iloc[0]["datetime_moscow"])
        result["last_timestamp"] = format_timestamp(filtered.iloc[-1]["datetime_moscow"])

    return result


def get_hard_braking(df: pd.DataFrame, limit: int) -> dict[str, Any]:
    braking_points = df[df["acceleration_ms2"] < HARD_BRAKING_THRESHOLD_MS2].copy()

    if braking_points.empty:
        return {
            "total_braking_events": 0,
            "threshold": HARD_BRAKING_THRESHOLD_MS2,
            "units": "m/s^2",
            "max_deceleration": None,
            "avg_deceleration": None,
            "events": [],
        }

    braking_points["previous_index"] = braking_points.index.to_series().shift(1)
    braking_points["is_new_event"] = (
        braking_points["previous_index"].isna()
        | ((braking_points.index.to_series() - braking_points["previous_index"]) > 1)
    )
    braking_points["event_id"] = braking_points["is_new_event"].cumsum()

    events = []

    for _, event_df in braking_points.groupby("event_id"):
        start_row = event_df.iloc[0]
        end_row = event_df.iloc[-1]

        start_idx = int(event_df.index.min())
        end_idx = int(event_df.index.max())

        before_idx = max(start_idx - 1, 0)
        after_idx = min(end_idx + 1, len(df) - 1)

        speed_before = df.iloc[before_idx]["horizontal_speed_kmh"]
        speed_after = df.iloc[after_idx]["horizontal_speed_kmh"]

        events.append(
            {
                "start_timestamp": format_timestamp(start_row["datetime_moscow"]),
                "end_timestamp": format_timestamp(end_row["datetime_moscow"]),
                "latitude": round(float(start_row["latitude"]), 9),
                "longitude": round(float(start_row["longitude"]), 9),
                "min_deceleration": round(float(event_df["acceleration_ms2"].min()), 3),
                "avg_deceleration": round(float(event_df["acceleration_ms2"].mean()), 3),
                "speed_before": round(float(speed_before), 3),
                "speed_after": round(float(speed_after), 3),
                "speed_units": "km/h",
                "points_count": int(len(event_df)),
            }
        )

    return {
        "total_braking_events": len(events),
        "returned_events": min(len(events), limit),
        "limit": limit,
        "threshold": HARD_BRAKING_THRESHOLD_MS2,
        "units": "m/s^2",
        "max_deceleration": round(float(braking_points["acceleration_ms2"].min()), 3),
        "avg_deceleration": round(float(braking_points["acceleration_ms2"].mean()), 3),
        "events": events[:limit],
    }


def execute_query(df: pd.DataFrame, parsed_intent: ParsedIntent) -> dict[str, Any]:
    if parsed_intent.intent == Intent.MAX_SPEED:
        return get_max_speed(df)

    if parsed_intent.intent == Intent.BAD_QUALITY:
        return get_bad_positioning(df, parsed_intent.limit)

    if parsed_intent.intent == Intent.TWILIGHT_POSITION:
        return get_twilight_positions(df, parsed_intent.limit)

    if parsed_intent.intent == Intent.HARD_BRAKING:
        return get_hard_braking(df, parsed_intent.limit)

    if parsed_intent.intent == Intent.M11_ROUTE:
        return get_m11_area(df, parsed_intent.limit)

    return {
        "message": "Не удалось сопоставить запрос с поддерживаемым типом аналитики.",
        "supported_intents": [intent.value for intent in Intent if intent != Intent.UNKNOWN],
    }