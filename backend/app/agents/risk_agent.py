from datetime import datetime, timezone
from typing import Any, Optional

from app.schemas.agents import (
    ConflictFlag,
    FundamentalAnalysisOutput,
    NewsSentimentOutput,
    RiskAnalysisOutput,
    TechnicalAnalysisOutput,
)
from app.tools.technical_indicators import get_technical_indicators


def run_risk_agent(
    ticker: str,
    market: str = "NSE",
    fundamental_output: Optional[FundamentalAnalysisOutput] = None,
    technical_output: Optional[TechnicalAnalysisOutput] = None,
    news_output: Optional[NewsSentimentOutput] = None,
    indicators_payload: Optional[dict[str, Any]] = None,
) -> RiskAnalysisOutput:
    """Assess volatility, maximum drawdown, leverage risks, and cross-agent conflicts."""
    if technical_output is not None and technical_output.indicators_snapshot:
        ind = technical_output.indicators_snapshot
        symbol = technical_output.symbol
        norm_ticker = technical_output.ticker
        norm_market = technical_output.market
    else:
        payload = indicators_payload or get_technical_indicators(ticker=ticker, market=market)
        ind = payload.get("indicators", {})
        symbol = payload["symbol"]
        norm_ticker = payload["ticker"]
        norm_market = payload["market"]

    volatility = ind.get("annualized_volatility_pct")
    max_drawdown = ind.get("max_drawdown_pct")

    risk_score = 20  # Base market risk
    risk_factors: list[str] = []
    conflicts: list[ConflictFlag] = []
    limitations: list[str] = []

    # 1. Annualized Volatility Scoring
    if volatility is not None:
        if volatility >= 45.0:
            risk_score += 30
            risk_factors.append(f"Very high annualized volatility at {volatility}%.")
        elif volatility >= 30.0:
            risk_score += 20
            risk_factors.append(f"Elevated annualized volatility at {volatility}%.")
        elif volatility >= 20.0:
            risk_score += 10
            risk_factors.append(f"Moderate annualized volatility at {volatility}%.")
        else:
            risk_factors.append(f"Low annualized volatility at {volatility}%.")
    else:
        limitations.append("Annualized volatility unavailable.")

    # 2. Maximum Drawdown Scoring (max_drawdown is negative, e.g., -22.5)
    if max_drawdown is not None:
        abs_dd = abs(max_drawdown)
        if abs_dd >= 35.0:
            risk_score += 30
            risk_factors.append(f"Severe peak-to-trough drawdown of {max_drawdown}%.")
        elif abs_dd >= 20.0:
            risk_score += 20
            risk_factors.append(f"Significant historical drawdown of {max_drawdown}%.")
        elif abs_dd >= 10.0:
            risk_score += 10
            risk_factors.append(f"Moderate historical drawdown of {max_drawdown}%.")
        else:
            risk_factors.append(f"Contained historical drawdown of {max_drawdown}%.")
    else:
        limitations.append("Maximum drawdown unavailable.")

    # 3. Balance Sheet Debt Risk (if Fundamental Agent output provided)
    if fundamental_output is not None:
        de = fundamental_output.metrics_snapshot.get("debt_to_equity")
        if de is not None:
            norm_de = round(de / 100.0, 2)
            if norm_de > 1.5:
                risk_score += 15
                risk_factors.append(f"High leverage risk (Debt-to-Equity: {round(norm_de, 2)}x).")

    # 4. Cross-Agent Conflict Detection
    if fundamental_output is not None and technical_output is not None:
        f_rating = fundamental_output.fundamental_rating
        t_signal = technical_output.trend_signal

        if f_rating == "strong" and t_signal == "bearish":
            risk_score += 10
            conflicts.append(
                ConflictFlag(
                    conflict_type="fundamental_technical_divergence",
                    description="Strong company fundamentals conflict with a bearish technical price trend.",
                    severity="medium",
                )
            )
        elif f_rating == "weak" and t_signal == "bullish":
            risk_score += 15
            conflicts.append(
                ConflictFlag(
                    conflict_type="speculative_rally_risk",
                    description="Bullish price momentum is unsupported by weak underlying fundamentals.",
                    severity="high",
                )
            )

        if (
            fundamental_output.valuation_view == "overvalued"
            and technical_output.momentum_state == "overbought"
        ):
            risk_score += 10
            conflicts.append(
                ConflictFlag(
                    conflict_type="valuation_overextension",
                    description="Stock appears both fundamentally overvalued and technically overbought (RSI >= 70).",
                    severity="high",
                )
            )

    if news_output is not None and technical_output is not None:
        if news_output.overall_sentiment == "negative" and technical_output.trend_signal == "bullish":
            risk_score += 8
            conflicts.append(
                ConflictFlag(
                    conflict_type="sentiment_price_divergence",
                    description="Recent news flow is negative despite an active bullish price trend.",
                    severity="medium",
                )
            )
        elif news_output.overall_sentiment == "positive" and technical_output.trend_signal == "bearish":
            risk_score += 5
            conflicts.append(
                ConflictFlag(
                    conflict_type="positive_news_weak_price",
                    description="Positive news sentiment has not yet reversed the bearish technical trend.",
                    severity="low",
                )
            )

    if fundamental_output is None or technical_output is None or news_output is None:
        limitations.append("Partial cross-agent context: not all upstream agent outputs were supplied.")

    risk_score = min(max(risk_score, 0), 100)

    if risk_score >= 75:
        risk_level = "extreme"
    elif risk_score >= 55:
        risk_level = "high"
    elif risk_score >= 35:
        risk_level = "moderate"
    else:
        risk_level = "low"

    findings = list(risk_factors)
    for conflict in conflicts:
        findings.append(f"Conflict ({conflict.severity}): {conflict.description}")

    confidence = round(
        0.55
        + (0.15 if fundamental_output else 0.0)
        + (0.15 if technical_output else 0.0)
        + (0.10 if news_output else 0.0),
        2,
    )

    summary = (
        f"{symbol} carries a {risk_level} overall risk profile (score: {risk_score}/100) "
        f"with {len(conflicts)} cross-agent conflict(s) detected."
    )

    return RiskAnalysisOutput(
        ticker=norm_ticker,
        symbol=symbol,
        market=norm_market,
        status="completed",
        confidence_score=confidence,
        summary=summary,
        key_findings=findings,
        limitations=limitations,
        generated_at=datetime.now(timezone.utc).isoformat(),
        overall_risk_level=risk_level,
        risk_score=risk_score,
        volatility_pct=volatility,
        max_drawdown_pct=max_drawdown,
        conflicts_detected=conflicts,
        risk_factors=risk_factors,
    )