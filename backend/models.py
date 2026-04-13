# backend/models.py
# Database table definitions using SQLAlchemy ORM
# ORM = Object Relational Mapper
# We write Python classes, SQLAlchemy creates SQL tables

from sqlalchemy import (
    Column, Integer, String, DateTime,
    Boolean, Text, ForeignKey, Float
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.database import Base


class User(Base):
    """
    Users table — stores registered users.

    One user can have many documents.
    One user can have many chat sessions.
    """

    __tablename__ = "users"

    # Primary key — auto-incrementing integer
    id = Column(Integer, primary_key=True, index=True)

    # Email — unique, indexed for fast lookup
    email = Column(String(255), unique=True, index=True, nullable=False)

    # Username — unique display name
    username = Column(String(100), unique=True, index=True, nullable=False)

    # Hashed password — NEVER store plain text
    # bcrypt hash looks like: $2b$12$abc123...
    hashed_password = Column(String(255), nullable=False)

    # Is this account active?
    # False = banned or deleted
    is_active = Column(Boolean, default=True)

    # Timestamps — auto-set by database
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships — one user has many documents
    # backref creates a .user attribute on Document
    documents = relationship("Document", back_populates="user")
    chat_sessions = relationship("ChatSession", back_populates="user")


class Document(Base):
    """
    Documents table — tracks uploaded documents per user.

    Each document has its own ChromaDB collection.
    One document can have many chat sessions.
    """

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    # Which user owns this document
    # ForeignKey creates a link to users.id
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Document details
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # bytes
    file_type = Column(String(10))  # "pdf" or "docx"

    # ChromaDB collection name for this document
    # Each document gets its own collection
    collection_name = Column(String(100), nullable=False)

    # Processing status
    # "processing" → "ready" → "error"
    status = Column(String(20), default="processing")

    # Stats after processing
    total_pages = Column(Integer, default=0)
    total_chunks = Column(Integer, default=0)
    total_words = Column(Integer, default=0)

    # Auto-generated summary
    summary = Column(Text)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="documents")
    chat_sessions = relationship("ChatSession", back_populates="document")


class ChatSession(Base):
    """
    Chat sessions table.
    One session = one conversation about one document.
    """

    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)

    # Session title — first question becomes the title
    title = Column(String(255), default="New conversation")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="chat_sessions")
    document = relationship("Document", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session")


class ChatMessage(Base):
    """
    Individual messages in a chat session.
    Alternating user/assistant messages.
    """

    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(
        Integer,
        ForeignKey("chat_sessions.id"),
        nullable=False
    )

    # "user" or "assistant"
    role = Column(String(20), nullable=False)

    # The message content
    content = Column(Text, nullable=False)

    # For assistant messages — store metadata
    confidence = Column(String(10))  # HIGH/MEDIUM/LOW
    source_pages = Column(String(255))  # "42,87,103"

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    session = relationship("ChatSession", back_populates="messages")