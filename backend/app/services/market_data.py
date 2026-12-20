
import logging

import pandas as pd
import yfinance as yf


logger = logging.getLogger(__name__)


# Supported Indian stock markets
MARKET_SUFFIXES = {
    "NSE": ".NS",
    "BSE": ".BO"
}

# Supported historical periods
ALLOWED_PERIODS = {
    "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "max"
}


def normalize_ticker(ticker: str, market: str) -> str:
    """Prepare an Indian stock ticker for Yahoo Finance."""

    ticker = ticker.strip().upper()
    market = market.strip().upper()

    if market not in MARKET_SUFFIXES:
        raise ValueError("Market must be NSE or BSE.")

    if not ticker:
        raise ValueError("Stock ticker cannot be empty.")

    suffix = MARKET_SUFFIXES[market]

    # Remove an existing Indian market suffix
    if ticker.endswith(".NS") or ticker.endswith(".BO"):
        ticker = ticker.rsplit(".", 1)[0]

    if not ticker or "." in ticker:
        raise ValueError("Invalid Indian stock ticker.")

    return f"{ticker}{suffix}"


def get_stock_history(
    ticker: str,
    market: str = "NSE",
    period: str = "1y"
) -> dict:
    """Retrieve historical OHLCV stock data."""

    if period not in ALLOWED_PERIODS:
        raise ValueError(
            f"Unsupported period. Choose from: {sorted(ALLOWED_PERIODS)}"
        )

    symbol = normalize_ticker(ticker, market)

    try:
        stock = yf.Ticker(symbol)

        history = stock.history(
            period=period,
            interval="1d",
            auto_adjust=False
        )

        if history.empty:
            raise ValueError(
                f"No historical data available for {symbol}."
            )

        required_columns = [
            "Open", "High", "Low", "Close", "Volume"
        ]

        missing_columns = [
            column for column in required_columns
            if column not in history.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing market data columns: {missing_columns}"
            )

        history = history[required_columns].copy()

        # Remove invalid records
        history = history.dropna(subset=required_columns)
        history = history[
            (history["Open"] > 0) &
            (history["High"] > 0) &
            (history["Low"] > 0) &
            (history["Close"] > 0) &
            (history["Volume"] >= 0)
        ]

        # Validate OHLC relationships
        history = history[
            (history["High"] >= history["Low"]) &
            (history["High"] >= history["Open"]) &
            (history["High"] >= history["Close"]) &
            (history["Low"] <= history["Open"]) &
            (history["Low"] <= history["Close"])
        ]

        if history.empty:
            raise ValueError("No valid stock records available.")

        # Convert index dates to JSON-compatible strings
        records = []

        for date, row in history.iterrows():
            records.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "close": round(float(row["Close"]), 2),
                "volume": int(row["Volume"])
            })

        return {
            "ticker": ticker.upper(),
            "symbol": symbol,
            "market": market.upper(),
            "period": period,
            "interval": "1d",
            "data_source": "Yahoo Finance",
            "retrieved_at": pd.Timestamp.now(tz="UTC").isoformat(),
            "total_records": len(records),
            "data": records
        }

    except ValueError:
        raise

    except Exception as error:
        logger.exception("Stock data retrieval failed for %s", symbol)
        raise RuntimeError(
            f"Unable to retrieve stock data for {symbol}."
        ) from error
