import numpy as np
import pandas as pd

from app.metrics import add_derived_metrics


def test_horizontal_speed_is_calculated_correctly():
    df = pd.DataFrame(
        {
            "_timestamp": [1000, 1001],
            "north_velocity": [3.0, 0.0],
            "east_velocity": [4.0, 5.0],
        }
    )

    result = add_derived_metrics(df)

    assert result.loc[0, "horizontal_speed_ms"] == 5.0
    assert result.loc[1, "horizontal_speed_ms"] == 5.0


def test_horizontal_speed_kmh_is_calculated_correctly():
    df = pd.DataFrame(
        {
            "_timestamp": [1000, 1001],
            "north_velocity": [3.0, 0.0],
            "east_velocity": [4.0, 5.0],
        }
    )

    result = add_derived_metrics(df)

    assert result.loc[0, "horizontal_speed_kmh"] == 18.0
    assert result.loc[1, "horizontal_speed_kmh"] == 18.0

def test_acceleration_is_calculated_correctly():
    df = pd.DataFrame(
        {
            "_timestamp": [1_000_000_000, 3_000_000_000],
            "north_velocity": [0.0, 6.0],
            "east_velocity": [0.0, 8.0],
        }
    )

    result = add_derived_metrics(df)

    assert np.isnan(result.loc[0, "acceleration_ms2"])
    assert result.loc[1, "horizontal_speed_ms"] == 10.0
    assert result.loc[1, "acceleration_ms2"] == 5.0


def test_zero_time_delta_produces_nan_acceleration():
    df = pd.DataFrame(
        {
            "_timestamp": [1000, 1000],
            "north_velocity": [0.0, 6.0],
            "east_velocity": [0.0, 8.0],
        }
    )

    result = add_derived_metrics(df)

    assert np.isnan(result.loc[1, "acceleration_ms2"])


def test_moscow_hour_is_utc_plus_3():
    df = pd.DataFrame(
        {
            "_timestamp": [0],
            "north_velocity": [0.0],
            "east_velocity": [0.0],
        }
    )

    result = add_derived_metrics(df)

    assert result.loc[0, "hour_moscow"] == 3