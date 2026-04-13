# backend/database.py
# Database connection and session management
# Using SQLite for simplicity — one config change for PostgreSQL

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# DATABASE_URL tells SQLAlchemy where the database is
# SQLite: file-based, no server needed, perfect for development
# Format: "sqlite:///./filename.db"
# The ./ means current directory
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./document_assistant.db")

# create_engine() creates the database connection
# connect_args only needed for SQLite
# check_same_thread=False allows multiple threads to use same connection
# Streamlit and FastAPI both run multiple threads
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
    if "sqlite" in DATABASE_URL else {}
)

# SessionLocal is a factory for database sessions
# Each request gets its own session
# autocommit=False means we control when to save
# autoflush=False means we control when to sync
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base is the parent class for all our database models
# Every table we define will inherit from Base
Base = declarative_base()


def get_db():
    """
    Dependency function for FastAPI.
    Creates a database session for each request.
    Automatically closes it when request is done.

    FastAPI's dependency injection calls this automatically.
    Usage: db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db      # give session to the route function
    finally:
        db.close()   # always close, even if error occurs


def create_tables():
    """
    Creates all tables in the database.
    Called once at startup.
    Safe to call multiple times — only creates if not exists.
    """
    Base.metadata.create_all(bind=engine)