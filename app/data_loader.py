from pathlib import Path

import pandas as pd

from app.metrics import add_derived_metrics


REQUIRED_COLUMNS = {
    "_id",
    "_bag_id",
    "_timestamp",
    "_topic",
    "_type",
    "header__stamp__sec",
    "header__stamp__nanosec",
    "header__frame_id",
    "nov_header__message_name",
    "nov_header__message_id",
    "nov_header__message_type",
    "nov_header__sequence_number",
    "nov_header__time_status",
    "nov_header__gps_week_number",
    "nov_header__gps_week_milliseconds",
    "nov_header__receiver_status",
    "nov_header__idle_time",
    "latitude",
    "longitude",
    "height",
    "north_velocity",
    "east_velocity",
    "up_velocity",
    "roll",
    "pitch",
    "azimuth",
    "pos_type__type",
}


class DataValidationError(Exception):
    pass


def validate_columns(df: pd.DataFrame) -> None:
    missing_columns = REQUIRED_COLUMNS - set(df.columns)

    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise DataValidationError(f"Missing required columns: {missing}")


def load_navigation_data(data_path: str | Path) -> pd.DataFrame:
    path = Path(data_path)

    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")

    df = pd.read_csv(path)

    validate_columns(df)

    df = add_derived_metrics(df)

    return df