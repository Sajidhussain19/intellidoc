# backend/main.py
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import create_tables
from backend.routes import auth, documents, chat

app = FastAPI(
    title="Intellidoc API",
    description="Universal document QA system with RAG",
    version="1.0.0",
)

# ── CORS ─────────────────────────────────────────────────
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:3000,http://localhost:8501"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)


# ── Startup ───────────────────────────────────────────────
@app.on_event("startup")
def startup():
    print("Starting Intellidoc API...")
    create_tables()
    env = os.getenv("ENVIRONMENT", "development")
    print(f"Environment: {env}")
    print("Database tables ready.")
    print("API running at http://localhost:8000")
    print("Docs at http://localhost:8000/docs")


# ── Health check ──────────────────────────────────────────
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Intellidoc API",
        "version": "1.0.0",
        "environment": os.getenv("ENVIRONMENT", "development")
    }


# ── Root ──────────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "message": "Intellidoc API",
        "docs": "/docs",
        "health": "/health",
        "version": "1.0.0"
    }