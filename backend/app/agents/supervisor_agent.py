import logging
from datetime import datetime, timezone
from typing import Callable, Literal, Optional, TypedDict, TypeVar

from langgraph.graph import END, START, StateGraph

from app.agents.fundamental_agent import run_fundamental_agent
from app.agents.news_sentiment_agent import run_news_sentiment_agent
from app.agents.report_agent import run_report_agent
from app.agents.risk_agent import run_risk_agent
from app.agents.technical_agent import run_technical_agent
from app.schemas.agents import (
    FundamentalAnalysisOutput,
    NewsSentimentOutput,
    RiskAnalysisOutput,
    TechnicalAnalysisOutput,
)
from app.schemas.research import ReportGenerationOutput, SupervisorResearchResponse
from app.services.market_data import ALLOWED_PERIODS, normalize_ticker

logger = logging.getLogger(__name__)
T = TypeVar("T")


class ResearchGraphState(TypedDict, total=False):
    ticker: str
    symbol: str
    market: str
    period: str
    news_limit: int
    max_retries: int
    trace: list[str]
    pipeline_errors: list[str]
    fundamental: Optional[FundamentalAnalysisOutput]
    technical: Optional[TechnicalAnalysisOutput]
    news: Optional[NewsSentimentOutput]
    risk: Optional[RiskAnalysisOutput]
    report: Optional[ReportGenerationOutput]
    abort_pipeline: bool


def _execute_with_retry(
    step_name: str,
    func: Callable[[], T],
    max_retries: int,
    trace: list[str],
    errors: list[str],
) -> Optional[T]:
    """Execute an agent node with bounded retries for transient errors."""
    attempts = max(1, max_retries + 1)
    for attempt in range(1, attempts + 1):
        try:
            if attempt > 1:
                trace.append(f"Retrying {step_name} (attempt {attempt}/{attempts})...")
            return func()
        except ValueError:
            raise
        except Exception as exc:
            logger.warning(
                "%s attempt %d/%d failed: %s", step_name, attempt, attempts, exc
            )
            if attempt == attempts:
                errors.append(f"{step_name} failed after {attempts} attempt(s): {exc}")
                trace.append(
                    f"{step_name} failed after {attempts} attempt(s); continuing workflow."
                )
                return None
    return None


def _fundamental_node(state: ResearchGraphState) -> dict:
    trace = list(state.get("trace", []))
    errors = list(state.get("pipeline_errors", []))
    out = _execute_with_retry(
        step_name="Fundamental Agent",
        func=lambda: run_fundamental_agent(
            ticker=state["ticker"], market=state["market"]
        ),
        max_retries=state.get("max_retries", 2),
        trace=trace,
        errors=errors,
    )
    if out is not None:
        trace.append(
            f"Fundamental Agent completed (rating: {out.fundamental_rating})."
        )
    return {"fundamental": out, "trace": trace, "pipeline_errors": errors}


def _technical_node(state: ResearchGraphState) -> dict:
    trace = list(state.get("trace", []))
    errors = list(state.get("pipeline_errors", []))
    out = _execute_with_retry(
        step_name="Technical Agent",
        func=lambda: run_technical_agent(
            ticker=state["ticker"],
            market=state["market"],
            period=state["period"],
        ),
        max_retries=state.get("max_retries", 2),
        trace=trace,
        errors=errors,
    )
    if out is not None:
        trace.append(f"Technical Agent completed (trend: {out.trend_signal}).")
    return {"technical": out, "trace": trace, "pipeline_errors": errors}


def _news_node(state: ResearchGraphState) -> dict:
    trace = list(state.get("trace", []))
    errors = list(state.get("pipeline_errors", []))
    out = _execute_with_retry(
        step_name="News Sentiment Agent",
        func=lambda: run_news_sentiment_agent(
            ticker=state["ticker"],
            market=state["market"],
            limit=state.get("news_limit", 10),
        ),
        max_retries=state.get("max_retries", 2),
        trace=trace,
        errors=errors,
    )
    if out is not None:
        trace.append(
            f"News Sentiment Agent completed (sentiment: {out.overall_sentiment})."
        )
    return {"news": out, "trace": trace, "pipeline_errors": errors}


def _route_after_data_collection(
    state: ResearchGraphState,
) -> Literal["proceed", "abort"]:
    """Conditional LangGraph edge: abort only if all 3 primary agents failed."""
    if (
        state.get("fundamental") is None
        and state.get("technical") is None
        and state.get("news") is None
    ):
        return "abort"
    return "proceed"


def _abort_node(state: ResearchGraphState) -> dict:
    raise RuntimeError(f"All primary research agents failed for {state['symbol']}.")


def _risk_node(state: ResearchGraphState) -> dict:
    trace = list(state.get("trace", []))
    errors = list(state.get("pipeline_errors", []))
    out = _execute_with_retry(
        step_name="Risk Agent",
        func=lambda: run_risk_agent(
            ticker=state["ticker"],
            market=state["market"],
            fundamental_output=state.get("fundamental"),
            technical_output=state.get("technical"),
            news_output=state.get("news"),
        ),
        max_retries=state.get("max_retries", 2),
        trace=trace,
        errors=errors,
    )
    if out is not None:
        trace.append(f"Risk Agent completed (risk level: {out.overall_risk_level}).")
    return {"risk": out, "trace": trace, "pipeline_errors": errors}


def _report_node(state: ResearchGraphState) -> dict:
    trace = list(state.get("trace", []))
    errors = list(state.get("pipeline_errors", []))
    report_out = run_report_agent(
        ticker=state["ticker"],
        symbol=state["symbol"],
        market=state["market"],
        fundamental_output=state.get("fundamental"),
        technical_output=state.get("technical"),
        news_output=state.get("news"),
        risk_output=state.get("risk"),
        extra_limitations=errors,
    )
    trace.append(
        f"Report Generation Agent completed (stance: {report_out.overall_stance})."
    )
    return {"report": report_out, "trace": trace}


def _build_research_graph():
    """Compile the LangGraph StateGraph orchestrating all research agents."""
    workflow = StateGraph(ResearchGraphState)
    workflow.add_node("fundamental_node", _fundamental_node)
    workflow.add_node("technical_node", _technical_node)
    workflow.add_node("news_node", _news_node)
    workflow.add_node("risk_node", _risk_node)
    workflow.add_node("report_node", _report_node)
    workflow.add_node("abort_node", _abort_node)

    workflow.add_edge(START, "fundamental_node")
    workflow.add_edge("fundamental_node", "technical_node")
    workflow.add_edge("technical_node", "news_node")
    workflow.add_conditional_edges(
        "news_node",
        _route_after_data_collection,
        {
            "proceed": "risk_node",
            "abort": "abort_node",
        },
    )
    workflow.add_edge("risk_node", "report_node")
    workflow.add_edge("report_node", END)
    workflow.add_edge("abort_node", END)

    return workflow.compile()


RESEARCH_GRAPH = _build_research_graph()


def run_supervisor_research(
    ticker: str,
    market: str = "NSE",
    period: str = "1y",
    news_limit: int = 10,
    max_retries: int = 2,
) -> SupervisorResearchResponse:
    """Coordinate all specialized agents via LangGraph with bounded retries."""
    if period not in ALLOWED_PERIODS:
        raise ValueError(f"Unsupported period. Choose from: {sorted(ALLOWED_PERIODS)}")

    symbol = normalize_ticker(ticker, market)
    norm_ticker = ticker.strip().upper()
    norm_market = market.strip().upper()

    initial_state: ResearchGraphState = {
        "ticker": norm_ticker,
        "symbol": symbol,
        "market": norm_market,
        "period": period,
        "news_limit": news_limit,
        "max_retries": max_retries,
        "trace": [
            f"Supervisor initialized LangGraph workflow for {symbol} ({period})."
        ],
        "pipeline_errors": [],
    }

    final_state = RESEARCH_GRAPH.invoke(initial_state)
    pipeline_errors = final_state.get("pipeline_errors", [])
    overall_status = "completed" if not pipeline_errors else "partial"

    return SupervisorResearchResponse(
        ticker=norm_ticker,
        symbol=symbol,
        market=norm_market,
        period=period,
        status=overall_status,
        orchestrator="langgraph_state_graph",
        execution_trace=final_state.get("trace", []),
        fundamental=final_state.get("fundamental"),
        technical=final_state.get("technical"),
        news=final_state.get("news"),
        risk=final_state.get("risk"),
        report=final_state["report"],
        generated_at=datetime.now(timezone.utc).isoformat(),
    )