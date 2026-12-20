from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.agents import run_supervisor_research
from app.schemas.research import SupervisorResearchResponse
from app.services.market_data import normalize_ticker
from app.services.research_persistence import (
    delete_research_task,
    get_db,
    get_research_detail,
    list_research_history,
    list_saved_stocks,
    persist_research_session,
    save_stock_to_watchlist,
)

router = APIRouter(
    prefix="/api/v1/research",
    tags=["Multi-Agent Research & Reports"],
)


@router.post("/{ticker}/run", response_model=SupervisorResearchResponse)
def execute_full_research(
    ticker: str,
    market: str = Query(default="NSE"),
    period: str = Query(default="1y"),
    news_limit: int = Query(default=10, ge=1, le=25),
    db: Session = Depends(get_db),
):
    """Run all 4 specialized agents + Supervisor + Report Agent and persist to SQLite."""
    try:
        result = run_supervisor_research(
            ticker=ticker,
            market=market,
            period=period,
            news_limit=news_limit,
        )
        task_id = persist_research_session(db=db, research=result)
        result.task_id = task_id
        return result

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error))


@router.get("/history")
def fetch_research_history(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Fetch persisted research tasks and report summaries from SQLite."""
    items = list_research_history(db=db, limit=limit)
    return {"total": len(items), "items": items}


@router.get("/watchlist")
def fetch_watchlist(db: Session = Depends(get_db)):
    """Fetch saved stocks from SQLite saved_stocks table."""
    items = list_saved_stocks(db=db)
    return {"total": len(items), "items": items}


@router.post("/watchlist/{ticker}")
def add_to_watchlist(
    ticker: str,
    market: str = Query(default="NSE"),
    db: Session = Depends(get_db),
):
    """Save a stock ticker to the SQLite saved_stocks table."""
    try:
        symbol = normalize_ticker(ticker, market)
        return save_stock_to_watchlist(db=db, symbol=symbol)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/{task_id}")
def fetch_research_by_id(
    task_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve a single saved research report and all agent outputs by task_id."""
    record = get_research_detail(db=db, task_id=task_id)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail=f"Research task {task_id} not found.",
        )
    return record


@router.delete("/{task_id}")
def remove_research_by_id(
    task_id: int,
    db: Session = Depends(get_db),
):
    """Delete a saved research task and its associated records from SQLite."""
    deleted = delete_research_task(db=db, task_id=task_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Research task {task_id} not found.",
        )
    return {"status": "deleted", "task_id": task_id}