from datetime import datetime, timezone
from typing import Any, Optional

from app.schemas.agents import FundamentalAnalysisOutput
from app.tools.financial_metrics import get_financial_metrics


def run_fundamental_agent(
    ticker: str,
    market: str = "NSE",
    metrics_payload: Optional[dict[str, Any]] = None,
) -> FundamentalAnalysisOutput:
    """Analyze company fundamentals, profitability, growth, and valuation."""
    payload = metrics_payload or get_financial_metrics(ticker=ticker, market=market)
    metrics = payload.get("metrics", {})
    missing = payload.get("missing_metrics", [])

    score = 0
    evaluated_signals = 0
    findings: list[str] = []
    limitations: list[str] = []

    # 1. Revenue Growth Assessment
    rev_growth = metrics.get("revenue_growth_yoy_pct")
    if rev_growth is not None:
        evaluated_signals += 1
        if rev_growth >= 12.0:
            score += 2
            findings.append(f"Strong YoY revenue growth of {rev_growth}%.")
        elif rev_growth >= 4.0:
            score += 1
            findings.append(f"Moderate YoY revenue growth of {rev_growth}%.")
        else:
            score -= 1
            findings.append(f"Sluggish or negative YoY revenue growth ({rev_growth}%).")

    # 2. Earnings Growth Assessment
    earn_growth = metrics.get("earnings_growth_yoy_pct")
    if earn_growth is not None:
        evaluated_signals += 1
        if earn_growth >= 15.0:
            score += 2
            findings.append(f"Healthy YoY net earnings expansion of {earn_growth}%.")
        elif earn_growth >= 0.0:
            score += 1
            findings.append(f"Stable YoY earnings growth of {earn_growth}%.")
        else:
            score -= 1
            findings.append(f"YoY earnings contraction of {earn_growth}%.")

    # 3. Profitability & ROE
    profit_margin = metrics.get("profit_margin_pct")
    if profit_margin is not None:
        evaluated_signals += 1
        if profit_margin >= 15.0:
            score += 2
            findings.append(f"High net profit margin at {profit_margin}%.")
        elif profit_margin >= 6.0:
            score += 1
            findings.append(f"Moderate net profit margin at {profit_margin}%.")
        else:
            score -= 1
            findings.append(f"Thin net profit margin at {profit_margin}%.")

    roe = metrics.get("roe_pct")
    if roe is not None:
        evaluated_signals += 1
        if roe >= 15.0:
            score += 2
            findings.append(f"Strong Return on Equity (ROE) of {roe}%.")
        elif roe >= 8.0:
            score += 1
            findings.append(f"Acceptable ROE of {roe}%.")
        else:
            score -= 1
            findings.append(f"Weak ROE of {roe}%.")

    # 4. Balance Sheet Leverage
    debt_to_equity = metrics.get("debt_to_equity")
    if debt_to_equity is not None:
        evaluated_signals += 1
        # yfinance often reports Debt/Equity as percentage (e.g., 45.0 = 0.45x)
        normalized_de = round(debt_to_equity / 100.0, 2)
        if normalized_de <= 0.5:
            score += 1
            findings.append(f"Conservative leverage with Debt-to-Equity around {round(normalized_de, 2)}x.")
        elif normalized_de > 1.5:
            score -= 2
            findings.append(f"Elevated balance-sheet debt with Debt-to-Equity around {round(normalized_de, 2)}x.")

    # Determine Fundamental Rating
    if evaluated_signals == 0:
        rating = "insufficient_data"
        status = "partial"
    else:
        status = "completed"
        if score >= 5:
            rating = "strong"
        elif score >= 1:
            rating = "moderate"
        else:
            rating = "weak"

    # 5. Valuation View (Trailing P/E & P/B)
    pe = metrics.get("trailing_pe")
    pb = metrics.get("price_to_book")
    if pe is None and pb is None:
        valuation_view = "unknown"
    elif pe is not None:
        if pe < 0:
            valuation_view = "overvalued"
            findings.append("Negative trailing P/E due to net losses.")
        elif pe <= 18.0:
            valuation_view = "undervalued"
            findings.append(f"Attractive valuation with trailing P/E of {pe}x.")
        elif pe <= 35.0:
            valuation_view = "fairly_valued"
            findings.append(f"Reasonable valuation with trailing P/E of {pe}x.")
        else:
            valuation_view = "overvalued"
            findings.append(f"Premium/expensive valuation with trailing P/E of {pe}x.")
    else:
        if pb <= 2.5:
            valuation_view = "undervalued"
        elif pb <= 6.0:
            valuation_view = "fairly_valued"
        else:
            valuation_view = "overvalued"

    if missing:
        limitations.append(f"Unavailable fundamental fields: {', '.join(missing)}.")

    total_possible = max(len(metrics), 1)
    available_count = total_possible - len(missing)
    confidence = round(min(max(available_count / total_possible, 0.2), 1.0), 2)

    company_name = payload.get("company_name") or payload["symbol"]
    summary = (
        f"{company_name} ({payload['symbol']}) exhibits {rating.replace('_', ' ')} fundamentals "
        f"with a {valuation_view.replace('_', ' ')} valuation profile based on {evaluated_signals} core financial signals."
    )

    return FundamentalAnalysisOutput(
        ticker=payload["ticker"],
        symbol=payload["symbol"],
        market=payload["market"],
        status=status,
        confidence_score=confidence,
        summary=summary,
        key_findings=findings,
        limitations=limitations,
        generated_at=datetime.now(timezone.utc).isoformat(),
        fundamental_rating=rating,
        valuation_view=valuation_view,
        metrics_snapshot=metrics,
    )