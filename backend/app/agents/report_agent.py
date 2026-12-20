from datetime import datetime, timezone
from typing import Optional

from app.schemas.agents import (
    FundamentalAnalysisOutput,
    NewsSentimentOutput,
    RiskAnalysisOutput,
    TechnicalAnalysisOutput,
)
from app.schemas.research import ReportCitation, ReportGenerationOutput


def run_report_agent(
    ticker: str,
    symbol: str,
    market: str,
    fundamental_output: Optional[FundamentalAnalysisOutput] = None,
    technical_output: Optional[TechnicalAnalysisOutput] = None,
    news_output: Optional[NewsSentimentOutput] = None,
    risk_output: Optional[RiskAnalysisOutput] = None,
    extra_limitations: Optional[list[str]] = None,
) -> ReportGenerationOutput:
    """Synthesize specialized agent outputs into a consolidated executive research report."""
    generated_at = datetime.now(timezone.utc).isoformat()
    stance_score = 0
    strengths: list[str] = []
    risks: list[str] = []
    limitations: list[str] = list(extra_limitations or [])
    confidences: list[float] = []

    # 1. Fundamental Synthesis
    if fundamental_output is not None:
        confidences.append(fundamental_output.confidence_score)
        limitations.extend(fundamental_output.limitations)

        if fundamental_output.fundamental_rating == "strong":
            stance_score += 2
            strengths.append("Strong fundamental health backed by profitability and return metrics.")
        elif fundamental_output.fundamental_rating == "moderate":
            stance_score += 1
            strengths.append("Stable fundamental profile with balanced operational metrics.")
        elif fundamental_output.fundamental_rating == "weak":
            stance_score -= 2
            risks.append("Weak fundamental indicators across growth or profitability.")

        if fundamental_output.valuation_view == "undervalued":
            stance_score += 1
            strengths.append("Valuation appears attractive relative to current earnings.")
        elif fundamental_output.valuation_view == "overvalued":
            stance_score -= 1
            risks.append("Valuation multiples appear stretched/overvalued.")
    else:
        limitations.append("Fundamental analysis was unavailable for this report.")

    # 2. Technical Synthesis
    if technical_output is not None:
        confidences.append(technical_output.confidence_score)
        limitations.extend(technical_output.limitations)

        if technical_output.trend_signal == "bullish":
            stance_score += 2
            strengths.append("Bullish price trend across key moving averages and MACD.")
        elif technical_output.trend_signal == "bearish":
            stance_score -= 2
            risks.append("Bearish technical price trend below key moving averages.")

        if technical_output.momentum_state == "overbought":
            stance_score -= 1
            risks.append("RSI indicates overbought momentum, raising near-term pullback risk.")
        elif technical_output.momentum_state == "oversold":
            strengths.append("RSI indicates oversold territory, suggesting potential technical rebound.")
    else:
        limitations.append("Technical analysis was unavailable for this report.")

    # 3. News & Sentiment Synthesis
    if news_output is not None:
        confidences.append(news_output.confidence_score)
        limitations.extend(news_output.limitations)

        if news_output.overall_sentiment == "positive":
            stance_score += 1
            strengths.append("Recent news coverage carries positive market sentiment.")
        elif news_output.overall_sentiment == "negative":
            stance_score -= 1
            risks.append("Recent news headlines reflect negative sentiment.")
    else:
        limitations.append("News sentiment analysis was unavailable for this report.")

    # 4. Risk Synthesis
    if risk_output is not None:
        confidences.append(risk_output.confidence_score)
        limitations.extend(risk_output.limitations)

        if risk_output.overall_risk_level in {"high", "extreme"}:
            stance_score -= 1
            risks.append(
                f"Overall risk profile is {risk_output.overall_risk_level} "
                f"(risk score: {risk_output.risk_score}/100)."
            )
        else:
            strengths.append(
                f"Contained risk profile ({risk_output.overall_risk_level}, "
                f"score: {risk_output.risk_score}/100)."
            )

        for conflict in risk_output.conflicts_detected:
            risks.append(f"Cross-Agent Conflict: {conflict.description}")
    else:
        limitations.append("Risk assessment was unavailable for this report.")

    # Determine Overall Stance
    if stance_score >= 4:
        overall_stance = "bullish"
    elif stance_score >= 2:
        overall_stance = "moderately_bullish"
    elif stance_score <= -4:
        overall_stance = "bearish"
    elif stance_score <= -2:
        overall_stance = "moderately_bearish"
    else:
        overall_stance = "neutral"

    # Build Citations with Source Links & Timestamps
    data_timestamp = (
        fundamental_output.generated_at
        if fundamental_output
        else (technical_output.generated_at if technical_output else generated_at)
    )
    citations: list[ReportCitation] = [
        ReportCitation(
            source_type="market_data",
            title=f"Yahoo Finance Market & Financial Data ({symbol})",
            publisher="Yahoo Finance",
            url=f"https://finance.yahoo.com/quote/{symbol}",
            timestamp=data_timestamp,
        )
    ]

    if news_output and news_output.analyzed_articles:
        for article in news_output.analyzed_articles:
            citations.append(
                ReportCitation(
                    source_type="news_article",
                    title=article.title,
                    publisher=article.publisher or "Financial News",
                    url=article.url or f"https://finance.yahoo.com/quote/{symbol}/news",
                    timestamp=article.published_at or news_output.generated_at,
                )
            )

    unique_limitations = list(dict.fromkeys(limitations))
    avg_confidence = (
        round(sum(confidences) / len(confidences), 2) if confidences else 0.3
    )
    status = "completed" if len(confidences) == 4 else "partial"

    executive_summary = (
        f"Consolidated Multi-Agent Research for {symbol} ({market}) indicates a "
        f"{overall_stance.replace('_', ' ')} outlook (confidence: {int(avg_confidence * 100)}%). "
        f"{fundamental_output.summary if fundamental_output else ''} "
        f"{technical_output.summary if technical_output else ''}"
    ).strip()

    sections = [
        f"# MarketMind Stock Research Report: {symbol}",
        f"**Exchange:** {market} | **Overall Stance:** {overall_stance.replace('_', ' ').title()} | **Confidence:** {int(avg_confidence * 100)}% | **Generated:** {generated_at}",
        "## Executive Summary",
        executive_summary,
    ]

    if fundamental_output:
        sections.extend([
            "## 1. Fundamental Analysis",
            fundamental_output.summary,
            *[f"- {item}" for item in fundamental_output.key_findings],
        ])

    if technical_output:
        sections.extend([
            "## 2. Technical Analysis",
            technical_output.summary,
            *[f"- {item}" for item in technical_output.key_findings],
        ])

    if news_output:
        sections.extend([
            "## 3. News & Market Sentiment",
            news_output.summary,
            *[f"- {item}" for item in news_output.key_findings],
        ])

    if risk_output:
        sections.extend([
            "## 4. Risk & Conflict Assessment",
            risk_output.summary,
            *[f"- {item}" for item in risk_output.key_findings],
        ])

    sections.extend([
        "## 5. Sources, Citations & Timestamps",
        *[
            f"- [{c.title}]({c.url}) — *{c.publisher}* (`{c.timestamp}`)"
            for c in citations
        ],
    ])

    if unique_limitations:
        sections.extend([
            "## Data Limitations & Disclaimers",
            *[f"- {item}" for item in unique_limitations],
            "- *Disclaimer: Generated by MarketMind AI for research and educational purposes only.*",
        ])

    report_markdown = "\n\n".join(sections)

    return ReportGenerationOutput(
        ticker=ticker.strip().upper(),
        symbol=symbol,
        market=market.strip().upper(),
        status=status,
        overall_stance=overall_stance,
        confidence_score=avg_confidence,
        executive_summary=executive_summary,
        report_markdown=report_markdown,
        key_strengths=strengths,
        key_risks=risks,
        citations=citations,
        limitations=unique_limitations,
        generated_at=generated_at,
    )