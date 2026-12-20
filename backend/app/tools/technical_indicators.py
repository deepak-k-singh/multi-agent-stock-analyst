import logging
from typing import Any, Optional

import numpy as np
import pandas as pd

from app.services.market_data import get_stock_history

logger = logging.getLogger(__name__)


def _safe_last(series: pd.Series, decimals: int = 2) -> Optional[float]:
    """Return the last non-null value of a pandas Series rounded to decimals."""
    cleaned = series.dropna()
    if cleaned.empty:
        return None
    val = float(cleaned.iloc[-1])
    if np.isnan(val) or np.isinf(val):
        return None
    return round(val, decimals)


def compute_technical_indicators_from_df(df: pd.DataFrame) -> dict[str, Any]:
    """Compute technical indicators and risk volatility metrics from an OHLCV DataFrame."""
    required_cols = {"open", "high", "low", "close", "volume"}
    normalized_cols = {col.lower(): col for col in df.columns}

    if not required_cols.issubset(set(normalized_cols.keys())):
        raise ValueError(f"DataFrame must contain columns: {sorted(required_cols)}")

    if len(df) < 2:
        raise ValueError("At least 2 historical records are required for technical calculations.")

    close = df[normalized_cols["close"]].astype(float)
    high = df[normalized_cols["high"]].astype(float)
    low = df[normalized_cols["low"]].astype(float)
    volume = df[normalized_cols["volume"]].astype(float)

    latest_close = round(float(close.iloc[-1]), 2)
    previous_close = round(float(close.iloc[-2]), 2)
    daily_change_pct = round(((latest_close - previous_close) / previous_close) * 100, 2)

    # 1. Simple Moving Averages (SMA)
    sma_20 = _safe_last(close.rolling(window=20).mean())
    sma_50 = _safe_last(close.rolling(window=50).mean())
    sma_200 = _safe_last(close.rolling(window=200).mean())

    # 2. Exponential Moving Averages (EMA)
    ema_12 = _safe_last(close.ewm(span=12, adjust=False).mean())
    ema_26 = _safe_last(close.ewm(span=26, adjust=False).mean())
    ema_50 = _safe_last(close.ewm(span=50, adjust=False).mean())

    # 3. RSI (14-period Wilder's smoothing)
    rsi_14: Optional[float] = None
    if len(close) >= 15:
        delta = close.diff()
        gains = delta.clip(lower=0.0)
        losses = (-delta).clip(lower=0.0)

        avg_gain = gains.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        avg_loss = losses.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()

        last_gain = float(avg_gain.iloc[-1])
        last_loss = float(avg_loss.iloc[-1])

        if last_loss == 0.0:
            rsi_14 = 100.0 if last_gain > 0 else 50.0
        else:
            rs = last_gain / last_loss
            rsi_14 = round(100.0 - (100.0 / (1.0 + rs)), 2)

    # 4. MACD (12, 26, 9)
    macd_line: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    if len(close) >= 26:
        ema12_series = close.ewm(span=12, adjust=False).mean()
        ema26_series = close.ewm(span=26, adjust=False).mean()
        macd_series = ema12_series - ema26_series
        signal_series = macd_series.ewm(span=9, adjust=False).mean()
        hist_series = macd_series - signal_series

        macd_line = _safe_last(macd_series, decimals=4)
        macd_signal = _safe_last(signal_series, decimals=4)
        macd_histogram = _safe_last(hist_series, decimals=4)

    # 5. Annualized Historical Volatility (252 trading days)
    log_returns = np.log(close / close.shift(1)).dropna()
    annualized_volatility_pct: Optional[float] = None
    if len(log_returns) >= 2:
        daily_vol = float(log_returns.std(ddof=1))
        annualized_volatility_pct = round(daily_vol * np.sqrt(252) * 100, 2)

    # 6. Maximum Drawdown (%)
    rolling_peak = close.cummax()
    drawdowns = ((close - rolling_peak) / rolling_peak) * 100
    max_drawdown_pct = round(float(drawdowns.min()), 2)

    # 7. Support, Resistance & Volume Context
    recent_window = min(len(df), 20)
    support_20d = round(float(low.tail(recent_window).min()), 2)
    resistance_20d = round(float(high.tail(recent_window).max()), 2)
    avg_volume_20d = int(round(float(volume.tail(recent_window).mean())))

    return {
        "latest_close": latest_close,
        "previous_close": previous_close,
        "daily_change_pct": daily_change_pct,
        "sma_20": sma_20,
        "sma_50": sma_50,
        "sma_200": sma_200,
        "ema_12": ema_12,
        "ema_26": ema_26,
        "ema_50": ema_50,
        "rsi_14": rsi_14,
        "macd": {
            "macd_line": macd_line,
            "signal_line": macd_signal,
            "histogram": macd_histogram,
        },
        "annualized_volatility_pct": annualized_volatility_pct,
        "max_drawdown_pct": max_drawdown_pct,
        "support_20d": support_20d,
        "resistance_20d": resistance_20d,
        "period_high": round(float(high.max()), 2),
        "period_low": round(float(low.min()), 2),
        "avg_volume_20d": avg_volume_20d,
    }


def get_technical_indicators(
    ticker: str,
    market: str = "NSE",
    period: str = "1y",
) -> dict[str, Any]:
    """Fetch historical market data and compute technical indicators."""
    history_payload = get_stock_history(ticker=ticker, market=market, period=period)
    df = pd.DataFrame(history_payload["data"])

    indicators = compute_technical_indicators_from_df(df)

    return {
        "ticker": history_payload["ticker"],
        "symbol": history_payload["symbol"],
        "market": history_payload["market"],
        "period": history_payload["period"],
        "total_records": history_payload["total_records"],
        "data_source": history_payload["data_source"],
        "retrieved_at": history_payload["retrieved_at"],
        "indicators": indicators,
    }