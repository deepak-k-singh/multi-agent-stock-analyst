
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
    UniqueConstraint
)

from app.database.connection import Base


def current_time():
    return datetime.now(timezone.utc)


# 1. Users Table
class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=current_time)


# 2. Research Tasks Table
class ResearchTask(Base):
    __tablename__ = "research_tasks"

    task_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    ticker = Column(String(30), nullable=False)
    market = Column(String(10), nullable=False)
    requested_period = Column(String(20), default="1y")
    status = Column(String(30), default="pending")
    created_at = Column(DateTime(timezone=True), default=current_time)
    completed_at = Column(DateTime(timezone=True), nullable=True)


# 3. Agent Results Table
class AgentResult(Base):
    __tablename__ = "agent_results"

    result_id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("research_tasks.task_id"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    status = Column(String(30), default="pending")
    output_json = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=current_time)


# 4. Source Documents Table
class SourceDocument(Base):
    __tablename__ = "source_documents"

    source_id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("research_tasks.task_id"), nullable=False)
    source_type = Column(String(50), nullable=False)
    title = Column(String(500), nullable=False)
    source_url = Column(Text, nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)
    retrieved_at = Column(DateTime(timezone=True), default=current_time)
    content_hash = Column(String(128), nullable=True)


# 5. Research Reports Table
class ResearchReport(Base):
    __tablename__ = "research_reports"

    report_id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("research_tasks.task_id"), nullable=False)
    report_content = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    limitations = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=current_time)


# 6. Saved Stocks Table
class SavedStock(Base):
    __tablename__ = "saved_stocks"

    __table_args__ = (
        UniqueConstraint("user_id", "ticker", name="uq_user_saved_ticker"),
    )

    saved_stock_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    ticker = Column(String(30), nullable=False)
    created_at = Column(DateTime(timezone=True), default=current_time)
