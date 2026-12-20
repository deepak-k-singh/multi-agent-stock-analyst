from fastapi import APIRouter, HTTPException, Query

from app.agents import (
    run_fundamental_agent,
    run_news_sentiment_agent,
    run_risk_agent,
    run_technical_agent,
)
from app.schemas.agents import (
    FundamentalAnalysisOutput,
    NewsSentimentOutput,
    RiskAnalysisOutput,
    TechnicalAnalysisOutput,
)

router = APIRouter(
    prefix="/api/v1/agents",
    tags=["AI Research Agents"],
)


@router.get("/{ticker}/fundamental", response_model=FundamentalAnalysisOutput)
def analyze_fundamentals(
    ticker: str,
    market: str = Query(default="NSE"),
):
    try:
        return run_fundamental_agent(ticker=ticker, market=market)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error))


@router.get("/{ticker}/technical", response_model=TechnicalAnalysisOutput)
def analyze_technicals(
    ticker: str,
    market: str = Query(default="NSE"),
    period: str = Query(default="1y"),
):
    try:
        return run_technical_agent(ticker=ticker, market=market, period=period)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error))


@router.get("/{ticker}/news", response_model=NewsSentimentOutput)
def analyze_news_sentiment(
    ticker: str,
    market: str = Query(default="NSE"),
    limit: int = Query(default=10, ge=1, le=25),
):
    try:
        return run_news_sentiment_agent(ticker=ticker, market=market, limit=limit)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error))


@router.get("/{ticker}/risk", response_model=RiskAnalysisOutput)
def analyze_risk(
    ticker: str,
    market: str = Query(default="NSE"),
    period: str = Query(default="1y"),
):
    try:
        fundamental_out = run_fundamental_agent(ticker=ticker, market=market)
        technical_out = run_technical_agent(ticker=ticker, market=market, period=period)
        news_out = run_news_sentiment_agent(ticker=ticker, market=market)

        return run_risk_agent(
            ticker=ticker,
            market=market,
            fundamental_output=fundamental_out,
            technical_output=technical_out,
            news_output=news_out,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error))