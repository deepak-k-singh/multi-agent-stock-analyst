from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class BaseAgentOutput(BaseModel):
    agent_name: str
    ticker: str
    symbol: str
    market: str
    status: Literal["completed", "partial", "failed"] = "completed"
    confidence_score: float = Field(ge=0.0, le=1.0)
    summary: str
    key_findings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    generated_at: str


class FundamentalAnalysisOutput(BaseAgentOutput):
    agent_name: Literal["fundamental_analysis_agent"] = "fundamental_analysis_agent"
    fundamental_rating: Literal["strong", "moderate", "weak", "insufficient_data"]
    valuation_view: Literal["undervalued", "fairly_valued", "overvalued", "unknown"]
    metrics_snapshot: dict[str, Any] = Field(default_factory=dict)


class TechnicalAnalysisOutput(BaseAgentOutput):
    agent_name: Literal["technical_analysis_agent"] = "technical_analysis_agent"
    trend_signal: Literal["bullish", "bearish", "neutral", "insufficient_data"]
    momentum_state: Literal["overbought", "oversold", "neutral", "unknown"]
    indicators_snapshot: dict[str, Any] = Field(default_factory=dict)


class AnalyzedNewsArticle(BaseModel):
    title: str
    publisher: str
    url: Optional[str] = None
    published_at: Optional[str] = None
    sentiment: Literal["positive", "negative", "neutral"]
    sentiment_score: float = Field(ge=-1.0, le=1.0)


class NewsSentimentOutput(BaseAgentOutput):
    agent_name: Literal["news_sentiment_agent"] = "news_sentiment_agent"
    overall_sentiment: Literal["positive", "negative", "neutral", "no_news"]
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    article_counts: dict[str, int] = Field(default_factory=dict)
    analyzed_articles: list[AnalyzedNewsArticle] = Field(default_factory=list)


class ConflictFlag(BaseModel):
    conflict_type: str
    description: str
    severity: Literal["low", "medium", "high"]


class RiskAnalysisOutput(BaseAgentOutput):
    agent_name: Literal["risk_analysis_agent"] = "risk_analysis_agent"
    overall_risk_level: Literal["low", "moderate", "high", "extreme"]
    risk_score: int = Field(ge=0, le=100)
    volatility_pct: Optional[float] = None
    max_drawdown_pct: Optional[float] = None
    conflicts_detected: list[ConflictFlag] = Field(default_factory=list)
    risk_factors: list[str] = Field(default_factory=list)