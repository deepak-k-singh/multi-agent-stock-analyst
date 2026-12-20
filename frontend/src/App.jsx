import { useEffect, useMemo, useState } from "react";
import "./App.css";
import LoginPage from "./LoginPage";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const MARKET_INDICES = [
  { name: "EXCHANGES", value: "NSE · BSE", delta: "ACTIVE", up: true },
  { name: "ORCHESTRATOR", value: "LangGraph", delta: "6 AGENTS", up: true },
  { name: "DATABASE", value: "SQLite", delta: "PERSISTENT", up: true },
  { name: "BACKEND API", value: "FastAPI v1", delta: "REST + JSON", up: true },
];

const QUICK_TICKERS = [
  { label: "TCS", sector: "IT Services", name: "Tata Consultancy Services Limited" },
  { label: "RELIANCE", sector: "Energy & Telecom", name: "Reliance Industries Limited" },
  { label: "INFY", sector: "IT Services", name: "Infosys Limited" },
  { label: "HDFCBANK", sector: "Private Bank", name: "HDFC Bank Limited" },
  { label: "ICICIBANK", sector: "Private Bank", name: "ICICI Bank Limited" },
  { label: "SBIN", sector: "PSU Bank", name: "State Bank of India" },
  { label: "WIPRO", sector: "IT Consulting", name: "Wipro Limited" },
];

const PERIOD_OPTIONS = [
  { value: "1mo", label: "1M" },
  { value: "3mo", label: "3M" },
  { value: "6mo", label: "6M" },
  { value: "1y", label: "1Y" },
  { value: "2y", label: "2Y" },
];

const PIPELINE_STEPS = [
  "1. Market Data & OHLCV Fetch",
  "2. Fundamental Analysis Agent",
  "3. Technical Indicators Agent",
  "4. News Sentiment Agent",
  "5. Risk & Conflict Agent",
  "6. Supervisor & Report Synthesis",
];

const REPORT_TABS = [
  { id: "all", label: "All Insights" },
  { id: "executive", label: "Executive Brief" },
  { id: "agents", label: "4 Specialized Agents" },
  { id: "trace", label: "Sources & Trace" },
  { id: "markdown", label: "Full Markdown" },
];

function computeSMA(values, windowSize) {
  return values.map((_, idx) => {
    if (idx < windowSize - 1) return null;
    let sum = 0;
    for (let j = idx - windowSize + 1; j <= idx; j++) sum += values[j];
    return sum / windowSize;
  });
}

function App() {
  const [currentUser, setCurrentUser] = useState(() => {
    try {
      const saved =
        localStorage.getItem("mm_active_user") ||
        sessionStorage.getItem("mm_active_user");
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const handleLoginSuccess = (userObj, remember) => {
    setCurrentUser(userObj);
    if (remember) {
      localStorage.setItem("mm_active_user", JSON.stringify(userObj));
    } else {
      sessionStorage.setItem("mm_active_user", JSON.stringify(userObj));
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("mm_active_user");
    sessionStorage.removeItem("mm_active_user");
    setCurrentUser(null);
  };

  const [query, setQuery] = useState("TCS");
  const [market, setMarket] = useState("NSE");
  const [period, setPeriod] = useState("1y");
  const [activeNav, setActiveNav] = useState("dashboard");
  const [reportTab, setReportTab] = useState("all");
  const [istClock, setIstClock] = useState("");

  const [stocks, setStocks] = useState([]);
  const [selectedStock, setSelectedStock] = useState(null);
  const [history, setHistory] = useState([]);
  const [hoverIndex, setHoverIndex] = useState(null);
  const [showSmaOverlay, setShowSmaOverlay] = useState(true);
  const [chartType, setChartType] = useState("area");

  const [health, setHealth] = useState("Checking");
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");

  const [researchData, setResearchData] = useState(null);
  const [researchLoading, setResearchLoading] = useState(false);
  const [pipelineStepIndex, setPipelineStepIndex] = useState(0);
  const [researchError, setResearchError] = useState("");
  const [copiedSummary, setCopiedSummary] = useState(false);
  const [toastMsg, setToastMsg] = useState("");

  const [savedHistory, setSavedHistory] = useState([]);
  const [historyFilter, setHistoryFilter] = useState("");
  const [watchlist, setWatchlist] = useState([]);
  const [saveMessage, setSaveMessage] = useState("");
  const [dbRefreshing, setDbRefreshing] = useState(false);
  const [dbStatusMsg, setDbStatusMsg] = useState("");

  const [compareOpen, setCompareOpen] = useState(false);
  const [compareLoading, setCompareLoading] = useState(false);
  const [comparedReports, setComparedReports] = useState([]);

  const triggerToast = (msg) => {
    setToastMsg(msg);
    setTimeout(() => setToastMsg(""), 3400);
  };

  useEffect(() => {
    const updateClock = () => {
      try {
        const formatted = new Intl.DateTimeFormat("en-IN", {
          timeZone: "Asia/Kolkata",
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          hour12: true,
        }).format(new Date());
        setIstClock(formatted.toUpperCase());
      } catch {
        setIstClock("IST");
      }
    };
    updateClock();
    const id = setInterval(updateClock, 1000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (!researchLoading) {
      setPipelineStepIndex(0);
      return;
    }
    const timer = setInterval(() => {
      setPipelineStepIndex((prev) =>
        prev < PIPELINE_STEPS.length - 1 ? prev + 1 : prev
      );
    }, 950);
    return () => clearInterval(timer);
  }, [researchLoading]);

  useEffect(() => {
    const ids = ["dashboard", "search", "market-data", "ai-research", "saved-history"];
    const onScroll = () => {
      const pos = window.scrollY + 190;
      let current = "dashboard";
      for (const id of ids) {
        const el = document.getElementById(id);
        if (el && el.offsetTop <= pos) current = id;
      }
      setActiveNav(current);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const buildReconstructedReport = (detail) => {
    const fallbackCitations = (detail.sources || []).map((src) => ({
      source_type: src.source_type,
      title: src.title,
      publisher: src.source_type === "market_data" ? "Yahoo Finance" : "Financial News",
      url: src.source_url || "#",
      timestamp: detail.created_at || "",
    }));

    const savedReport = detail.agents?.report_generation_agent;
    const rawLimits = savedReport?.limitations ?? detail.report?.limitations ?? [];
    const normalizedLimits = Array.isArray(rawLimits)
      ? rawLimits
      : typeof rawLimits === "string"
      ? rawLimits.split("\n").map((s) => s.trim()).filter(Boolean)
      : [];

    return {
      task_id: detail.task_id,
      ticker: detail.ticker.replace(/\.(NS|BO)$/i, ""),
      symbol: detail.ticker,
      market: detail.market,
      period: detail.period,
      status: detail.status,
      orchestrator: "langgraph_state_graph",
      execution_trace: [
        `Loaded persisted research record #${detail.task_id} from SQLite database.`,
        `Verified ${detail.sources?.length || 0} source records in source_documents table.`,
        `Loaded ${Object.keys(detail.agents || {}).length} agent JSON outputs from agent_results table.`,
      ],
      fundamental: detail.agents?.fundamental_analysis_agent || null,
      technical: detail.agents?.technical_analysis_agent || null,
      news: detail.agents?.news_sentiment_agent || null,
      risk: detail.agents?.risk_analysis_agent || null,
      report: savedReport
        ? {
            ...savedReport,
            citations: savedReport.citations?.length ? savedReport.citations : fallbackCitations,
            limitations: normalizedLimits,
          }
        : {
            overall_stance: "neutral",
            confidence_score: 0.85,
            executive_summary: detail.report?.summary || "",
            report_markdown: detail.report?.report_content || "",
            key_strengths: [],
            key_risks: [],
            citations: fallbackCitations,
            limitations: normalizedLimits,
          },
    };
  };

  const loadHistory = async (stock, customPeriod = period) => {
    setSelectedStock(stock);
    setHistory([]);
    setHoverIndex(null);
    setHistoryLoading(true);
    setError("");
    try {
      const response = await fetch(
        `${API}/api/v1/stocks/${encodeURIComponent(stock.symbol)}/history?market=${stock.market}&period=${customPeriod}`
      );
      if (!response.ok) throw new Error(`History request failed (${response.status})`);
      const result = await response.json();
      setHistory(result.data || []);
    } catch (err) {
      setError(err.message || "Unable to load stock history.");
    } finally {
      setHistoryLoading(false);
    }
  };

  const refreshDatabaseRecords = async (autoLoadLatest = false, showFeedback = false) => {
    if (showFeedback) {
      setDbRefreshing(true);
      setDbStatusMsg("");
    }
    try {
      const [histRes, watchRes] = await Promise.all([
        fetch(`${API}/api/v1/research/history?limit=20`, { cache: "no-store" }),
        fetch(`${API}/api/v1/research/watchlist`, { cache: "no-store" }),
      ]);
      let items = [];
      let watchItems = [];
      if (histRes.ok) {
        const histJson = await histRes.json();
        items = histJson.items || [];
        setSavedHistory(items);
      }
      if (watchRes.ok) {
        const watchJson = await watchRes.json();
        watchItems = watchJson.items || [];
        setWatchlist(watchItems);
      }
      if (showFeedback) {
        setDbStatusMsg(`Database synced: ${items.length} report(s) and ${watchItems.length} watchlist stock(s).`);
        setTimeout(() => setDbStatusMsg(""), 3500);
      }
      if (autoLoadLatest && items.length > 0) {
        const latest = items[0];
        const detailRes = await fetch(`${API}/api/v1/research/${latest.task_id}`, { cache: "no-store" });
        if (detailRes.ok) {
          const reconstructed = buildReconstructedReport(await detailRes.json());
          setResearchData(reconstructed);
          setQuery(reconstructed.ticker);
          setMarket(reconstructed.market || "NSE");
          loadHistory(
            {
              symbol: reconstructed.symbol,
              name: reconstructed.symbol,
              market: reconstructed.market || "NSE",
              exchange: reconstructed.market === "BSE" ? "BSE" : "NSI",
            },
            reconstructed.period || "1y"
          );
          return;
        }
      }
      if (autoLoadLatest) {
        loadHistory(
          { symbol: "TCS.NS", name: "Tata Consultancy Services Limited", market: "NSE", exchange: "NSI" },
          "1y"
        );
      }
    } catch {
      if (showFeedback) setDbStatusMsg("Unable to sync: Backend API is offline.");
    } finally {
      if (showFeedback) setDbRefreshing(false);
    }
  };

  useEffect(() => {
    if (!currentUser) return;
    fetch(`${API}/api/v1/health`)
      .then((res) => {
        if (!res.ok) throw new Error("Offline");
        return res.json();
      })
      .then(() => {
        setHealth("Connected");
        refreshDatabaseRecords(true, false);
      })
      .catch(() => setHealth("Offline"));
  }, [currentUser]);

  const executeStockSearch = async (searchTerm, targetMarket = market) => {
    const cleanQuery = (searchTerm ?? query).trim();
    if (!cleanQuery) {
      setError("Please enter a stock name or symbol.");
      return;
    }
    setLoading(true);
    setError("");
    setSaveMessage("");
    setStocks([]);
    try {
      const params = new URLSearchParams({ query: cleanQuery, market: targetMarket, limit: "10" });
      const response = await fetch(`${API}/api/v1/stocks/search?${params}`);
      if (!response.ok) throw new Error(`Search failed (${response.status})`);
      const result = await response.json();
      setStocks(result.results || []);
      if (!result.results?.length) setError("No stocks found. Try another stock name or symbol.");
    } catch (err) {
      setError(err.message || "Unable to search stocks.");
    } finally {
      setLoading(false);
    }
  };

  const searchStocks = (e) => {
    e?.preventDefault();
    executeStockSearch(query, market);
  };

  const handlePeriodChange = (newPeriod) => {
    setPeriod(newPeriod);
    if (selectedStock) loadHistory(selectedStock, newPeriod);
  };

  const runMultiAgentResearch = async (targetTicker, targetMarket) => {
    const cleanTicker = (targetTicker || query || "TCS").trim();
    const cleanMarket = (targetMarket || market || "NSE").trim();
    if (!cleanTicker) {
      setResearchError("Enter a valid ticker symbol to run AI research.");
      return;
    }
    setResearchLoading(true);
    setResearchError("");
    setSaveMessage("");
    try {
      const response = await fetch(
        `${API}/api/v1/research/${encodeURIComponent(cleanTicker)}/run?market=${cleanMarket}&period=${period}&news_limit=8`,
        { method: "POST" }
      );
      if (!response.ok) {
        const errBody = await response.json().catch(() => ({}));
        throw new Error(errBody.detail || `Research pipeline failed (${response.status})`);
      }
      const result = await response.json();
      setResearchData(result);
      setReportTab("all");
      if (!selectedStock || selectedStock.symbol !== result.symbol) {
        loadHistory(
          { symbol: result.symbol, name: result.symbol, market: result.market || cleanMarket },
          period
        );
      }
      triggerToast(`✦ AI Research completed & saved for ${result.symbol}`);
      await refreshDatabaseRecords(false, false);
    } catch (err) {
      setResearchError(err.message || "Unable to execute multi-agent research.");
    } finally {
      setResearchLoading(false);
    }
  };

  const handleFullStockAnalysis = (stock) => {
    loadHistory(stock, period);
    runMultiAgentResearch(stock.symbol, stock.market);
    setActiveNav("ai-research");
    document.getElementById("ai-research")?.scrollIntoView({ behavior: "smooth" });
  };

  const handleQuickPick = (tickerSymbol, runImmediately = false) => {
    const suffix = market === "BSE" ? "BO" : "NS";
    const stockObj = {
      symbol: `${tickerSymbol}.${suffix}`,
      name: QUICK_TICKERS.find((t) => t.label === tickerSymbol)?.name || tickerSymbol,
      market,
      exchange: market === "BSE" ? "BSE" : "NSI",
    };
    setQuery(tickerSymbol);
    loadHistory(stockObj, period);
    if (runImmediately) {
      runMultiAgentResearch(stockObj.symbol, market);
      document.getElementById("ai-research")?.scrollIntoView({ behavior: "smooth" });
    } else {
      executeStockSearch(tickerSymbol, market);
    }
  };

  const saveToWatchlist = async (targetTicker, targetMarket) => {
    const cleanTicker = (targetTicker || query).trim();
    const cleanMarket = (targetMarket || market).trim();
    if (!cleanTicker) return;
    try {
      const response = await fetch(
        `${API}/api/v1/research/watchlist/${encodeURIComponent(cleanTicker)}?market=${cleanMarket}`,
        { method: "POST" }
      );
      if (!response.ok) throw new Error("Failed to save stock");
      const data = await response.json();
      const msg = data.already_saved
        ? `${data.ticker} is already in your saved watchlist.`
        : `${data.ticker} saved to SQLite watchlist!`;
      setSaveMessage(msg);
      triggerToast(`★ ${msg}`);
      refreshDatabaseRecords(false, false);
    } catch (err) {
      setSaveMessage(err.message || "Could not save stock.");
    }
  };

  const loadSavedResearchTask = async (taskId) => {
    setResearchLoading(true);
    setResearchError("");
    try {
      const response = await fetch(`${API}/api/v1/research/${taskId}`, { cache: "no-store" });
      if (!response.ok) throw new Error(`Unable to load saved task #${taskId}`);
      const reconstructed = buildReconstructedReport(await response.json());
      setResearchData(reconstructed);
      setQuery(reconstructed.ticker);
      setMarket(reconstructed.market || "NSE");
      setReportTab("all");
      loadHistory(
        {
          symbol: reconstructed.symbol,
          name: reconstructed.symbol,
          market: reconstructed.market || "NSE",
        },
        reconstructed.period || period
      );
      triggerToast(`Loaded Task #${taskId} (${reconstructed.symbol}) from SQLite`);
      setActiveNav("ai-research");
      document.getElementById("ai-research")?.scrollIntoView({ behavior: "smooth" });
    } catch (err) {
      setResearchError(err.message || "Failed to load saved report.");
    } finally {
      setResearchLoading(false);
    }
  };

  const deleteResearchTask = async (taskId) => {
    try {
      const response = await fetch(`${API}/api/v1/research/${taskId}`, { method: "DELETE" });
      if (!response.ok) throw new Error(`Unable to delete task #${taskId}`);
      if (researchData?.task_id === taskId) setResearchData(null);
      setComparedReports((prev) => prev.filter((r) => r.task_id !== taskId));
      triggerToast(`Deleted Task #${taskId} from SQLite`);
      await refreshDatabaseRecords(false, false);
    } catch (err) {
      setResearchError(err.message || "Failed to delete saved report.");
    }
  };

  const toggleCompareReports = async () => {
    if (compareOpen) {
      setCompareOpen(false);
      return;
    }
    setCompareOpen(true);
    setCompareLoading(true);
    try {
      const details = await Promise.all(
        savedHistory.slice(0, 4).map(async (row) => {
          const res = await fetch(`${API}/api/v1/research/${row.task_id}`, { cache: "no-store" });
          return res.ok ? buildReconstructedReport(await res.json()) : null;
        })
      );
      setComparedReports(details.filter(Boolean));
    } catch {
      setComparedReports([]);
    } finally {
      setCompareLoading(false);
    }
  };

  const firstSession = history.length ? history[0] : null;
  const latest = history.length ? history[history.length - 1] : null;
  const previous = history.length > 1 ? history[history.length - 2] : null;
  const activePoint = hoverIndex !== null && history[hoverIndex] ? history[hoverIndex] : latest;

  const dailyChange = latest && previous ? latest.close - previous.close : 0;
  const dailyChangePct = previous?.close ? (dailyChange / previous.close) * 100 : 0;
  const periodReturnPct =
    firstSession?.close && latest?.close
      ? ((latest.close - firstSession.close) / firstSession.close) * 100
      : 0;
  const isPeriodPositive = periodReturnPct >= 0;

  const chartGeometry = useMemo(() => {
    if (!history.length) return null;
    const values = history.map((item) => Number(item.close));
    const opens = history.map((item) => Number(item.open ?? item.close));
    const highs = history.map((item) => Number(item.high ?? item.close));
    const lows = history.map((item) => Number(item.low ?? item.close));
    const volumes = history.map((item) => Number(item.volume || 0));

    const periodHigh = Math.max(...highs);
    const periodLow = Math.min(...lows);
    const maxVol = Math.max(...volumes, 1);

    let peakIdx = 0;
    let troughIdx = 0;
    values.forEach((v, idx) => {
      if (v > values[peakIdx]) peakIdx = idx;
      if (v < values[troughIdx]) troughIdx = idx;
    });

    const sma20 = computeSMA(values, 20);
    const sma50 = computeSMA(values, 50);

    const allNumbers = [...highs, ...lows];
    if (showSmaOverlay) {
      sma20.forEach((v) => v != null && allNumbers.push(v));
      sma50.forEach((v) => v != null && allNumbers.push(v));
    }

    const min = Math.min(...allNumbers);
    const max = Math.max(...allNumbers);
    const range = max - min || 1;

    const leftPad = 74;
    const rightPad = 20;
    const topPad = 24;
    const priceH = 200;
    const volTop = 238;
    const volH = 46;
    const width = 880;
    const height = 296;
    const plotW = width - leftPad - rightPad;

    const yFromVal = (val) => topPad + priceH - ((val - min) / range) * priceH;
    const xFromIdx = (idx) => leftPad + (idx / Math.max(values.length - 1, 1)) * plotW;

    const coords = values.map((val, idx) => ({
      x: xFromIdx(idx),
      y: yFromVal(val),
      val,
    }));

    const linePoints = coords.map((p) => `${p.x},${p.y}`).join(" ");
    const baseY = topPad + priceH;
    const areaPoints = `${coords[0].x},${baseY} ${linePoints} ${coords[coords.length - 1].x},${baseY}`;

    const sma20Points = sma20
      .map((val, idx) => (val == null ? null : { x: xFromIdx(idx), y: yFromVal(val) }))
      .filter(Boolean)
      .map((p) => `${p.x},${p.y}`)
      .join(" ");

    const sma50Points = sma50
      .map((val, idx) => (val == null ? null : { x: xFromIdx(idx), y: yFromVal(val) }))
      .filter(Boolean)
      .map((p) => `${p.x},${p.y}`)
      .join(" ");

    const barWidth = Math.max(2, Math.min(8, (plotW / values.length) * 0.62));
    const candles = values.map((closeVal, idx) => {
      const openVal = opens[idx];
      const highVal = highs[idx];
      const lowVal = lows[idx];
      const x = xFromIdx(idx);
      const yOpen = yFromVal(openVal);
      const yClose = yFromVal(closeVal);
      const yHigh = yFromVal(highVal);
      const yLow = yFromVal(lowVal);
      const isUp = closeVal >= openVal;
      return {
        x,
        yHigh,
        yLow,
        bodyX: x - barWidth / 2,
        bodyY: Math.min(yOpen, yClose),
        bodyW: barWidth,
        bodyH: Math.max(1.5, Math.abs(yClose - yOpen)),
        isUp,
      };
    });

    const volumeBars = volumes.map((vol, idx) => {
      const h = (vol / maxVol) * volH;
      return {
        x: coords[idx].x - barWidth / 2,
        y: volTop + volH - h,
        width: barWidth,
        height: Math.max(1.5, h),
        isUp: idx === 0 ? true : values[idx] >= values[idx - 1],
      };
    });

    const yTicks = [0, 0.33, 0.66, 1].map((ratio) => ({
      y: topPad + priceH - ratio * priceH,
      value: min + ratio * range,
    }));

    return {
      coords,
      linePoints,
      areaPoints,
      sma20Points,
      sma50Points,
      candles,
      volumeBars,
      peakCoord: coords[peakIdx],
      troughCoord: coords[troughIdx],
      periodHigh,
      periodLow,
      yTicks,
      leftPad,
      plotW,
      topPad,
      baseY,
      volTop,
      volH,
      width,
      height,
    };
  }, [history, showSmaOverlay]);

  const handleChartMouseMove = (event) => {
    if (!chartGeometry || !history.length) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const relX = ((event.clientX - rect.left) / rect.width) * chartGeometry.width;
    const clampedX = Math.max(
      chartGeometry.leftPad,
      Math.min(chartGeometry.leftPad + chartGeometry.plotW, relX)
    );
    const ratio = (clampedX - chartGeometry.leftPad) / chartGeometry.plotW;
    setHoverIndex(Math.max(0, Math.min(history.length - 1, Math.round(ratio * (history.length - 1)))));
  };

  const formatPrice = (value) =>
    value == null || !Number.isFinite(Number(value))
      ? "—"
      : `₹${Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

  const formatMetric = (value, suffix = "") =>
    value == null || !Number.isFinite(Number(value))
      ? "N/A"
      : `${Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })}${suffix}`;

  const getBadgeTone = (label = "") => {
    const val = String(label).toLowerCase();
    if (["strong", "bullish", "moderately_bullish", "positive", "low", "undervalued", "completed"].includes(val)) {
      return "badge-good";
    }
    if (["weak", "bearish", "moderately_bearish", "negative", "high", "extreme", "overvalued", "overbought"].includes(val)) {
      return "badge-bad";
    }
    return "badge-neutral";
  };

  const rsiValue = Number(researchData?.technical?.indicators_snapshot?.rsi_14 ?? 50);
  const riskScoreValue = Number(researchData?.risk?.risk_score ?? 0);
  const sentimentScoreRaw = Number(researchData?.news?.sentiment_score ?? 0);
  const sentimentGaugePct = Math.max(4, Math.min(96, ((sentimentScoreRaw + 1) / 2) * 100));
  const confidencePct = Math.round((researchData?.report?.confidence_score || 0) * 100);
  const ringCircumference = 2 * Math.PI * 19;
  const ringOffset = ringCircumference - (confidencePct / 100) * ringCircumference;

  const getPillarScore = (rating = "", type = "fundamental") => {
    const val = String(rating).toLowerCase();
    if (type === "risk") return Math.max(12, Math.min(98, 100 - Number(riskScoreValue || 50)));
    if (["strong", "bullish", "positive"].includes(val)) return 88;
    if (["moderately_bullish"].includes(val)) return 74;
    if (["moderate", "neutral", "mixed"].includes(val)) return 56;
    if (["moderately_bearish"].includes(val)) return 38;
    if (["weak", "bearish", "negative"].includes(val)) return 24;
    return 52;
  };

  const filteredHistory = useMemo(() => {
    const term = historyFilter.trim().toLowerCase();
    if (!term) return savedHistory;
    return savedHistory.filter(
      (row) =>
        row.ticker.toLowerCase().includes(term) ||
        String(row.task_id).includes(term) ||
        (row.summary || "").toLowerCase().includes(term)
    );
  }, [savedHistory, historyFilter]);

  const midDate = history.length > 2 ? history[Math.floor(history.length / 2)]?.date : "";
  const strokeColor = isPeriodPositive ? "#10b981" : "#f43f5e";

  const hoverCoord = hoverIndex !== null && chartGeometry?.coords?.[hoverIndex] ? chartGeometry.coords[hoverIndex] : null;
  const tooltipX = hoverCoord
    ? hoverCoord.x > chartGeometry.width - 215
      ? hoverCoord.x - 202
      : hoverCoord.x + 14
    : 0;
  const tooltipY = hoverCoord ? Math.max(14, Math.min(chartGeometry.baseY - 98, hoverCoord.y - 44)) : 0;

  if (!currentUser) {
    return <LoginPage onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <div className="app">
      {toastMsg && <div className="floating-toast no-print">{toastMsg}</div>}

      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">M</div>
          <div>
            <h2>
              Market<span>Mind</span>
            </h2>
            <small>AI STOCK RESEARCH</small>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav>
          <a className={`nav-item ${activeNav === "dashboard" ? "active" : ""}`} href="#dashboard" onClick={() => setActiveNav("dashboard")}>
            <span>▦</span> Dashboard Overview
          </a>
          <a className={`nav-item ${activeNav === "search" ? "active" : ""}`} href="#search" onClick={() => setActiveNav("search")}>
            <span>⌕</span> Stock Search
          </a>
          <a className={`nav-item ${activeNav === "market-data" ? "active" : ""}`} href="#market-data" onClick={() => setActiveNav("market-data")}>
            <span>▥</span> Price Analytics
          </a>
          <a className={`nav-item ${activeNav === "ai-research" ? "active" : ""}`} href="#ai-research" onClick={() => setActiveNav("ai-research")}>
            <span>✦</span> AI Agents & Report
          </a>
          <a className={`nav-item ${activeNav === "saved-history" ? "active" : ""}`} href="#saved-history" onClick={() => setActiveNav("saved-history")}>
            <span>▤</span> SQLite History
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="engine-box">
            <span className="engine-tag">LANGGRAPH ENGINE</span>
            <p>4 Specialized Agents + Supervisor + Report Synthesizer</p>
          </div>
          <div className="backend-card">
            <span className={`status-dot ${health === "Connected" ? "online" : ""}`} />
            <div>
              <strong>Backend API</strong>
              <small>{health} · FastAPI v1</small>
            </div>
          </div>

          <div className="user-session-card">
            <div className="user-avatar">{currentUser.name?.[0]?.toUpperCase() || "A"}</div>
            <div className="user-meta">
              <strong>{currentUser.name}</strong>
              <small>{currentUser.email}</small>
            </div>
            <button type="button" className="logout-mini-btn" onClick={handleLogout} title="Sign Out">
              ⎋
            </button>
          </div>

          <small className="version">Multi-Agent Stock Research Analyst</small>
        </div>
      </aside>

      <main className="main-content" id="dashboard">
        <div className="indices-strip no-print">
          <span className="live-pulse-tag">● SYSTEM READY · {istClock} IST</span>
          <div className="indices-list tabular">
            {MARKET_INDICES.map((idx) => (
              <div key={idx.name} className="index-item">
                <span>{idx.name}</span>
                <strong>{idx.value}</strong>
                <em className="positive">{idx.delta}</em>
              </div>
            ))}
          </div>
        </div>

        <header className="topbar">
          <div>
            <div className="breadcrumb">Workspace / Multi-Agent Stock Research Analyst</div>
            <h1>Stock Market Dashboard</h1>
            <p>Search NSE/BSE stocks, inspect interactive technical overlays, and run 6-agent AI research.</p>
          </div>
          <div className="topbar-pills">
            <span className="exchange-pill">🇮🇳 NSE / BSE · IST</span>
            <div className="top-status">
              <span className={`status-dot ${health === "Connected" ? "online" : ""}`} />
              API {health}
            </div>
          </div>
        </header>

        <section className="welcome-banner">
          <div className="hero-left">
            <span className="eyebrow">MULTI-AGENT STOCK RESEARCH ANALYST</span>
            <h2>Welcome to MarketMind</h2>
            <p>
              Coordinated Fundamental, Technical, News Sentiment, Risk, Supervisor, and Report Generation Agents with SQLite persistence.
            </p>
            <div className="arch-flow-strip">
              <span className="node-sup">Supervisor Agent</span>
              <i>→</i>
              <span>Fundamental</span>
              <span>Technical</span>
              <span>News</span>
              <span>Risk</span>
              <i>→</i>
              <span className="node-rep">Consolidated Report + SQLite</span>
            </div>
          </div>

          <div className="hero-right no-print">
            <span className="hero-cta-label">INSTANT AI LAUNCH</span>
            <button
              className="hero-cta-btn"
              onClick={() => runMultiAgentResearch(selectedStock?.symbol || query, selectedStock?.market || market)}
              disabled={researchLoading}
            >
              {researchLoading ? "Orchestrating Agents..." : `✦ Analyze ${selectedStock?.symbol || query.toUpperCase() || "TCS.NS"}`}
            </button>
            <small>Runs all 6 agents & persists to database</small>
          </div>
        </section>

        <div className="ticker-ribbon no-print">
          <span className="ribbon-title">⚡ POPULAR STOCKS:</span>
          <div className="ribbon-items">
            {QUICK_TICKERS.map((item) => (
              <div key={item.label} className={`ribbon-card ${query.toUpperCase() === item.label ? "active" : ""}`}>
                <button type="button" className="ribbon-main-btn" onClick={() => handleQuickPick(item.label, false)}>
                  <strong>{item.label}</strong>
                  <span>{item.sector}</span>
                </button>
                <button
                  type="button"
                  className="ribbon-ai-btn"
                  onClick={() => handleQuickPick(item.label, true)}
                  disabled={researchLoading}
                  title={`Run 6-Agent AI Research on ${item.label}`}
                >
                  ✦ AI
                </button>
              </div>
            ))}
          </div>
        </div>

        <section className="stats-grid">
          <div className="stat-card accent-emerald">
            <span>Orchestrator Status</span>
            <strong className="stat-value">{health}</strong>
            <small>LangGraph StateGraph · 6 Agents</small>
          </div>
          <div className="stat-card accent-cyan">
            <span>Active Market</span>
            <strong className="stat-value">{market}</strong>
            <small>Indian Equities (NSE / BSE)</small>
          </div>
          <div className="stat-card accent-indigo">
            <span>Persisted Reports</span>
            <strong className="stat-value tabular">{savedHistory.length}</strong>
            <small>Saved in SQLite research_tasks</small>
          </div>
          <div className="stat-card accent-amber">
            <span>Tracked Watchlist</span>
            <strong className="stat-value tabular">{watchlist.length}</strong>
            <small>Saved in SQLite saved_stocks</small>
          </div>
        </section>

        <section className="panel search-panel" id="search">
          <div className="section-heading">
            <div>
              <h2>1. Stock Search & Discovery</h2>
              <p>Search NSE or BSE listed companies by name or symbol to inspect price action or trigger AI research.</p>
            </div>
            <span className="panel-badge">STEP 01 · DISCOVERY</span>
          </div>

          <form className="search-form" onSubmit={searchStocks}>
            <div className="search-input-wrap">
              <label htmlFor="stock-query">Company name or ticker symbol</label>
              <input
                id="stock-query"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Type TCS, RELIANCE, INFY, HDFCBANK, WIPRO..."
              />
            </div>

            <div className="market-select-wrap">
              <label htmlFor="market">Exchange</label>
              <select id="market" value={market} onChange={(e) => setMarket(e.target.value)}>
                <option value="NSE">NSE (National Stock Exchange)</option>
                <option value="BSE">BSE (Bombay Stock Exchange)</option>
              </select>
            </div>

            <button className="search-button" type="submit" disabled={loading}>
              {loading ? "Searching..." : "Search Stocks →"}
            </button>
          </form>

          {error && <div className="error-message">{error}</div>}
          {saveMessage && <div className="info-banner">{saveMessage}</div>}

          {stocks.length > 0 && (
            <div className="results-area">
              <div className="results-header">
                <h3>Matched Stocks ({stocks.length})</h3>
                <span className="muted-text">Click Run AI Research to launch all 6 agents</span>
              </div>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Ticker</th>
                      <th>Company Name</th>
                      <th>Market</th>
                      <th>Exchange</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stocks.map((stock) => (
                      <tr key={stock.symbol}>
                        <td className="symbol">{stock.symbol}</td>
                        <td className="company-cell">{stock.name}</td>
                        <td>
                          <span className="mini-pill badge-neutral">{stock.market}</span>
                        </td>
                        <td>{stock.exchange}</td>
                        <td>
                          <div className="action-group">
                            <button className="view-button" onClick={() => loadHistory(stock)}>
                              ▥ Load Chart
                            </button>
                            <button
                              className="ai-run-button"
                              onClick={() => handleFullStockAnalysis(stock)}
                              disabled={researchLoading}
                            >
                              {researchLoading ? "Running..." : "✦ Run AI Research"}
                            </button>
                            <button className="save-button" onClick={() => saveToWatchlist(stock.symbol, stock.market)}>
                              ★ Watchlist
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>

        <section className="panel history-panel" id="market-data">
          <div className="section-heading">
            <div>
              <h2>2. Interactive Price & Volume Analytics</h2>
              <p>
                {selectedStock
                  ? `${selectedStock.name} · ${selectedStock.symbol} (Move cursor across chart for daily OHLCV crosshair)`
                  : "Select any stock to inspect OHLCV price action and moving averages."}
              </p>
            </div>
            <div className="chart-controls-right">
              <div className="period-pills">
                <button
                  type="button"
                  className={`period-pill ${chartType === "area" ? "active" : ""}`}
                  onClick={() => setChartType("area")}
                >
                  Area
                </button>
                <button
                  type="button"
                  className={`period-pill ${chartType === "candles" ? "active" : ""}`}
                  onClick={() => setChartType("candles")}
                >
                  Candles
                </button>
              </div>

              <button
                type="button"
                className={`overlay-toggle ${showSmaOverlay ? "active" : ""}`}
                onClick={() => setShowSmaOverlay((prev) => !prev)}
              >
                {showSmaOverlay ? "✓ SMA 20 & 50" : "+ SMA 20 & 50"}
              </button>

              <div className="period-pills">
                {PERIOD_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    className={`period-pill ${period === opt.value ? "active" : ""}`}
                    onClick={() => handlePeriodChange(opt.value)}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {historyLoading && <div className="empty-state">Loading historical market sessions...</div>}

          {!historyLoading && !history.length && (
            <div className="empty-state">
              <div className="empty-icon">▥</div>
              <strong>No stock chart loaded yet</strong>
              <p>Click any ticker in the Popular Stocks bar above or search and click Load Chart.</p>
            </div>
          )}

          {!historyLoading && history.length > 0 && chartGeometry && (
            <>
              <div className="price-overview">
                <div>
                  <span>
                    {hoverIndex !== null ? `Session Inspector · ${activePoint?.date}` : `Latest Close · ${latest?.date}`}
                  </span>
                  <h3 className="tabular">{formatPrice(activePoint?.close)}</h3>
                  <div className="change-row">
                    <small className={dailyChange >= 0 ? "positive" : "negative"}>
                      1D: {dailyChange >= 0 ? "▲" : "▼"} {formatPrice(Math.abs(dailyChange))} ({dailyChangePct.toFixed(2)}%)
                    </small>
                    <span className="sep">·</span>
                    <small className={isPeriodPositive ? "positive" : "negative"}>
                      {period.toUpperCase()} Return: {isPeriodPositive ? "+" : ""}
                      {periodReturnPct.toFixed(2)}%
                    </small>
                  </div>
                </div>

                <div className="price-details tabular">
                  <div className="ohlc-box">
                    <span>Open</span>
                    <strong>{formatPrice(activePoint?.open)}</strong>
                  </div>
                  <div className="ohlc-box">
                    <span>High</span>
                    <strong>{formatPrice(activePoint?.high)}</strong>
                  </div>
                  <div className="ohlc-box">
                    <span>Low</span>
                    <strong>{formatPrice(activePoint?.low)}</strong>
                  </div>
                  <div className="ohlc-box">
                    <span>{period.toUpperCase()} Range</span>
                    <strong>
                      {formatPrice(chartGeometry.periodLow)} – {formatPrice(chartGeometry.periodHigh)}
                    </strong>
                  </div>
                  <div className="ohlc-box">
                    <span>Volume</span>
                    <strong>{Number(activePoint?.volume || 0).toLocaleString("en-IN")}</strong>
                  </div>
                </div>
              </div>

              <div className="chart-legend">
                <span>
                  <i className="legend-line" style={{ background: strokeColor }} />
                  {chartType === "candles" ? "OHLC Candles" : "Close Price"}
                </span>
                {showSmaOverlay && (
                  <>
                    <span>
                      <i className="legend-line" style={{ background: "#38bdf8" }} />
                      SMA 20
                    </span>
                    <span>
                      <i className="legend-line" style={{ background: "#f59e0b" }} />
                      SMA 50
                    </span>
                  </>
                )}
                <span>
                  <i className="legend-line" style={{ background: "#475569" }} />
                  Daily Volume Bars
                </span>
              </div>

              <div className="chart-container">
                <svg
                  viewBox={`0 0 ${chartGeometry.width} ${chartGeometry.height}`}
                  preserveAspectRatio="none"
                  role="img"
                  aria-label="Interactive historical price and volume chart"
                  onMouseMove={handleChartMouseMove}
                  onMouseLeave={() => setHoverIndex(null)}
                >
                  <defs>
                    <linearGradient id="priceAreaGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={strokeColor} stopOpacity="0.34" />
                      <stop offset="100%" stopColor={strokeColor} stopOpacity="0.0" />
                    </linearGradient>
                  </defs>

                  {chartGeometry.yTicks.map((tick, i) => (
                    <g key={i}>
                      <line x1={chartGeometry.leftPad} y1={tick.y} x2={chartGeometry.width - 20} y2={tick.y} stroke="#1e2d44" strokeDasharray="4 4" />
                      <text x={chartGeometry.leftPad - 9} y={tick.y + 4} textAnchor="end" fill="#7e92b0" fontSize="10">
                        ₹{Math.round(tick.value).toLocaleString("en-IN")}
                      </text>
                    </g>
                  ))}

                  <line x1={chartGeometry.leftPad} y1={chartGeometry.volTop - 6} x2={chartGeometry.width - 20} y2={chartGeometry.volTop - 6} stroke="#1e2d44" />
                  <text x={chartGeometry.leftPad - 9} y={chartGeometry.volTop + 14} textAnchor="end" fill="#647896" fontSize="9">
                    VOL
                  </text>

                  {chartGeometry.volumeBars.map((bar, idx) => (
                    <rect
                      key={idx}
                      x={bar.x}
                      y={bar.y}
                      width={bar.width}
                      height={bar.height}
                      fill={bar.isUp ? "rgba(16, 185, 129, 0.36)" : "rgba(244, 63, 94, 0.36)"}
                      rx="1"
                    />
                  ))}

                  {chartType === "area" ? (
                    <>
                      <polygon points={chartGeometry.areaPoints} fill="url(#priceAreaGrad)" />
                      <polyline points={chartGeometry.linePoints} fill="none" stroke={strokeColor} strokeWidth="2.8" strokeLinejoin="round" strokeLinecap="round" />
                    </>
                  ) : (
                    chartGeometry.candles.map((c, idx) => (
                      <g key={idx}>
                        <line x1={c.x} y1={c.yHigh} x2={c.x} y2={c.yLow} stroke={c.isUp ? "#10b981" : "#f43f5e"} strokeWidth="1.2" />
                        <rect
                          x={c.bodyX}
                          y={c.bodyY}
                          width={c.bodyW}
                          height={c.bodyH}
                          fill={c.isUp ? "#10b981" : "#f43f5e"}
                          rx="1"
                        />
                      </g>
                    ))
                  )}

                  {showSmaOverlay && chartGeometry.sma50Points && (
                    <polyline points={chartGeometry.sma50Points} fill="none" stroke="#f59e0b" strokeWidth="1.6" strokeDasharray="5 3" strokeLinejoin="round" />
                  )}

                  {showSmaOverlay && chartGeometry.sma20Points && (
                    <polyline points={chartGeometry.sma20Points} fill="none" stroke="#38bdf8" strokeWidth="1.7" strokeLinejoin="round" />
                  )}

                  {chartGeometry.peakCoord && <circle cx={chartGeometry.peakCoord.x} cy={chartGeometry.peakCoord.y} r="3.5" fill="#10b981" />}
                  {chartGeometry.troughCoord && <circle cx={chartGeometry.troughCoord.x} cy={chartGeometry.troughCoord.y} r="3.5" fill="#f43f5e" />}

                  {hoverCoord && activePoint && (
                    <g>
                      <line x1={hoverCoord.x} y1={chartGeometry.topPad} x2={hoverCoord.x} y2={chartGeometry.volTop + chartGeometry.volH} stroke="#60a5fa" strokeWidth="1.2" strokeDasharray="3 3" />
                      <circle cx={hoverCoord.x} cy={hoverCoord.y} r="5.5" fill={strokeColor} stroke="#050914" strokeWidth="2.2" />
                      <g transform={`translate(${tooltipX}, ${tooltipY})`}>
                        <rect width="188" height="86" rx="8" fill="#091324" stroke="#3b5a87" strokeWidth="1" />
                        <text x="10" y="18" fill="#7dd3fc" fontSize="10" fontWeight="700">{activePoint.date}</text>
                        <text x="10" y="35" fill="#f8fafc" fontSize="11" fontWeight="700">Close: {formatPrice(activePoint.close)}</text>
                        <text x="10" y="51" fill="#94a3b8" fontSize="9.5">H: {formatPrice(activePoint.high)} · L: {formatPrice(activePoint.low)}</text>
                        <text x="10" y="67" fill="#94a3b8" fontSize="9.5">Vol: {Number(activePoint.volume || 0).toLocaleString("en-IN")}</text>
                      </g>
                    </g>
                  )}
                </svg>
              </div>

              <div className="chart-footer tabular">
                <span>Start: {history[0]?.date}</span>
                {midDate && <span>Mid: {midDate}</span>}
                <span>{history.length} Trading Sessions</span>
                <span>Latest: {latest?.date}</span>
              </div>
            </>
          )}
        </section>

        <section className="panel ai-panel" id="ai-research">
          <div className="section-heading">
            <div>
              <h2>3. Multi-Agent AI Research & Consolidated Report</h2>
              <p>LangGraph Supervisor orchestrates Fundamental, Technical, News, Risk & Report Agents and saves results to SQLite.</p>
            </div>
            <button
              className="ai-run-button large"
              onClick={() => runMultiAgentResearch(selectedStock?.symbol || query, selectedStock?.market || market)}
              disabled={researchLoading}
            >
              {researchLoading ? "Running 6 Agents..." : `✦ Analyze ${selectedStock?.symbol || query.toUpperCase() || "Stock"}`}
            </button>
          </div>

          {researchError && <div className="error-message">{researchError}</div>}

          {researchLoading && (
            <div className="pipeline-loader-card">
              <div className="loader-head">
                <span className="pulse-dot" />
                <strong>Supervisor Agent Orchestrating LangGraph StateGraph...</strong>
              </div>
              <div className="pipeline-steps-grid">
                {PIPELINE_STEPS.map((step, idx) => (
                  <div
                    key={step}
                    className={`pipeline-step ${idx < pipelineStepIndex ? "done" : idx === pipelineStepIndex ? "active" : ""}`}
                  >
                    <span>{idx < pipelineStepIndex ? "✓" : idx === pipelineStepIndex ? "●" : "○"}</span>
                    <small>{step}</small>
                  </div>
                ))}
              </div>
            </div>
          )}

          {!researchLoading && !researchData && (
            <div className="empty-state">
              <div className="empty-icon">✦</div>
              <strong>No AI Research Report Generated Yet</strong>
              <p>Click Analyze {query.toUpperCase() || "TCS"} above or click Run AI Research on any search result.</p>
            </div>
          )}

          {!researchLoading && researchData && (
            <div className="research-workspace">
              <div className="report-tabs-bar no-print">
                {REPORT_TABS.map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    className={`report-tab-btn ${reportTab === tab.id ? "active" : ""}`}
                    onClick={() => setReportTab(tab.id)}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              {(reportTab === "all" || reportTab === "executive" || reportTab === "trace" || reportTab === "markdown") && (
                <div className="executive-card">
                  <div className="exec-header">
                    <div className="exec-title-block">
                      <div className="confidence-ring-wrap" title={`Model Confidence: ${confidencePct}%`}>
                        <svg width="48" height="48" viewBox="0 0 48 48">
                          <circle cx="24" cy="24" r="19" fill="none" stroke="#1f314d" strokeWidth="4" />
                          <circle
                            cx="24"
                            cy="24"
                            r="19"
                            fill="none"
                            stroke="#10b981"
                            strokeWidth="4"
                            strokeDasharray={ringCircumference}
                            strokeDashoffset={ringOffset}
                            strokeLinecap="round"
                            transform="rotate(-90 24 24)"
                          />
                        </svg>
                        <span className="tabular">{confidencePct}%</span>
                      </div>

                      <div>
                        <div className="exec-badges">
                          <span className="db-pill tabular">SQLite Task #{researchData.task_id ?? "Live"}</span>
                          <span className="badge badge-neutral">LangGraph StateGraph</span>
                          <span className={`badge ${getBadgeTone(researchData.report?.overall_stance)}`}>
                            Stance: {String(researchData.report?.overall_stance || "neutral").replace(/_/g, " ").toUpperCase()}
                          </span>
                        </div>
                        <h3>Executive Research Report · {researchData.symbol}</h3>
                      </div>
                    </div>

                    <div className="action-group no-print">
                      <button
                        className="view-button"
                        onClick={() => {
                          navigator.clipboard?.writeText(researchData.report?.executive_summary || "");
                          setCopiedSummary(true);
                          triggerToast("Executive summary copied to clipboard!");
                          setTimeout(() => setCopiedSummary(false), 2000);
                        }}
                      >
                        {copiedSummary ? "✓ Copied!" : "⎘ Copy Summary"}
                      </button>
                      <button className="view-button" onClick={() => window.print()}>
                        🖨 Print / PDF
                      </button>
                      <button
                        className="ai-run-button"
                        onClick={() => {
                          const blob = new Blob([researchData.report?.report_markdown || ""], { type: "text/markdown;charset=utf-8" });
                          const url = URL.createObjectURL(blob);
                          const link = document.createElement("a");
                          link.href = url;
                          link.download = `${researchData.symbol}_Research_Report.md`;
                          link.click();
                          URL.revokeObjectURL(url);
                        }}
                      >
                        ⬇ Download .MD
                      </button>
                    </div>
                  </div>

                  <div className="consensus-strip">
                    <div className="consensus-item">
                      <span>Fundamental Agent</span>
                      <strong className={getBadgeTone(researchData.fundamental?.fundamental_rating)}>
                        {researchData.fundamental?.fundamental_rating?.toUpperCase() || "N/A"}
                      </strong>
                      <div className="mini-bar-track">
                        <div className="mini-bar-fill fill-cyan" style={{ width: `${getPillarScore(researchData.fundamental?.fundamental_rating)}%` }} />
                      </div>
                    </div>
                    <div className="consensus-item">
                      <span>Technical Agent</span>
                      <strong className={getBadgeTone(researchData.technical?.trend_signal)}>
                        {researchData.technical?.trend_signal?.toUpperCase() || "N/A"}
                      </strong>
                      <div className="mini-bar-track">
                        <div className="mini-bar-fill fill-emerald" style={{ width: `${getPillarScore(researchData.technical?.trend_signal)}%` }} />
                      </div>
                    </div>
                    <div className="consensus-item">
                      <span>News Sentiment Agent</span>
                      <strong className={getBadgeTone(researchData.news?.overall_sentiment)}>
                        {researchData.news?.overall_sentiment?.toUpperCase() || "N/A"}
                      </strong>
                      <div className="mini-bar-track">
                        <div className="mini-bar-fill fill-violet" style={{ width: `${getPillarScore(researchData.news?.overall_sentiment)}%` }} />
                      </div>
                    </div>
                    <div className="consensus-item">
                      <span>Risk & Conflict Agent</span>
                      <strong className={`tabular ${getBadgeTone(researchData.risk?.overall_risk_level)}`}>
                        {researchData.risk?.overall_risk_level?.toUpperCase() || "N/A"} ({riskScoreValue}/100)
                      </strong>
                      <div className="mini-bar-track">
                        <div className="mini-bar-fill fill-amber" style={{ width: `${getPillarScore("", "risk")}%` }} />
                      </div>
                    </div>
                  </div>

                  {(reportTab === "all" || reportTab === "executive") && (
                    <>
                      <p className="exec-summary">{researchData.report?.executive_summary}</p>
                      <div className="two-col-grid">
                        <div className="sub-box">
                          <h4>Key Strengths</h4>
                          {researchData.report?.key_strengths?.length ? (
                            <ul className="bullet-list good-list">
                              {researchData.report.key_strengths.map((item, idx) => (
                                <li key={idx}>{item}</li>
                              ))}
                            </ul>
                          ) : (
                            <p className="muted-text">No major bullish strengths flagged.</p>
                          )}
                        </div>
                        <div className="sub-box">
                          <h4>Key Risks & Conflicts</h4>
                          {researchData.report?.key_risks?.length ? (
                            <ul className="bullet-list bad-list">
                              {researchData.report.key_risks.map((item, idx) => (
                                <li key={idx}>{item}</li>
                              ))}
                            </ul>
                          ) : (
                            <p className="muted-text">No elevated risks flagged.</p>
                          )}
                        </div>
                      </div>
                    </>
                  )}

                  {(reportTab === "all" || reportTab === "trace") && (
                    <>
                      {researchData.execution_trace?.length > 0 && (
                        <div className="trace-box">
                          <span className="trace-title">LANGGRAPH SUPERVISOR EXECUTION TRACE</span>
                          <div className="trace-steps">
                            {researchData.execution_trace.map((step, i) => (
                              <span key={i} className="trace-chip">
                                {i + 1}. {step}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {researchData.report?.citations?.length > 0 && (
                        <div className="trace-box" style={{ marginTop: "12px" }}>
                          <span className="trace-title">
                            VERIFIED SOURCES, LINKS & TIMESTAMPS ({researchData.report.citations.length})
                          </span>
                          <ul className="news-list">
                            {researchData.report.citations.map((cit, idx) => (
                              <li key={idx}>
                                <span className="mini-pill badge-neutral">{cit.publisher}</span>
                                <a href={cit.url} target="_blank" rel="noreferrer">{cit.title}</a>
                                <span className="muted-text"> · {cit.timestamp}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {researchData.report?.limitations?.length > 0 && (
                        <div className="limitations-box">
                          <span className="trace-title">DATA LIMITATIONS & ANALYTICAL SCOPE</span>
                          <ul className="bullet-list">
                            {researchData.report.limitations.map((lim, idx) => (
                              <li key={idx}>{lim}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </>
                  )}

                  {reportTab === "markdown" && (
                    <pre className="markdown-viewer">{researchData.report?.report_markdown}</pre>
                  )}
                </div>
              )}

              {(reportTab === "all" || reportTab === "agents") && (
                <div className="agents-grid">
                  {researchData.fundamental && (
                    <div className="agent-card card-fundamental">
                      <div className="agent-card-top">
                        <div>
                          <span className="agent-role">AGENT 1 · FUNDAMENTALS</span>
                          <h4>Fundamental Analysis Agent</h4>
                        </div>
                        <span className={`badge ${getBadgeTone(researchData.fundamental.fundamental_rating)}`}>
                          {researchData.fundamental.fundamental_rating.replace(/_/g, " ").toUpperCase()}
                        </span>
                      </div>
                      <div className="mini-metrics tabular">
                        <div>
                          <span>Valuation</span>
                          <strong>{researchData.fundamental.valuation_view.replace(/_/g, " ")}</strong>
                        </div>
                        <div>
                          <span>P/E Ratio</span>
                          <strong>{formatMetric(researchData.fundamental.metrics_snapshot?.trailing_pe, "x")}</strong>
                        </div>
                        <div>
                          <span>ROE</span>
                          <strong>{formatMetric(researchData.fundamental.metrics_snapshot?.roe_pct, "%")}</strong>
                        </div>
                        <div>
                          <span>Profit Margin</span>
                          <strong>{formatMetric(researchData.fundamental.metrics_snapshot?.profit_margin_pct, "%")}</strong>
                        </div>
                      </div>
                      <p className="agent-summary">{researchData.fundamental.summary}</p>
                      <ul className="bullet-list">
                        {researchData.fundamental.key_findings?.slice(0, 4).map((f, i) => <li key={i}>{f}</li>)}
                      </ul>
                    </div>
                  )}

                  {researchData.technical && (
                    <div className="agent-card card-technical">
                      <div className="agent-card-top">
                        <div>
                          <span className="agent-role">AGENT 2 · PRICE & MOMENTUM</span>
                          <h4>Technical Analysis Agent</h4>
                        </div>
                        <span className={`badge ${getBadgeTone(researchData.technical.trend_signal)}`}>
                          {researchData.technical.trend_signal.toUpperCase()}
                        </span>
                      </div>
                      <div className="mini-metrics tabular">
                        <div>
                          <span>Momentum</span>
                          <strong>{researchData.technical.momentum_state}</strong>
                        </div>
                        <div>
                          <span>RSI (14)</span>
                          <strong>{formatMetric(researchData.technical.indicators_snapshot?.rsi_14)}</strong>
                        </div>
                        <div>
                          <span>SMA 20</span>
                          <strong>{formatPrice(researchData.technical.indicators_snapshot?.sma_20)}</strong>
                        </div>
                        <div>
                          <span>SMA 50</span>
                          <strong>{formatPrice(researchData.technical.indicators_snapshot?.sma_50)}</strong>
                        </div>
                      </div>
                      <div className="gauge-wrap">
                        <div className="gauge-labels tabular">
                          <span>Oversold (&lt;30)</span>
                          <span>RSI-14: {rsiValue.toFixed(1)}</span>
                          <span>Overbought (&gt;70)</span>
                        </div>
                        <div className="gauge-track rsi-track">
                          <div className="gauge-marker" style={{ left: `${Math.max(4, Math.min(96, rsiValue))}%` }} />
                        </div>
                      </div>
                      <p className="agent-summary">{researchData.technical.summary}</p>
                      <ul className="bullet-list">
                        {researchData.technical.key_findings?.slice(0, 4).map((f, i) => <li key={i}>{f}</li>)}
                      </ul>
                    </div>
                  )}

                  {researchData.news && (
                    <div className="agent-card card-news">
                      <div className="agent-card-top">
                        <div>
                          <span className="agent-role">AGENT 3 · NEWS SENTIMENT</span>
                          <h4>News & Sentiment Agent</h4>
                        </div>
                        <span className={`badge ${getBadgeTone(researchData.news.overall_sentiment)}`}>
                          {researchData.news.overall_sentiment.replace(/_/g, " ").toUpperCase()}
                        </span>
                      </div>
                      <div className="mini-metrics tabular">
                        <div>
                          <span>Score</span>
                          <strong>{researchData.news.sentiment_score}</strong>
                        </div>
                        <div>
                          <span>Positive</span>
                          <strong>{researchData.news.article_counts?.positive ?? 0}</strong>
                        </div>
                        <div>
                          <span>Negative</span>
                          <strong>{researchData.news.article_counts?.negative ?? 0}</strong>
                        </div>
                        <div>
                          <span>Neutral</span>
                          <strong>{researchData.news.article_counts?.neutral ?? 0}</strong>
                        </div>
                      </div>
                      <div className="gauge-wrap">
                        <div className="gauge-labels tabular">
                          <span>Bearish (-1.0)</span>
                          <span>Polarity: {sentimentScoreRaw > 0 ? `+${sentimentScoreRaw}` : sentimentScoreRaw}</span>
                          <span>Bullish (+1.0)</span>
                        </div>
                        <div className="gauge-track sentiment-track">
                          <div className="gauge-marker" style={{ left: `${sentimentGaugePct}%` }} />
                        </div>
                      </div>
                      <p className="agent-summary">{researchData.news.summary}</p>
                      {researchData.news.analyzed_articles?.length > 0 ? (
                        <ul className="news-list">
                          {researchData.news.analyzed_articles.slice(0, 3).map((art, i) => (
                            <li key={i}>
                              <span className={`mini-pill ${getBadgeTone(art.sentiment)}`}>{art.sentiment}</span>
                              {art.url ? <a href={art.url} target="_blank" rel="noreferrer">{art.title}</a> : <span>{art.title}</span>}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className="muted-text">No recent news articles returned.</p>
                      )}
                    </div>
                  )}

                  {researchData.risk && (
                    <div className="agent-card card-risk">
                      <div className="agent-card-top">
                        <div>
                          <span className="agent-role">AGENT 4 · RISK & CONFLICTS</span>
                          <h4>Risk Analysis Agent</h4>
                        </div>
                        <span className={`badge tabular ${getBadgeTone(researchData.risk.overall_risk_level)}`}>
                          {researchData.risk.overall_risk_level.toUpperCase()} RISK ({riskScoreValue}/100)
                        </span>
                      </div>
                      <div className="mini-metrics tabular">
                        <div>
                          <span>Risk Score</span>
                          <strong>{riskScoreValue} / 100</strong>
                        </div>
                        <div>
                          <span>Volatility</span>
                          <strong>{formatMetric(researchData.risk.volatility_pct, "%")}</strong>
                        </div>
                        <div>
                          <span>Max Drawdown</span>
                          <strong>{formatMetric(researchData.risk.max_drawdown_pct, "%")}</strong>
                        </div>
                        <div>
                          <span>Conflicts</span>
                          <strong>{researchData.risk.conflicts_detected?.length ?? 0}</strong>
                        </div>
                      </div>
                      <div className="gauge-wrap">
                        <div className="gauge-labels tabular">
                          <span>Low Risk</span>
                          <span>Score: {riskScoreValue}/100</span>
                          <span>High Risk</span>
                        </div>
                        <div className="gauge-track risk-track">
                          <div className="gauge-marker" style={{ left: `${Math.max(4, Math.min(96, riskScoreValue))}%` }} />
                        </div>
                      </div>
                      <p className="agent-summary">{researchData.risk.summary}</p>
                      <ul className="bullet-list">
                        {researchData.risk.key_findings?.slice(0, 4).map((f, i) => <li key={i}>{f}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </section>

        <section className="panel no-print" id="saved-history">
          <div className="section-heading">
            <div>
              <h2>4. Saved Research History & Watchlist (SQLite Database)</h2>
              <p>Permanent records stored in research_tasks, agent_results, research_reports & saved_stocks tables.</p>
            </div>
            <div className="action-group">
              {savedHistory.length >= 2 && (
                <button type="button" className="ai-run-button" onClick={toggleCompareReports}>
                  {compareOpen ? "✕ Close Comparison" : "⇄ Compare Saved Reports"}
                </button>
              )}
              <button
                type="button"
                className="view-button"
                onClick={() => refreshDatabaseRecords(false, true)}
                disabled={dbRefreshing}
              >
                {dbRefreshing ? "↻ Refreshing..." : "↻ Refresh DB Records"}
              </button>
            </div>
          </div>

          {dbStatusMsg && <div className="info-banner" style={{ marginBottom: "16px" }}>{dbStatusMsg}</div>}

          {compareOpen && (
            <div className="compare-box">
              <div className="compare-head">
                <h4>Side-by-Side Multi-Stock Comparison Matrix</h4>
                <small>Comparing latest persisted SQLite reports</small>
              </div>
              {compareLoading ? (
                <p className="muted-text">Loading agent metrics from SQLite...</p>
              ) : (
                <div className="table-scroll">
                  <table className="tabular">
                    <thead>
                      <tr>
                        <th>Metric</th>
                        {comparedReports.map((rep) => (
                          <th key={rep.task_id} className="symbol">
                            #{rep.task_id} · {rep.symbol}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <td>Overall Stance</td>
                        {comparedReports.map((rep) => (
                          <td key={rep.task_id}>
                            <span className={`mini-pill ${getBadgeTone(rep.report?.overall_stance)}`}>
                              {rep.report?.overall_stance}
                            </span>
                          </td>
                        ))}
                      </tr>
                      <tr>
                        <td>Confidence</td>
                        {comparedReports.map((rep) => (
                          <td key={rep.task_id}>{Math.round((rep.report?.confidence_score || 0) * 100)}%</td>
                        ))}
                      </tr>
                      <tr>
                        <td>Fundamental Rating</td>
                        {comparedReports.map((rep) => (
                          <td key={rep.task_id}>{rep.fundamental?.fundamental_rating || "N/A"}</td>
                        ))}
                      </tr>
                      <tr>
                        <td>P/E Ratio · ROE</td>
                        {comparedReports.map((rep) => (
                          <td key={rep.task_id}>
                            {formatMetric(rep.fundamental?.metrics_snapshot?.trailing_pe, "x")} ·{" "}
                            {formatMetric(rep.fundamental?.metrics_snapshot?.roe_pct, "%")}
                          </td>
                        ))}
                      </tr>
                      <tr>
                        <td>Technical Trend · RSI</td>
                        {comparedReports.map((rep) => (
                          <td key={rep.task_id}>
                            {rep.technical?.trend_signal || "N/A"} ·{" "}
                            {formatMetric(rep.technical?.indicators_snapshot?.rsi_14)}
                          </td>
                        ))}
                      </tr>
                      <tr>
                        <td>Risk Score</td>
                        {comparedReports.map((rep) => (
                          <td key={rep.task_id}>
                            {rep.risk?.risk_score ?? "N/A"} / 100 ({rep.risk?.overall_risk_level})
                          </td>
                        ))}
                      </tr>
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {watchlist.length > 0 && (
            <div className="watchlist-bar">
              <span className="watchlist-label">Saved Watchlist (Click to Run AI Research):</span>
              {watchlist.map((item) => (
                <button
                  key={item.saved_stock_id}
                  className="watchlist-chip"
                  onClick={() => {
                    const mkt = item.ticker.endsWith(".BO") ? "BSE" : "NSE";
                    loadHistory({ symbol: item.ticker, name: item.ticker, market: mkt }, period);
                    runMultiAgentResearch(item.ticker, mkt);
                    document.getElementById("ai-research")?.scrollIntoView({ behavior: "smooth" });
                  }}
                >
                  ★ {item.ticker}
                </button>
              ))}
            </div>
          )}

          {savedHistory.length > 0 && (
            <div className="history-filter-row">
              <input
                type="text"
                value={historyFilter}
                onChange={(e) => setHistoryFilter(e.target.value)}
                placeholder="Filter saved reports by ticker, task ID, or keyword..."
              />
              <span className="muted-text tabular">
                Showing {filteredHistory.length} of {savedHistory.length} records
              </span>
            </div>
          )}

          {savedHistory.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">▤</div>
              <strong>No Saved Research Tasks in SQLite Yet</strong>
              <p>Run AI Research on any stock above to persist results into the database.</p>
            </div>
          ) : (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Task ID</th>
                    <th>Ticker</th>
                    <th>Market</th>
                    <th>Period</th>
                    <th>Status</th>
                    <th>Report Summary</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredHistory.map((row) => (
                    <tr key={row.task_id}>
                      <td className="symbol tabular">#{row.task_id}</td>
                      <td className="symbol">{row.ticker}</td>
                      <td>{row.market}</td>
                      <td>{row.period}</td>
                      <td>
                        <span className={`mini-pill ${getBadgeTone(row.status)}`}>{row.status}</span>
                      </td>
                      <td className="summary-cell">{row.summary || "—"}</td>
                      <td>
                        <div className="action-group">
                          <button className="view-button" onClick={() => loadSavedResearchTask(row.task_id)}>
                            Load Report
                          </button>
                          <button className="delete-button" onClick={() => deleteResearchTask(row.task_id)}>
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <footer className="no-print">
          <span>© 2026 MarketMind · Multi-Agent Stock Research Analyst</span>
          <span>Powered by FastAPI, LangGraph, SQLite & React</span>
        </footer>
      </main>
    </div>
  );
}

export default App;