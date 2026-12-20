from unittest.mock import MagicMock, patch
import pandas as pd
import pytest

from app.tools.financial_metrics import get_financial_metrics
from app.tools.technical_indicators import compute_technical_indicators_from_df


def _build_sample_ohlcv(prices: list[float]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": pd.date_range("2026-01-01", periods=len(prices), freq="D"),
            "open": [p * 0.99 for p in prices],
            "high": [p * 1.02 for p in prices],
            "low": [p * 0.98 for p in prices],
            "close": prices,
            "volume": [100000] * len(prices),
        }
    )


def test_technical_indicators_uptrend_and_drawdown():
    # 60-day steady uptrend with a known dip
    prices = [100.0 + i for i in range(50)] + [150.0, 120.0, 125.0, 130.0, 135.0, 140.0, 145.0, 148.0, 152.0, 155.0]
    df = _build_sample_ohlcv(prices)

    result = compute_technical_indicators_from_df(df)

    assert result["latest_close"] == 155.0
    assert result["sma_20"] is not None
    assert result["sma_50"] is not None
    assert result["sma_200"] is None  # Only 60 records provided
    assert result["ema_12"] > result["ema_26"]
    assert 0.0 <= result["rsi_14"] <= 100.0
    assert result["macd"]["macd_line"] is not None
    assert result["macd"]["histogram"] is not None
    assert result["annualized_volatility_pct"] > 0
    # Peak was 150.0 before dropping to 120.0 => -20.0% drawdown
    assert result["max_drawdown_pct"] == -20.0


def test_technical_indicators_insufficient_rows_raises():
    df = _build_sample_ohlcv([100.0])
    with pytest.raises(ValueError, match="At least 2 historical records"):
        compute_technical_indicators_from_df(df)


@patch("app.tools.financial_metrics.yf.Ticker")
def test_financial_metrics_calculations_and_fallbacks(mock_ticker_cls):
    mock_ticker = MagicMock()
    mock_ticker.info = {
        "longName": "Tata Consultancy Services Limited",
        "sector": "Technology",
        "industry": "IT Services",
        "currency": "INR",
        "currentPrice": 3950.0,
        "trailingPE": 28.5,
        "priceToBook": 14.2,
        # Intentionally omit returnOnEquity & profitMargins to test statement fallback
    }

    cols = [pd.Timestamp("2026-03-31"), pd.Timestamp("2025-03-31")]
    mock_ticker.financials = pd.DataFrame(
        {
            cols[0]: [250000.0, 50000.0],
            cols[1]: [200000.0, 40000.0],
        },
        index=["Total Revenue", "Net Income"],
    )
    mock_ticker.balance_sheet = pd.DataFrame(
        {
            cols[0]: [100000.0],
            cols[1]: [90000.0],
        },
        index=["Stockholders Equity"],
    )
    mock_ticker_cls.return_value = mock_ticker

    res = get_financial_metrics("TCS", market="NSE")
    m = res["metrics"]

    assert res["symbol"] == "TCS.NS"
    assert m["revenue_growth_yoy_pct"] == 25.0   # (250k - 200k) / 200k = 25%
    assert m["earnings_growth_yoy_pct"] == 25.0  # (50k - 40k) / 40k = 25%
    assert m["profit_margin_pct"] == 20.0        # 50k / 250k = 20%
    assert m["roe_pct"] == 50.0                  # 50k / 100k = 50%
    assert m["trailing_pe"] == 28.5
    assert m["price_to_book"] == 14.2