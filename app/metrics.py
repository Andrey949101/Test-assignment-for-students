import numpy as np
import pandas as pd


TIMESTAMP_UNIT = "ns"
MOSCOW_UTC_OFFSET_HOURS = 3


def add_derived_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds derived fields required by the assignment.

    Source data uses Unix timestamp in nanoseconds.
    Time analysis is performed in Moscow time UTC+3.

    Added columns:
    - horizontal_speed_ms
    - horizontal_speed_kmh
    - dt_seconds
    - speed_diff_ms
    - acceleration_ms2
    - datetime_moscow
    - hour_moscow
    """
    result = df.copy()

    result = result.sort_values("_timestamp").reset_index(drop=True)

    result["horizontal_speed_ms"] = np.sqrt(
        result["north_velocity"] ** 2 + result["east_velocity"] ** 2
    )

    result["horizontal_speed_kmh"] = result["horizontal_speed_ms"] * 3.6

    result["dt_seconds"] = result["_timestamp"].diff() / 1_000_000_000
    result["speed_diff_ms"] = result["horizontal_speed_ms"].diff()

    result["acceleration_ms2"] = result["speed_diff_ms"] / result["dt_seconds"]

    result.loc[result["dt_seconds"] <= 0, "acceleration_ms2"] = np.nan
    result.loc[~np.isfinite(result["acceleration_ms2"]), "acceleration_ms2"] = np.nan

    result["datetime_moscow"] = (
        pd.to_datetime(result["_timestamp"], unit=TIMESTAMP_UNIT, utc=True)
        + pd.Timedelta(hours=MOSCOW_UTC_OFFSET_HOURS)
    )

    result["hour_moscow"] = result["datetime_moscow"].dt.hour

    return result