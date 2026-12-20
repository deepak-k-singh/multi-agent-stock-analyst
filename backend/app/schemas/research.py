from typing import Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.agents import (
    FundamentalAnalysisOutput,
    NewsSentimentOutput,
    RiskAnalysisOutput,
    TechnicalAnalysisOutput,
)


class ReportCitation(BaseModel):
    source_type: str
    title: str
    publisher: str
    url: str
    timestamp: str


class ReportGenerationOutput(BaseModel):
    agent_name: Literal["report_generation_agent"] = "report_generation_agent"
    ticker: str
    symbol: str
    market: str
    status: Literal["completed", "partial", "failed"] = "completed"
    overall_stance: Literal[
        "bullish",
        "moderately_bullish",
        "neutral",
        "moderately_bearish",
        "bearish",
    ]
    confidence_score: float = Field(ge=0.0, le=1.0)
    executive_summary: str
    report_markdown: str
    key_strengths: list[str] = Field(default_factory=list)
    key_risks: list[str] = Field(default_factory=list)
    citations: list[ReportCitation] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    generated_at: str


class SupervisorResearchResponse(BaseModel):
    task_id: Optional[int] = None
    ticker: str
    symbol: str
    market: str
    period: str
    status: Literal["completed", "partial", "failed"] = "completed"
    orchestrator: str = "langgraph_state_graph"
    execution_trace: list[str] = Field(default_factory=list)
    fundamental: Optional[FundamentalAnalysisOutput] = None
    technical: Optional[TechnicalAnalysisOutput] = None
    news: Optional[NewsSentimentOutput] = None
    risk: Optional[RiskAnalysisOutput] = None
    report: ReportGenerationOutput
    generated_at: str