
from typing import Literal
from pydantic import BaseModel, Field


class StockHistoryRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=30)
    market: Literal["NSE", "BSE"] = "NSE"
    period: Literal["1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "max"] = "1y"


class StockOHLCV(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int


class StockHistoryResponse(BaseModel):
    ticker: str
    symbol: str
    market: str
    period: str
    interval: str
    data_source: str
    retrieved_at: str
    total_records: int
    data: list[StockOHLCV]


class StockSearchItem(BaseModel):
    symbol: str
    name: str
    market: str
    exchange: str
    quote_type: str


class StockSearchResponse(BaseModel):
    query: str
    market: str
    data_source: str
    total_results: int
    results: list[StockSearchItem]

