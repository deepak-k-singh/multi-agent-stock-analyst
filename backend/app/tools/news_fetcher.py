import logging
from datetime import datetime, timezone
from typing import Any, Optional

import yfinance as yf

from app.services.market_data import normalize_ticker

logger = logging.getLogger(__name__)


def _parse_news_item(raw_item: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Normalize yfinance 1.x nested news items or legacy flat news items."""
    if not isinstance(raw_item, dict):
        return None

    # yfinance 1.x nests article fields inside "content"
    content = raw_item.get("content") if isinstance(raw_item.get("content"), dict) else raw_item

    title = (content.get("title") or "").strip()
    if not title:
        return None

    summary = (content.get("summary") or content.get("description") or "").strip()

    # Publisher / Provider extraction
    provider = content.get("provider")
    if isinstance(provider, dict):
        publisher = provider.get("displayName") or "Unknown Source"
    else:
        publisher = content.get("publisher") or "Unknown Source"

    # URL extraction
    canonical_url = content.get("canonicalUrl")
    click_url = content.get("clickThroughUrl")
    if isinstance(canonical_url, dict) and canonical_url.get("url"):
        url = canonical_url["url"]
    elif isinstance(click_url, dict) and click_url.get("url"):
        url = click_url["url"]
    else:
        url = content.get("link") or content.get("url")

    # Published timestamp extraction
    published_at = content.get("pubDate") or content.get("displayTime")
    if not published_at and content.get("providerPublishTime"):
        try:
            ts = int(content["providerPublishTime"])
            published_at = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
        except (TypeError, ValueError):
            published_at = None

    return {
        "title": title,
        "summary": summary or None,
        "publisher": publisher,
        "url": url,
        "published_at": published_at,
    }


def get_company_news(
    ticker: str,
    market: str = "NSE",
    limit: int = 10,
) -> dict[str, Any]:
    """Fetch recent financial news headlines for an Indian stock via Yahoo Finance."""
    symbol = normalize_ticker(ticker, market)

    try:
        stock = yf.Ticker(symbol)
        raw_news = getattr(stock, "news", None) or []

        articles: list[dict[str, Any]] = []
        seen_titles: set[str] = set()

        for item in raw_news:
            parsed = _parse_news_item(item)
            if not parsed:
                continue
            title_key = parsed["title"].lower()
            if title_key in seen_titles:
                continue
            seen_titles.add(title_key)
            articles.append(parsed)
            if len(articles) >= limit:
                break

        return {
            "ticker": ticker.strip().upper(),
            "symbol": symbol,
            "market": market.strip().upper(),
            "data_source": "Yahoo Finance News",
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "total_articles": len(articles),
            "articles": articles,
        }

    except ValueError:
        raise
    except Exception as error:
        logger.exception("News retrieval failed for %s", symbol)
        raise RuntimeError(f"Unable to retrieve news for {symbol}.") from error