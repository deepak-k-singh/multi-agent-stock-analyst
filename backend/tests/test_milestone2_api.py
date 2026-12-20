from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.agents import (
    FundamentalAnalysisOutput,
    NewsSentimentOutput,
    RiskAnalysisOutput,
    TechnicalAnalysisOutput,
)

client = TestClient(app)


@patch("app.api.agents.run_fundamental_agent")
def test_fundamental_endpoint_returns_200(mock_run):
    mock_run.return_value = FundamentalAnalysisOutput(
        ticker="TCS",
        symbol="TCS.NS",
        market="NSE",
        status="completed",
        confidence_score=0.9,
        summary="Strong fundamentals",
        generated_at="2026-12-11T18:00:00Z",
        fundamental_rating="strong",
        valuation_view="fairly_valued",
    )

    response = client.get("/api/v1/agents/TCS/fundamental?market=NSE")
    assert response.status_code == 200
    assert response.json()["agent_name"] == "fundamental_analysis_agent"


@patch("app.api.agents.run_technical_agent")
def test_technical_endpoint_returns_200(mock_run):
    mock_run.return_value = TechnicalAnalysisOutput(
        ticker="TCS",
        symbol="TCS.NS",
        market="NSE",
        status="completed",
        confidence_score=0.85,
        summary="Bullish trend",
        generated_at="2026-12-11T18:00:00Z",
        trend_signal="bullish",
        momentum_state="neutral",
    )

    response = client.get("/api/v1/agents/TCS/technical?market=NSE&period=1y")
    assert response.status_code == 200
    assert response.json()["trend_signal"] == "bullish"


@patch("app.api.agents.run_news_sentiment_agent")
def test_news_endpoint_returns_200(mock_run):
    mock_run.return_value = NewsSentimentOutput(
        ticker="TCS",
        symbol="TCS.NS",
        market="NSE",
        status="completed",
        confidence_score=0.8,
        summary="Positive news",
        generated_at="2026-12-11T18:00:00Z",
        overall_sentiment="positive",
        sentiment_score=0.5,
    )

    response = client.get("/api/v1/agents/TCS/news?market=NSE")
    assert response.status_code == 200
    assert response.json()["overall_sentiment"] == "positive"


@patch("app.api.agents.run_risk_agent")
@patch("app.api.agents.run_news_sentiment_agent")
@patch("app.api.agents.run_technical_agent")
@patch("app.api.agents.run_fundamental_agent")
def test_risk_endpoint_returns_200(mock_fund, mock_tech, mock_news, mock_risk):
    mock_risk.return_value = RiskAnalysisOutput(
        ticker="TCS",
        symbol="TCS.NS",
        market="NSE",
        status="completed",
        confidence_score=0.95,
        summary="Moderate risk",
        generated_at="2026-12-11T18:00:00Z",
        overall_risk_level="moderate",
        risk_score=40,
    )

    response = client.get("/api/v1/agents/TCS/risk?market=NSE")
    assert response.status_code == 200
    assert response.json()["overall_risk_level"] == "moderate"


def test_agent_endpoint_invalid_market_returns_400():
    response = client.get("/api/v1/agents/TCS/fundamental?market=INVALID")
    assert response.status_code == 400