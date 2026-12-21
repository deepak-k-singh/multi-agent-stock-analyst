# MarketMind — Autonomous Multi-Agent Stock Research Platform

MarketMind is a full-stack AI equity research platform for **NSE & BSE** stocks. It uses a **LangGraph 6-agent pipeline** (Supervisor, Fundamental, Technical, News Sentiment, Risk, and Report Synthesizer) backed by **FastAPI** and **SQLite** to generate structured research reports with persistent history.

## Live Links
- **Live Frontend (Vercel):** https://multi-agent-stock-analyst.vercel.app
- **Live Backend API (Render):** https://multi-agent-stock-analyst.onrender.com
- **API Documentation (Swagger UI):** https://multi-agent-stock-analyst.onrender.com/docs

## Tech Stack
- **Frontend:** React.js (Vite), JavaScript, CSS
- **Backend:** FastAPI, Python, Uvicorn
- **Multi-Agent Orchestration:** LangGraph (`StateGraph` — 6 coordinated agents)
- **Database:** SQLite (`research_tasks`, `saved_stocks`)
- **Testing & Deployment:** `pytest`, `httpx`, Vercel, Render

## Key Features
- Search NSE/BSE tickers (e.g., `TCS.NS`, `WIPRO.NS`, `RELIANCE.NS`, `INFY.NS`)
- Run coordinated 6-agent AI equity analysis with one click
- Persistent SQLite history for generated research reports and watchlists
- Automated REST API testing with `pytest` and `httpx`
- Production CORS & environment-based configuration (`VITE_API_URL`, `FRONTEND_URL`)

## Local Setup

### 1. Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

## Running Tests
```bash
cd backend
python -m pytest -v
```

## Docker & PostgreSQL Setup
To run the full stack locally with PostgreSQL using Docker Compose:
```bash
docker compose up --build
```
- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **PostgreSQL:** `localhost:5432` (database: `marketmind`)

## CI/CD (GitHub Actions)
Every push and pull request to `main` automatically runs the backend test suite (`python -m pytest -v`) via `.github/workflows/ci.yml`.
