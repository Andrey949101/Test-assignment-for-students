import pandas as pd

from app.metrics import add_derived_metrics
from app.query_engine import (
    get_bad_positioning,
    get_hard_braking,
    get_m11_area,
    get_max_speed,
    get_twilight_positions,
)


def make_test_df() -> pd.DataFrame:
    df = pd.DataFrame(
        {
            "_timestamp": [
                1_000_000_000,
                2_000_000_000,
                3_000_000_000,
                4_000_000_000,
            ],
            "north_velocity": [0.0, 10.0, 5.0, 1.0],
            "east_velocity": [0.0, 0.0, 0.0, 0.0],
            "latitude": [59.8, 59.9, 40.0, 59.7],
            "longitude": [30.3, 30.4, 20.0, 30.5],
            "pos_type__type": [56, 19, 56, 19],
        }
    )

    return add_derived_metrics(df)


def test_get_max_speed():
    df = make_test_df()

    result = get_max_speed(df)

    assert result["max_speed"] == 36.0
    assert result["units"] == "km/h"


def test_get_bad_positioning():
    df = make_test_df()

    result = get_bad_positioning(df, limit=100)

    assert result["total_points"] == 2
    assert result["condition"] == "pos_type__type == 19"


def test_get_m11_area():
    df = make_test_df()

    result = get_m11_area(df, limit=100)

    assert result["total_points"] == 3


def test_get_hard_braking():
    df = make_test_df()

    result = get_hard_braking(df, limit=100)

    assert result["total_braking_events"] >= 1
    assert result["max_deceleration"] < -2.0


def test_get_twilight_positions_empty_for_test_data():
    df = make_test_df()

    result = get_twilight_positions(df, limit=100)

    assert result["total_points"] == 0