
import logging
import re

import yfinance as yf


logger = logging.getLogger(__name__)


MARKET_SUFFIXES = {
    "NSE": ".NS",
    "BSE": ".BO"
}


def _search_quotes(search_query: str) -> list:
    """Fetch stock search results from Yahoo Finance."""

    search = yf.Search(
        search_query,
        max_results=20,
        news_count=0
    )

    return search.quotes or []


def search_companies(
    query: str,
    market: str = "NSE",
    limit: int = 10
) -> dict:
    """
    Search Indian listed companies using Yahoo Finance.

    Supports:
    - NSE and BSE stocks
    - Company names
    - Stock ticker symbols
    - Direct exchange-specific ticker searches
    """

    query = query.strip()
    market = market.strip().upper()

    if not query:
        raise ValueError("Search query cannot be empty.")

    if market not in MARKET_SUFFIXES:
        raise ValueError("Market must be NSE or BSE.")

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if limit < 1 or limit > 20:
        raise ValueError("Limit must be between 1 and 20.")

    suffix = MARKET_SUFFIXES[market]

    # Remove an existing exchange suffix before creating candidates.
    base_query = re.sub(
        r"\.(NS|BO)$",
        "",
        query,
        flags=re.IGNORECASE
    )

    # Prepare multiple search queries to improve matching.
    search_queries = []

    if re.fullmatch(r"[A-Za-z0-9&_-]+", base_query):
        search_queries.append(f"{base_query}{suffix}")

    search_queries.extend([
        query,
        f"{base_query} {market}"
    ])

    results = []
    seen_symbols = set()
    successful_searches = 0

    for search_query in dict.fromkeys(search_queries):

        try:
            quotes = _search_quotes(search_query)
            successful_searches += 1

        except Exception:
            logger.warning(
                "Yahoo search failed for: %s",
                search_query,
                exc_info=True
            )
            continue

        for item in quotes:

            symbol = str(item.get("symbol") or "").upper()

            # Accept only the selected exchange.
            if not symbol.endswith(suffix):
                continue

            # Prevent duplicate stock results.
            if symbol in seen_symbols:
                continue

            # Accept equity stocks only.
            quote_type = str(
                item.get("quoteType") or ""
            ).upper()

            if quote_type and quote_type != "EQUITY":
                continue

            company_name = (
                item.get("longname")
                or item.get("shortname")
                or symbol
            )

            results.append({
                "symbol": symbol,
                "name": company_name,
                "market": market,
                "exchange": item.get("exchange") or market,
                "quote_type": quote_type or "EQUITY"
            })

            seen_symbols.add(symbol)

            if len(results) >= limit:
                break

        if len(results) >= limit:
            break

    # All Yahoo Finance search attempts failed.
    if successful_searches == 0:
        raise RuntimeError(
            "Unable to connect to Yahoo Finance. "
            "Please try again later."
        )

    return {
        "query": query,
        "market": market,
        "data_source": "Yahoo Finance",
        "total_results": len(results),
        "results": results
    }
