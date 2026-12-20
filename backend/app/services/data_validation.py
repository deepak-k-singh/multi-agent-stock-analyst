
import pandas as pd
import numpy as np


REQUIRED_COLUMNS = [
    "date",
    "open",
    "high",
    "low",
    "close",
    "volume"
]

NUMERIC_COLUMNS = [
    "open",
    "high",
    "low",
    "close",
    "volume"
]

PRICE_COLUMNS = [
    "open",
    "high",
    "low",
    "close"
]


def validate_stock_data(records: list) -> dict:
    """
    Validate historical stock OHLCV records.

    Checks:
    - Empty data
    - Required columns
    - Missing values
    - Invalid dates
    - Duplicate dates
    - Numeric values
    - Infinite values
    - Positive stock prices
    - Non-negative trading volume
    - OHLC relationships
    """

    errors = []

    # 1. Check empty stock data
    if not records:
        return {
            "valid": False,
            "total_records": 0,
            "valid_records": 0,
            "errors": ["Stock data is empty."]
        }

    # 2. Convert records into DataFrame
    df = pd.DataFrame(records)

    total_records = len(df)

    # 3. Check required columns
    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        return {
            "valid": False,
            "total_records": total_records,
            "valid_records": 0,
            "errors": [
                f"Missing columns: {missing_columns}"
            ]
        }

    # 4. Check missing values
    if df[REQUIRED_COLUMNS].isnull().any().any():
        errors.append("Missing values detected.")

    # 5. Validate dates
    parsed_dates = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    if parsed_dates.isnull().any():
        errors.append("Invalid date values detected.")

    # 6. Check duplicate dates
    if parsed_dates.dropna().duplicated().any():
        errors.append("Duplicate dates detected.")

    # 7. Convert numeric columns
    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # 8. Check invalid numeric values
    if df[NUMERIC_COLUMNS].isnull().any().any():
        errors.append("Invalid numeric values detected.")

    # 9. Check infinite values
    numeric_array = df[NUMERIC_COLUMNS].to_numpy(
        dtype=float
    )

    finite_rows = np.isfinite(numeric_array).all(axis=1)

    if not finite_rows.all():
        errors.append("Infinite numeric values detected.")

    # 10. Validate financial values
    valid_numeric_df = df.loc[finite_rows]

    if not valid_numeric_df.empty:

        # Check positive stock prices
        if (
            valid_numeric_df[PRICE_COLUMNS] <= 0
        ).any().any():
            errors.append("Invalid stock prices detected.")

        # Check negative trading volume
        if (
            valid_numeric_df["volume"] < 0
        ).any():
            errors.append(
                "Negative trading volume detected."
            )

        # Check OHLC relationships
        invalid_ohlc = (
            (valid_numeric_df["high"] < valid_numeric_df["low"]) |
            (valid_numeric_df["high"] < valid_numeric_df["open"]) |
            (valid_numeric_df["high"] < valid_numeric_df["close"]) |
            (valid_numeric_df["low"] > valid_numeric_df["open"]) |
            (valid_numeric_df["low"] > valid_numeric_df["close"])
        )

        if invalid_ohlc.any():
            errors.append(
                "Invalid OHLC relationships detected."
            )

    # 11. Final validation result
    return {
        "valid": len(errors) == 0,
        "total_records": total_records,
        "valid_records": (
            total_records if not errors else 0
        ),
        "errors": errors
    }
