
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.schemas.stock import (
    StockHistoryResponse,
    StockSearchResponse
)

from app.services.market_data import get_stock_history
from app.services.company_search import search_companies


router = APIRouter(
    prefix="/api/v1/stocks",
    tags=["Stock Market Data"]
)


# Company name and ticker search
@router.get("/search", response_model=StockSearchResponse)
def search_stocks(
    query: str = Query(min_length=1, max_length=100),
    market: Literal["NSE", "BSE"] = "NSE",
    limit: int = Query(default=10, ge=1, le=20)
):
    try:
        return search_companies(
            query=query,
            market=market,
            limit=limit
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )


# Historical stock data
@router.get(
    "/{ticker}/history",
    response_model=StockHistoryResponse
)
def stock_history(
    ticker: str,
    market: str = Query(default="NSE"),
    period: str = Query(default="1y")
):
    try:
        return get_stock_history(
            ticker=ticker,
            market=market,
            period=period
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )
