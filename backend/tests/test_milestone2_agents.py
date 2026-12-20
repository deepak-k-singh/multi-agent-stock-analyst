from app.agents import (
    run_fundamental_agent,
    run_news_sentiment_agent,
    run_risk_agent,
    run_technical_agent,
)


def test_fundamental_agent_strong_profile():
    sample_metrics = {
        "ticker": "TCS",
        "symbol": "TCS.NS",
        "market": "NSE",
        "company_name": "Tata Consultancy Services Limited",
        "metrics": {
            "revenue_growth_yoy_pct": 14.5,
            "earnings_growth_yoy_pct": 16.0,
            "profit_margin_pct": 19.5,
            "roe_pct": 42.0,
            "debt_to_equity": 8.0,  # 0.08x
            "trailing_pe": 27.0,
            "price_to_book": 12.0,
        },
        "missing_metrics": [],
    }

    result = run_fundamental_agent("TCS", "NSE", metrics_payload=sample_metrics)

    assert result.agent_name == "fundamental_analysis_agent"
    assert result.fundamental_rating == "strong"
    assert result.valuation_view == "fairly_valued"
    assert result.confidence_score >= 0.8


def test_technical_agent_bearish_oversold():
    sample_indicators = {
        "ticker": "TCS",
        "symbol": "TCS.NS",
        "market": "NSE",
        "indicators": {
            "latest_close": 3400.0,
            "sma_20": 3550.0,
            "sma_50": 3680.0,
            "sma_200": 3800.0,
            "ema_12": 3460.0,
            "ema_26": 3580.0,
            "rsi_14": 26.5,
            "macd": {"macd_line": -45.0, "signal_line": -30.0, "histogram": -15.0},
            "annualized_volatility_pct": 24.0,
            "max_drawdown_pct": -18.5,
            "support_20d": 3380.0,
            "resistance_20d": 3620.0,
        },
    }

    result = run_technical_agent("TCS", "NSE", indicators_payload=sample_indicators)

    assert result.agent_name == "technical_analysis_agent"
    assert result.trend_signal == "bearish"
    assert result.momentum_state == "oversold"


def test_news_sentiment_agent_classification():
    sample_news = {
        "ticker": "TCS",
        "symbol": "TCS.NS",
        "market": "NSE",
        "articles": [
            {
                "title": "TCS beats Q3 profit estimates on strong cloud deal wins",
                "summary": "Margin expansion and dividend boost investor confidence.",
                "publisher": "Economic Times",
                "url": "https://example.com/1",
                "published_at": "2026-12-10T10:00:00Z",
            },
            {
                "title": "IT sector faces mild currency headwinds",
                "summary": "Analysts remain neutral on near-term spending.",
                "publisher": "Mint",
                "url": "https://example.com/2",
                "published_at": "2026-12-09T10:00:00Z",
            },
        ],
    }

    result = run_news_sentiment_agent("TCS", "NSE", news_payload=sample_news)

    assert result.agent_name == "news_sentiment_agent"
    assert result.overall_sentiment == "positive"
    assert result.article_counts["positive"] == 1
    assert len(result.analyzed_articles) == 2


def test_risk_agent_detects_fundamental_technical_conflict():
    fund_out = run_fundamental_agent(
        "TCS",
        "NSE",
        metrics_payload={
            "ticker": "TCS",
            "symbol": "TCS.NS",
            "market": "NSE",
            "company_name": "TCS",
            "metrics": {
                "revenue_growth_yoy_pct": 15.0,
                "earnings_growth_yoy_pct": 18.0,
                "profit_margin_pct": 20.0,
                "roe_pct": 38.0,
                "debt_to_equity": 5.0,
                "trailing_pe": 25.0,
            },
            "missing_metrics": [],
        },
    )
    tech_out = run_technical_agent(
        "TCS",
        "NSE",
        indicators_payload={
            "ticker": "TCS",
            "symbol": "TCS.NS",
            "market": "NSE",
            "indicators": {
                "latest_close": 3400.0,
                "sma_20": 3550.0,
                "sma_50": 3680.0,
                "sma_200": 3800.0,
                "ema_12": 3460.0,
                "ema_26": 3580.0,
                "rsi_14": 42.0,
                "macd": {"histogram": -12.0},
                "annualized_volatility_pct": 33.0,
                "max_drawdown_pct": -22.0,
            },
        },
    )

    risk_out = run_risk_agent(
        "TCS",
        "NSE",
        fundamental_output=fund_out,
        technical_output=tech_out,
    )

    assert risk_out.agent_name == "risk_analysis_agent"
    assert risk_out.overall_risk_level in {"high", "extreme"}
    assert any(c.conflict_type == "fundamental_technical_divergence" for c in risk_out.conflicts_detected)