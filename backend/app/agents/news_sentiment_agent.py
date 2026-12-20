import re
from datetime import datetime, timezone
from typing import Any, Optional

from app.schemas.agents import AnalyzedNewsArticle, NewsSentimentOutput
from app.tools.news_fetcher import get_company_news

POSITIVE_WORDS = {
    "beat", "beats", "surge", "surges", "surged", "growth", "profit", "profits",
    "gain", "gains", "rally", "rallies", "upgrade", "upgraded", "outperform",
    "strong", "record", "win", "wins", "won", "dividend", "buyback", "expansion",
    "partnership", "deal", "deals", "bullish", "boost", "boosts", "rise", "rises",
    "high", "higher", "optimistic", "approval", "approved", "launch",
}

NEGATIVE_WORDS = {
    "miss", "misses", "missed", "slump", "slumps", "fall", "falls", "fell",
    "drop", "drops", "dropped", "loss", "losses", "downgrade", "downgraded",
    "underperform", "weak", "weakness", "decline", "declines", "declined",
    "penalty", "fine", "probe", "investigation", "fraud", "lawsuit", "bearish",
    "cut", "cuts", "layoff", "layoffs", "risk", "risks", "concern", "concerns",
    "plunge", "plunges", "warning", "debt", "default",
}

NEGATIONS = {"not", "no", "never", "without", "despite"}


def _score_text_sentiment(text: str) -> tuple[str, float]:
    """Score financial headline/summary sentiment in [-1.0, 1.0]."""
    tokens = re.findall(r"[a-z]+", text.lower())
    if not tokens:
        return "neutral", 0.0

    pos_hits = 0
    neg_hits = 0

    for idx, token in enumerate(tokens):
        prev_window = tokens[max(0, idx - 2) : idx]
        negated = any(word in NEGATIONS for word in prev_window)

        if token in POSITIVE_WORDS:
            if negated:
                neg_hits += 1
            else:
                pos_hits += 1
        elif token in NEGATIVE_WORDS:
            if negated:
                pos_hits += 1
            else:
                neg_hits += 1

    total_hits = pos_hits + neg_hits
    if total_hits == 0:
        return "neutral", 0.0

    raw_score = (pos_hits - neg_hits) / total_hits
    score = round(max(min(raw_score, 1.0), -1.0), 2)

    if score >= 0.15:
        return "positive", score
    if score <= -0.15:
        return "negative", score
    return "neutral", score


def run_news_sentiment_agent(
    ticker: str,
    market: str = "NSE",
    limit: int = 10,
    news_payload: Optional[dict[str, Any]] = None,
) -> NewsSentimentOutput:
    """Retrieve recent news headlines and classify sentiment across articles."""
    payload = news_payload or get_company_news(ticker=ticker, market=market, limit=limit)
    raw_articles = payload.get("articles", [])

    analyzed: list[AnalyzedNewsArticle] = []
    counts = {"positive": 0, "negative": 0, "neutral": 0}
    scores: list[float] = []

    for article in raw_articles:
        combined_text = f"{article.get('title', '')} {article.get('summary') or ''}"
        label, score = _score_text_sentiment(combined_text)
        counts[label] += 1
        scores.append(score)

        analyzed.append(
            AnalyzedNewsArticle(
                title=article["title"],
                publisher=article.get("publisher") or "Unknown Source",
                url=article.get("url"),
                published_at=article.get("published_at"),
                sentiment=label,
                sentiment_score=score,
            )
        )

    findings: list[str] = []
    limitations: list[str] = []

    if not analyzed:
        overall_sentiment = "no_news"
        avg_score = 0.0
        status = "partial"
        confidence = 0.3
        limitations.append("No recent news articles returned from Yahoo Finance for this ticker.")
        summary = f"No recent news headlines were found for {payload['symbol']}."
    else:
        avg_score = round(sum(scores) / len(scores), 2)
        if avg_score >= 0.15:
            overall_sentiment = "positive"
        elif avg_score <= -0.15:
            overall_sentiment = "negative"
        else:
            overall_sentiment = "neutral"

        status = "completed"
        confidence = round(min(0.45 + len(analyzed) * 0.05, 0.95), 2)
        findings.append(
            f"Analyzed {len(analyzed)} recent headlines: {counts['positive']} positive, "
            f"{counts['negative']} negative, {counts['neutral']} neutral."
        )
        findings.append(f"Top headline: '{analyzed[0].title}' ({analyzed[0].sentiment}).")
        limitations.append("Sentiment classification relies on headline and summary text without full article bodies.")
        summary = (
            f"Overall news sentiment for {payload['symbol']} is {overall_sentiment} "
            f"(score: {avg_score}) across {len(analyzed)} recent articles."
        )

    return NewsSentimentOutput(
        ticker=payload["ticker"],
        symbol=payload["symbol"],
        market=payload["market"],
        status=status,
        confidence_score=confidence,
        summary=summary,
        key_findings=findings,
        limitations=limitations,
        generated_at=datetime.now(timezone.utc).isoformat(),
        overall_sentiment=overall_sentiment,
        sentiment_score=avg_score,
        article_counts=counts,
        analyzed_articles=analyzed,
    )