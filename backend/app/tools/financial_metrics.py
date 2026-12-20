import logging
import math
from typing import Any, Optional

import pandas as pd
import yfinance as yf

from app.services.market_data import normalize_ticker

logger = logging.getLogger(__name__)


def _clean_number(value: Any, decimals: int = 2) -> Optional[float]:
    """Convert raw numeric value to rounded float, returning None if invalid/NaN."""
    if value is None:
        return None
    try:
        num = float(value)
        if math.isnan(num) or math.isinf(num):
            return None
        return round(num, decimals)
    except (TypeError, ValueError):
        return None


def _to_percentage(value: Any, decimals: int = 2) -> Optional[float]:
    """Convert decimal ratio (e.g., 0.245) to percentage (24.5)."""
    num = _clean_number(value, decimals=6)
    if num is None:
        return None
    return round(num * 100, decimals)


def _extract_latest_two_values(
    statement_df: Optional[pd.DataFrame],
    candidate_labels: list[str],
) -> tuple[Optional[float], Optional[float]]:
    """Extract the two most recent annual values for the first matching row label."""
    if statement_df is None or statement_df.empty:
        return None, None

    # Sort columns descending so newest fiscal year comes first
    sorted_cols = sorted(statement_df.columns, reverse=True)
    df = statement_df[sorted_cols]

    index_lookup = {str(idx).strip().lower(): idx for idx in df.index}

    for label in candidate_labels:
        matched_idx = index_lookup.get(label.lower())
        if matched_idx is not None:
            series = df.loc[matched_idx].dropna()
            latest = _clean_number(series.iloc[0], decimals=2) if len(series) >= 1 else None
            previous = _clean_number(series.iloc[1], decimals=2) if len(series) >= 2 else None
            return latest, previous

    return None, None


def _compute_yoy_growth(
    latest: Optional[float],
    previous: Optional[float],
) -> Optional[float]:
    """Compute YoY percentage growth safely."""
    if latest is None or previous is None or previous == 0:
        return None
    growth = ((latest - previous) / abs(previous)) * 100
    return round(growth, 2)


def get_financial_metrics(ticker: str, market: str = "NSE") -> dict[str, Any]:
    """Retrieve and calculate core fundamental financial metrics for an Indian stock."""
    symbol = normalize_ticker(ticker, market)

    try:
        stock = yf.Ticker(symbol)
        info = stock.info or {}

        if not info and getattr(stock, "financials", pd.DataFrame()).empty:
            raise ValueError(f"No fundamental data available for {symbol}.")

        financials = getattr(stock, "financials", pd.DataFrame())
        balance_sheet = getattr(stock, "balance_sheet", pd.DataFrame())

        # 1. Revenue & Earnings from annual income statement
        latest_revenue, prev_revenue = _extract_latest_two_values(
            financials,
            ["Total Revenue", "Operating Revenue", "Revenue"],
        )
        latest_net_income, prev_net_income = _extract_latest_two_values(
            financials,
            ["Net Income", "Net Income Common Stockholders"],
        )

        # Fallback to info dict if annual statement rows are unavailable
        if latest_revenue is None:
            latest_revenue = _clean_number(info.get("totalRevenue"))
        if latest_net_income is None:
            latest_net_income = _clean_number(info.get("netIncomeToCommon"))

        revenue_growth_pct = _compute_yoy_growth(latest_revenue, prev_revenue)
        if revenue_growth_pct is None:
            revenue_growth_pct = _to_percentage(info.get("revenueGrowth"))

        earnings_growth_pct = _compute_yoy_growth(latest_net_income, prev_net_income)
        if earnings_growth_pct is None:
            earnings_growth_pct = _to_percentage(info.get("earningsGrowth"))

        # 2. Profitability & Returns
        profit_margin_pct = _to_percentage(info.get("profitMargins"))
        if profit_margin_pct is None and latest_revenue and latest_net_income and latest_revenue != 0:
            profit_margin_pct = round((latest_net_income / latest_revenue) * 100, 2)

        operating_margin_pct = _to_percentage(info.get("operatingMargins"))

        roe_pct = _to_percentage(info.get("returnOnEquity"))
        if roe_pct is None:
            total_equity, _ = _extract_latest_two_values(
                balance_sheet,
                ["Stockholders Equity", "Total Stockholder Equity", "Common Stock Equity"],
            )
            if latest_net_income is not None and total_equity and total_equity != 0:
                roe_pct = round((latest_net_income / total_equity) * 100, 2)

        # 3. Valuation & Leverage Ratios
        trailing_pe = _clean_number(info.get("trailingPE"))
        forward_pe = _clean_number(info.get("forwardPE"))
        price_to_book = _clean_number(info.get("priceToBook"))
        debt_to_equity = _clean_number(info.get("debtToEquity"))
        current_ratio = _clean_number(info.get("currentRatio"))

        metrics = {
            "current_price": _clean_number(info.get("currentPrice") or info.get("regularMarketPrice")),
            "market_cap": _clean_number(info.get("marketCap")),
            "latest_revenue": latest_revenue,
            "previous_revenue": prev_revenue,
            "revenue_growth_yoy_pct": revenue_growth_pct,
            "latest_net_income": latest_net_income,
            "previous_net_income": prev_net_income,
            "earnings_growth_yoy_pct": earnings_growth_pct,
            "profit_margin_pct": profit_margin_pct,
            "operating_margin_pct": operating_margin_pct,
            "trailing_pe": trailing_pe,
            "forward_pe": forward_pe,
            "price_to_book": price_to_book,
            "roe_pct": roe_pct,
            "debt_to_equity": debt_to_equity,
            "current_ratio": current_ratio,
        }

        missing_metrics = [key for key, val in metrics.items() if val is None]

        return {
            "ticker": ticker.strip().upper(),
            "symbol": symbol,
            "market": market.strip().upper(),
            "company_name": info.get("longName") or info.get("shortName") or ticker.strip().upper(),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "currency": info.get("currency", "INR"),
            "data_source": "Yahoo Finance",
            "retrieved_at": pd.Timestamp.now(tz="UTC").isoformat(),
            "metrics": metrics,
            "missing_metrics": missing_metrics,
        }

    except ValueError:
        raise
    except Exception as error:
        logger.exception("Financial metrics retrieval failed for %s", symbol)
        raise RuntimeError(f"Unable to retrieve financial metrics for {symbol}.") from error