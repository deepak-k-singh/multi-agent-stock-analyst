import hashlib
from datetime import datetime, timezone
from typing import Any, Generator, Optional

from sqlalchemy.orm import Session

from app.database.connection import Base, SessionLocal, engine
from app.models.entities import (
    AgentResult,
    ResearchReport,
    ResearchTask,
    SavedStock,
    SourceDocument,
    User,
)
from app.schemas.research import SupervisorResearchResponse


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional SQLAlchemy database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    """Safely parse ISO-8601 timestamp string into timezone-aware datetime."""
    if not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def get_or_create_default_user(db: Session) -> User:
    """Ensure a default workspace user exists for storing research tasks."""
    Base.metadata.create_all(bind=engine)
    default_email = "analyst@marketmind.local"
    user = db.query(User).filter(User.email == default_email).first()
    if user is None:
        user = User(
            email=default_email,
            password_hash="local_workspace_user",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def persist_research_session(
    db: Session,
    research: SupervisorResearchResponse,
) -> int:
    """Save a complete multi-agent research run across all SQLite tables."""
    user = get_or_create_default_user(db)
    now_utc = datetime.now(timezone.utc)

    # 1. Create ResearchTask record
    task = ResearchTask(
        user_id=user.user_id,
        ticker=research.symbol,
        market=research.market,
        requested_period=research.period,
        status=research.status,
        created_at=now_utc,
        completed_at=now_utc,
    )
    db.add(task)
    db.flush()  # Populate task.task_id

    # 2. Save each AgentResult record
    agent_outputs = [
        ("fundamental_analysis_agent", research.fundamental),
        ("technical_analysis_agent", research.technical),
        ("news_sentiment_agent", research.news),
        ("risk_analysis_agent", research.risk),
        ("report_generation_agent", research.report),
    ]

    for agent_name, output_obj in agent_outputs:
        if output_obj is not None:
            db.add(
                AgentResult(
                    task_id=task.task_id,
                    agent_name=agent_name,
                    status=output_obj.status,
                    output_json=output_obj.model_dump(mode="json"),
                    error_message=None,
                )
            )
        else:
            db.add(
                AgentResult(
                    task_id=task.task_id,
                    agent_name=agent_name,
                    status="failed",
                    output_json=None,
                    error_message="Agent did not return an output.",
                )
            )

    # 3. Save SourceDocument records (Market data + News articles)
    market_source_title = f"Yahoo Finance Market & Fundamental Data ({research.symbol})"
    db.add(
        SourceDocument(
            task_id=task.task_id,
            source_type="market_data",
            title=market_source_title,
            source_url=f"https://finance.yahoo.com/quote/{research.symbol}",
            published_at=now_utc,
            content_hash=hashlib.sha256(
                f"{research.symbol}:{research.generated_at}".encode("utf-8")
            ).hexdigest(),
        )
    )

    if research.news and research.news.analyzed_articles:
        for article in research.news.analyzed_articles:
            content_hash = hashlib.sha256(
                f"{article.title}:{article.url or ''}".encode("utf-8")
            ).hexdigest()
            db.add(
                SourceDocument(
                    task_id=task.task_id,
                    source_type="news_article",
                    title=article.title[:500],
                    source_url=article.url,
                    published_at=_parse_iso_datetime(article.published_at),
                    content_hash=content_hash,
                )
            )

    # 4. Save consolidated ResearchReport record
    limitations_text = (
        "\n".join(research.report.limitations) if research.report.limitations else None
    )
    db.add(
        ResearchReport(
            task_id=task.task_id,
            report_content=research.report.report_markdown,
            summary=research.report.executive_summary,
            limitations=limitations_text,
        )
    )

    db.commit()
    return task.task_id


def list_research_history(db: Session, limit: int = 20) -> list[dict[str, Any]]:
    """Return recent saved research tasks with their report summaries."""
    tasks = (
        db.query(ResearchTask)
        .order_by(ResearchTask.task_id.desc())
        .limit(limit)
        .all()
    )

    history: list[dict[str, Any]] = []
    for task in tasks:
        report = (
            db.query(ResearchReport)
            .filter(ResearchReport.task_id == task.task_id)
            .first()
        )
        history.append(
            {
                "task_id": task.task_id,
                "ticker": task.ticker,
                "market": task.market,
                "period": task.requested_period,
                "status": task.status,
                "summary": report.summary if report else None,
                "created_at": task.created_at.isoformat() if task.created_at else None,
            }
        )
    return history


def get_research_detail(db: Session, task_id: int) -> Optional[dict[str, Any]]:
    """Retrieve full persisted research task, agent JSON outputs, sources, and report."""
    task = db.query(ResearchTask).filter(ResearchTask.task_id == task_id).first()
    if task is None:
        return None

    agent_rows = (
        db.query(AgentResult)
        .filter(AgentResult.task_id == task_id)
        .order_by(AgentResult.result_id.asc())
        .all()
    )
    source_rows = (
        db.query(SourceDocument)
        .filter(SourceDocument.task_id == task_id)
        .order_by(SourceDocument.source_id.asc())
        .all()
    )
    report_row = (
        db.query(ResearchReport)
        .filter(ResearchReport.task_id == task_id)
        .first()
    )

    agents_map = {
        row.agent_name: row.output_json
        for row in agent_rows
        if row.output_json is not None
    }

    return {
        "task_id": task.task_id,
        "ticker": task.ticker,
        "market": task.market,
        "period": task.requested_period,
        "status": task.status,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "agents": agents_map,
        "sources": [
            {
                "source_id": src.source_id,
                "source_type": src.source_type,
                "title": src.title,
                "source_url": src.source_url,
            }
            for src in source_rows
        ],
        "report": {
            "report_id": report_row.report_id,
            "summary": report_row.summary,
            "report_content": report_row.report_content,
            "limitations": report_row.limitations,
        }
        if report_row
        else None,
    }


def save_stock_to_watchlist(db: Session, symbol: str) -> dict[str, Any]:
    """Save a stock ticker to the user's saved_stocks table (idempotent)."""
    user = get_or_create_default_user(db)
    clean_symbol = symbol.strip().upper()

    existing = (
        db.query(SavedStock)
        .filter(SavedStock.user_id == user.user_id, SavedStock.ticker == clean_symbol)
        .first()
    )
    if existing:
        return {
            "saved_stock_id": existing.saved_stock_id,
            "ticker": existing.ticker,
            "already_saved": True,
        }

    saved = SavedStock(user_id=user.user_id, ticker=clean_symbol)
    db.add(saved)
    db.commit()
    db.refresh(saved)
    return {
        "saved_stock_id": saved.saved_stock_id,
        "ticker": saved.ticker,
        "already_saved": False,
    }


def list_saved_stocks(db: Session) -> list[dict[str, Any]]:
    """List all saved stocks from saved_stocks table."""
    user = get_or_create_default_user(db)
    rows = (
        db.query(SavedStock)
        .filter(SavedStock.user_id == user.user_id)
        .order_by(SavedStock.saved_stock_id.desc())
        .all()
    )
    return [
        {
            "saved_stock_id": row.saved_stock_id,
            "ticker": row.ticker,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]

def delete_research_task(db: Session, task_id: int) -> bool:
    """Delete a research task and all associated child records from SQLite."""
    task = db.query(ResearchTask).filter(ResearchTask.task_id == task_id).first()
    if task is None:
        return False

    db.query(AgentResult).filter(AgentResult.task_id == task_id).delete()
    db.query(SourceDocument).filter(SourceDocument.task_id == task_id).delete()
    db.query(ResearchReport).filter(ResearchReport.task_id == task_id).delete()
    db.delete(task)
    db.commit()
    return True