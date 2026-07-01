"""
Database models & session setup.
Pakai PostgreSQL di Render (managed DB), fallback SQLite untuk local dev.
"""
import os
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    create_engine, Column, String, DateTime, Enum, Text, Integer, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./osint_local.db")

# Render kasih url dengan prefix postgres:// -> SQLAlchemy butuh postgresql://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class QueryType(str, enum.Enum):
    email = "email"
    phone = "phone"
    name = "name"
    username = "username"


class JobStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"


class Client(Base):
    """Klien / user Telegram yang pakai bot."""
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, nullable=True)
    first_seen = Column(DateTime, default=datetime.utcnow)

    reports = relationship("Report", back_populates="client")


class Report(Base):
    """Satu hasil pencarian OSINT (satu job)."""
    __tablename__ = "reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)

    query_type = Column(Enum(QueryType), nullable=False)
    query_value = Column(String, nullable=False)

    status = Column(Enum(JobStatus), default=JobStatus.pending)
    result_json = Column(Text, nullable=True)   # hasil akhir, disimpan sbg JSON string
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)

    client = relationship("Client", back_populates="reports")


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
