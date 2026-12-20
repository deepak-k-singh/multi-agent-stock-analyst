from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base
from app.main import app
from app.models.entities import (
    AgentResult,
    ResearchReport,
    ResearchTask,
    SavedStock,
    SourceDocument,
    User,
)
from app.schemas.agents import (
    AnalyzedNewsArticle,
    FundamentalAnalysisOutput,
    NewsSentimentOutput,
    RiskAnalysisOutput,
    TechnicalAnalysisOutput,
)
from app.services.research_persistence import get_db

# Isolated in-memory SQLite DB for tests
TEST_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)


def override_get_db():
    Base.metadata.create_all(bind=TEST_ENGINE)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def _mock_agent_outputs():
    fund = FundamentalAnalysisOutput(
        ticker="TCS",
        symbol="TCS.NS",
        market="NSE",
        status="completed",
        confidence_score=0.95,
        summary="Strong fundamentals with conservative leverage.",
        key_findings=["ROE at 45%", "P/E at 18.5x"],
        generated_at="2026-12-12T00:00:00Z",
        fundamental_rating="strong",
        valuation_view="fairly_valued",
    )
    tech = TechnicalAnalysisOutput(
        ticker="TCS",
        symbol="TCS.NS",
        market="NSE",
        status="completed",
        confidence_score=0.9,
        summary="Bullish technical trend.",
        key_findings=["Price above 20-day SMA"],
        generated_at="2026-12-12T00:00:00Z",
        trend_signal="bullish",
        momentum_state="neutral",
    )
    news = NewsSentimentOutput(
        ticker="TCS",
        symbol="TCS.NS",
        market="NSE",
        status="completed",
        confidence_score=0.8,
        summary="Positive news sentiment.",
        key_findings=["Strong Q3 deal pipeline"],
        generated_at="2026-12-12T00:00:00Z",
        overall_sentiment="positive",
        sentiment_score=0.6,
        article_counts={"positive": 1, "negative": 0, "neutral": 0},
        analyzed_articles=[
            AnalyzedNewsArticle(
                title="TCS wins major cloud transformation deal",
                publisher="Economic Times",
                url="https://example.com/tcs-deal",
                published_at="2026-12-11T10:00:00Z",
                sentiment="positive",
                sentiment_score=0.6,
            )
        ],
    )
    risk = RiskAnalysisOutput(
        ticker="TCS",
        symbol="TCS.NS",
        market="NSE",
        status="completed",
        confidence_score=0.95,
        summary="Low overall risk profile.",
        key_findings=["Low annualized volatility"],
        generated_at="2026-12-12T00:00:00Z",
        overall_risk_level="low",
        risk_score=25,
        volatility_pct=18.2,
        max_drawdown_pct=-9.5,
    )
    return fund, tech, news, risk


@patch("app.agents.supervisor_agent.run_risk_agent")
@patch("app.agents.supervisor_agent.run_news_sentiment_agent")
@patch("app.agents.supervisor_agent.run_technical_agent")
@patch("app.agents.supervisor_agent.run_fundamental_agent")
def test_full_supervisor_research_and_sqlite_persistence(
    mock_fund, mock_tech, mock_news, mock_risk
):
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)

    fund, tech, news, risk = _mock_agent_outputs()
    mock_fund.return_value = fund
    mock_tech.return_value = tech
    mock_news.return_value = news
    mock_risk.return_value = risk

    # 1. Execute full research run via POST endpoint
    res = client.post("/api/v1/research/TCS/run?market=NSE&period=1y")
    assert res.status_code == 200
    body = res.json()

    assert body["task_id"] == 1
    assert body["symbol"] == "TCS.NS"
    assert body["status"] == "completed"
    assert body["orchestrator"] == "langgraph_state_graph"
    assert body["report"]["overall_stance"] == "bullish"
    assert len(body["execution_trace"]) == 6

    # 2. Verify all SQLite tables received records
    db = TestingSessionLocal()
    assert db.query(User).count() == 1
    assert db.query(ResearchTask).count() == 1
    assert db.query(AgentResult).count() == 5
    assert db.query(SourceDocument).count() == 2
    assert db.query(ResearchReport).count() == 1
    db.close()

    # 3. Verify GET history and GET detail endpoints
    hist_res = client.get("/api/v1/research/history")
    assert hist_res.status_code == 200
    assert hist_res.json()["total"] == 1

    detail_res = client.get("/api/v1/research/1")
    assert detail_res.status_code == 200
    assert "fundamental_analysis_agent" in detail_res.json()["agents"]
    assert detail_res.json()["report"]["report_id"] == 1


def test_watchlist_persistence_and_idempotency():
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)

    r1 = client.post("/api/v1/research/watchlist/TCS?market=NSE")
    assert r1.status_code == 200
    assert r1.json()["ticker"] == "TCS.NS"
    assert r1.json()["already_saved"] is False

    # Second save of same stock should not create duplicate
    r2 = client.post("/api/v1/research/watchlist/TCS?market=NSE")
    assert r2.status_code == 200
    assert r2.json()["already_saved"] is True

    db = TestingSessionLocal()
    assert db.query(SavedStock).count() == 1
    db.close()

    list_res = client.get("/api/v1/research/watchlist")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1


@patch("app.agents.supervisor_agent.run_risk_agent")
@patch("app.agents.supervisor_agent.run_news_sentiment_agent")
@patch("app.agents.supervisor_agent.run_technical_agent")
@patch("app.agents.supervisor_agent.run_fundamental_agent")
def test_supervisor_bounded_retry_recovers_transient_failure(
    mock_fund, mock_tech, mock_news, mock_risk
):
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)

    fund, tech, news, risk = _mock_agent_outputs()
    # Fail once with transient RuntimeError, succeed on 2nd attempt
    mock_fund.side_effect = [RuntimeError("Temporary Yahoo timeout"), fund]
    mock_tech.return_value = tech
    mock_news.return_value = news
    mock_risk.return_value = risk

    res = client.post("/api/v1/research/TCS/run?market=NSE&period=1y")
    assert res.status_code == 200
    body = res.json()

    assert body["orchestrator"] == "langgraph_state_graph"
    assert body["status"] == "completed"
    assert mock_fund.call_count == 2
    assert any("Retrying Fundamental Agent" in step for step in body["execution_trace"])
    assert len(body["report"]["citations"]) == 2
    assert "## 5. Sources, Citations & Timestamps" in body["report"]["report_markdown"]