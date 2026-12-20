from datetime import datetime, timezone
from typing import Any, Optional

from app.schemas.agents import TechnicalAnalysisOutput
from app.tools.technical_indicators import get_technical_indicators


def run_technical_agent(
    ticker: str,
    market: str = "NSE",
    period: str = "1y",
    indicators_payload: Optional[dict[str, Any]] = None,
) -> TechnicalAnalysisOutput:
    """Analyze historical price trend, moving averages, RSI, and MACD momentum."""
    payload = indicators_payload or get_technical_indicators(
        ticker=ticker, market=market, period=period
    )
    ind = payload.get("indicators", {})

    latest_close = ind.get("latest_close")
    sma_20 = ind.get("sma_20")
    sma_50 = ind.get("sma_50")
    sma_200 = ind.get("sma_200")
    ema_12 = ind.get("ema_12")
    ema_26 = ind.get("ema_26")
    rsi_14 = ind.get("rsi_14")
    macd_info = ind.get("macd") or {}
    macd_hist = macd_info.get("histogram")

    trend_points = 0
    signals_checked = 0
    findings: list[str] = []
    limitations: list[str] = []

    # 1. Moving Average Alignment
    if latest_close is not None and sma_20 is not None:
        signals_checked += 1
        if latest_close > sma_20:
            trend_points += 1
            findings.append(f"Price ({latest_close}) is trading above 20-day SMA ({sma_20}).")
        else:
            trend_points -= 1
            findings.append(f"Price ({latest_close}) is trading below 20-day SMA ({sma_20}).")

    if latest_close is not None and sma_50 is not None:
        signals_checked += 1
        if latest_close > sma_50:
            trend_points += 1
            findings.append(f"Medium-term support intact above 50-day SMA ({sma_50}).")
        else:
            trend_points -= 1
            findings.append(f"Trading below 50-day SMA ({sma_50}), indicating medium-term weakness.")

    if latest_close is not None and sma_200 is not None:
        signals_checked += 1
        if latest_close > sma_200:
            trend_points += 1
            findings.append(f"Long-term uptrend confirmed above 200-day SMA ({sma_200}).")
        else:
            trend_points -= 1
            findings.append(f"Long-term trend pressured below 200-day SMA ({sma_200}).")
    else:
        limitations.append("200-day SMA unavailable due to fewer than 200 trading sessions in selected period.")

    # 2. EMA Crossover & MACD Histogram
    if ema_12 is not None and ema_26 is not None:
        signals_checked += 1
        if ema_12 > ema_26:
            trend_points += 1
            findings.append(f"Short-term EMA-12 ({ema_12}) is above EMA-26 ({ema_26}).")
        else:
            trend_points -= 1
            findings.append(f"Short-term EMA-12 ({ema_12}) is below EMA-26 ({ema_26}).")

    if macd_hist is not None:
        signals_checked += 1
        if macd_hist > 0:
            trend_points += 1
            findings.append(f"MACD histogram is positive ({macd_hist}), supporting upward momentum.")
        elif macd_hist < 0:
            trend_points -= 1
            findings.append(f"MACD histogram is negative ({macd_hist}), reflecting downward momentum.")

    # Determine Trend Signal
    if signals_checked == 0:
        trend_signal = "insufficient_data"
        status = "partial"
    else:
        status = "completed"
        if trend_points >= 2:
            trend_signal = "bullish"
        elif trend_points <= -2:
            trend_signal = "bearish"
        else:
            trend_signal = "neutral"

    # 3. RSI Momentum State
    if rsi_14 is None:
        momentum_state = "unknown"
        limitations.append("RSI-14 could not be computed due to short historical window.")
    elif rsi_14 >= 70.0:
        momentum_state = "overbought"
        findings.append(f"RSI-14 is at {rsi_14}, signaling overbought conditions.")
    elif rsi_14 <= 30.0:
        momentum_state = "oversold"
        findings.append(f"RSI-14 is at {rsi_14}, signaling oversold conditions.")
    else:
        momentum_state = "neutral"
        findings.append(f"RSI-14 is neutral at {rsi_14}.")

    # Support & Resistance context
    support_20d = ind.get("support_20d")
    resistance_20d = ind.get("resistance_20d")
    if support_20d is not None and resistance_20d is not None:
        findings.append(f"20-day range spans support at {support_20d} and resistance at {resistance_20d}.")

    confidence = round(min(0.4 + (signals_checked * 0.12), 1.0), 2)
    summary = (
        f"{payload['symbol']} displays a {trend_signal} technical setup with {momentum_state} momentum "
        f"(Close: {latest_close}, RSI-14: {rsi_14})."
    )

    return TechnicalAnalysisOutput(
        ticker=payload["ticker"],
        symbol=payload["symbol"],
        market=payload["market"],
        status=status,
        confidence_score=confidence,
        summary=summary,
        key_findings=findings,
        limitations=limitations,
        generated_at=datetime.now(timezone.utc).isoformat(),
        trend_signal=trend_signal,
        momentum_state=momentum_state,
        indicators_snapshot=ind,
    )