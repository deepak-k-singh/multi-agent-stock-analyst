from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.agents import router as agent_router
from app.api.research import router as research_router
from app.api.stocks import router as stock_router

app = FastAPI(
    title="Multi-Agent Stock Research Analyst",
    description="AI-powered stock research platform for NSE and BSE markets.",
    version="3.0.0"
)

# Enable frontend-backend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://multi-agent-stock-analyst.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Multi-Agent Stock Research Analyst",
        "project": "Multi-Agent Stock Research Analyst",
        "markets": ["NSE", "BSE"],
        "status": "Running Successfully"
    }


@app.get("/api/v1/health")
def health_check():
    return {
        "status": "healthy",
        "backend": "FastAPI",
        "message": "Backend is working correctly"
    }


app.include_router(stock_router)
app.include_router(agent_router)
app.include_router(research_router)