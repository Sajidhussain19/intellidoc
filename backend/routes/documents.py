# backend/routes/documents.py

import os
from fastapi import (
    APIRouter, Depends, HTTPException,
    UploadFile, File, BackgroundTasks
)
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from backend.database import get_db
from backend.models import Document
from backend.routes.auth import get_current_user
from core.pipeline import ingest_document, get_document_summary
from core.embedder import get_collection_name

router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = "uploads"

ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/octet-stream": "pdf",
    "binary/octet-stream": "pdf",
}

MAX_SIZE = 50 * 1024 * 1024  # 50MB


# ── Response Model ──────────────────────────────────────

class DocumentResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_type: str
    status: str
    total_pages: int
    total_chunks: int
    summary: Optional[str]

    class Config:
        from_attributes = True


# ── Background Task ──────────────────────────────────────

def process_document_background(doc_id: int, file_path: str, db_url: str):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.models import Document as DocModel

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    try:
        result = ingest_document(file_path)

        summary = get_document_summary(
            result["collection_name"],
            result["filename"]
        )

        doc = db.query(DocModel).filter(DocModel.id == doc_id).first()
        if doc:
            doc.status = "ready"
            doc.total_chunks = result.get("total_chunks", 0)
            doc.total_pages = result.get("total_pages", 0)
            doc.total_words = result.get("total_words", 0)
            doc.summary = summary
            db.commit()

    except Exception as e:
        doc = db.query(DocModel).filter(DocModel.id == doc_id).first()
        if doc:
            doc.status = "error"
            db.commit()
        print(f"Error processing document {doc_id}: {e}")

    finally:
        db.close()


# ── Endpoints ────────────────────────────────────────────

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload a document for processing.
    """

    # ✅ FIXED: Proper indentation starts here
    file_extension = os.path.splitext(file.filename)[1].lower()

    if file.content_type in ALLOWED_TYPES:
        file_type = ALLOWED_TYPES[file.content_type]
    elif file_extension == ".pdf":
        file_type = "pdf"
    elif file_extension == ".docx":
        file_type = "docx"
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Only PDF and DOCX files allowed. Got: {file.content_type}"
        )

    # Read file
    content = await file.read()

    # Validate size
    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File too large. Max 50MB."
        )

    # Create user directory
    user_upload_dir = os.path.join(UPLOAD_DIR, str(current_user.id))
    os.makedirs(user_upload_dir, exist_ok=True)

    # Save file
    safe_filename = f"{current_user.id}_{file.filename}"
    file_path = os.path.join(user_upload_dir, safe_filename)

    with open(file_path, "wb") as f:
        f.write(content)

    # Collection name
    collection_name = get_collection_name(safe_filename)

    # DB record
    doc = Document(
        user_id=current_user.id,
        filename=safe_filename,
        original_filename=file.filename,
        file_path=file_path,
        file_size=len(content),
        file_type=file_type,
        collection_name=collection_name,
        status="processing"
    )

    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Background processing
    from backend.database import DATABASE_URL

    background_tasks.add_task(
        process_document_background,
        doc.id,
        file_path,
        DATABASE_URL
    )

    return doc


@router.get("/", response_model=List[DocumentResponse])
def list_documents(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    docs = db.query(Document).filter(
        Document.user_id == current_user.id
    ).all()
    return docs


@router.get("/{doc_id}", response_model=DocumentResponse)
def get_document(
    doc_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.user_id == current_user.id
    ).first()

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    return doc


@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.user_id == current_user.id
    ).first()

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Step 1: Delete all chat messages in sessions for this doc
    from backend.models import ChatSession, ChatMessage
    sessions = db.query(ChatSession).filter(
        ChatSession.document_id == doc_id
    ).all()

    for session in sessions:
        db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id
        ).delete()

    # Step 2: Delete all chat sessions for this doc
    db.query(ChatSession).filter(
        ChatSession.document_id == doc_id
    ).delete()

    db.flush()

    # Step 3: Delete file from disk
    try:
        if doc.file_path and os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except Exception as e:
        print(f"File delete error: {e}")

    # Step 4: Delete ChromaDB collection
    try:
        import chromadb
        chroma_client = chromadb.PersistentClient(path="chroma_db")
        collections = [c.name for c in chroma_client.list_collections()]
        print(f"Available collections: {collections}")
        print(f"Trying to delete: {doc.collection_name}")
        if doc.collection_name in collections:
            chroma_client.delete_collection(doc.collection_name)
            print(f"Deleted collection: {doc.collection_name}")
        else:
            print(f"Collection not found — skipping")
    except Exception as e:
        print(f"ChromaDB delete error: {e}")

    # Step 5: Delete document from database
    db.delete(doc)
    db.commit()

    return {"message": "Document deleted successfully"}

    # Delete ChromaDB collection
    try:
        import chromadb
        chroma_client = chromadb.PersistentClient(path="chroma_db")
        chroma_client.delete_collection(doc.collection_name)
        print(f"Deleted collection: {doc.collection_name}")
    except Exception as e:
        print(f"ChromaDB delete error: {e}")

    # Delete from database
    db.delete(doc)
    db.commit()

    return {"message": "Document deleted successfully"}

@router.get("/{doc_id}/persona")
def get_persona(
    doc_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate AI persona for a document."""
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.user_id == current_user.id
    ).first()

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.status != "ready":
        raise HTTPException(status_code=400, detail="Document not ready")

    from core.pipeline import get_document_persona
    persona = get_document_persona(doc.collection_name, doc.original_filename)
    return persona