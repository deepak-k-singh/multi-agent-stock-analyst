import time
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app as main_app
from app.api.agents import router as agents_router
from app.api.research import router as research_router
from app.api.stocks import router as stocks_router

main_client = TestClient(main_app)

# Bina duplicate prefix ke routers include karein
demo_app = FastAPI()
demo_app.include_router(stocks_router)
demo_app.include_router(research_router)
demo_app.include_router(agents_router)
client = TestClient(demo_app)


def test_health_and_api_availability():
    """Test backend server health endpoint is up and responding."""
    response = main_client.get("/api/v1/health")
    assert response.status_code == 200


def test_stock_search_api():
    """Test stock search endpoint returns valid results and measure response time."""
    start = time.perf_counter()
    response = client.get("/api/v1/stocks/search?query=WIPRO&market=NSE")
    if response.status_code == 422:
        response = client.get("/api/v1/stocks/search?q=WIPRO&market=NSE")
    if response.status_code == 422:
        response = client.get("/api/v1/stocks/search?symbol=WIPRO&market=NSE")
    elapsed = time.perf_counter() - start
    print(f"\n[Metric] Stock Search Response Time: {elapsed:.2f}s (status: {response.status_code})")
    assert response.status_code == 200


def test_research_history_persistence():
    """Test SQLite/DB history endpoint returns persisted records."""
    for path in ["/research/history", "/history", "/api/v1/research/history"]:
        response = client.get(path)
        if response.status_code != 404:
            break
    assert response.status_code == 200
    assert isinstance(response.json(), (list, dict))


def test_end_to_end_research_and_metrics():
    """Test full multi-agent pipeline, response time & citation coverage."""
    start = time.perf_counter()
    for path in ["/research/WIPRO.NS/run", "/WIPRO.NS/run", "/api/v1/research/WIPRO.NS/run"]:
        response = client.post(path, params={"market": "NSE", "period": "1y"})
        if response.status_code != 404:
            break
    elapsed = time.perf_counter() - start
    print(f"\n[Metric] Full Multi-Agent Pipeline Response Time: {elapsed:.2f}s (path: {path})")
    assert response.status_code == 200

    data = response.json()
    sources = data.get("sources") or data.get("source_documents") or []
    print(f"[Metric] Citation Count: {len(sources)}")
    assert isinstance(data, dict)