# backend/routes/chat.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from backend.database import get_db
from backend.models import Document, ChatSession, ChatMessage
from backend.routes.auth import get_current_user
from core.pipeline import ask_question

router = APIRouter(prefix="/chat", tags=["Chat"])


# ── Request/Response models ──────────────────────────────

class AskRequest(BaseModel):
    question: str
    document_id: int
    session_id: Optional[int] = None


class AskResponse(BaseModel):
    answer: str
    confidence: str
    sources: List[dict]
    session_id: int
    used_web_search: bool = False


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    confidence: Optional[str]

    class Config:
        from_attributes = True


class SessionResponse(BaseModel):
    id: int
    title: str
    document_id: int

    class Config:
        from_attributes = True


# ── Endpoints ────────────────────────────────────────────

@router.post("/ask", response_model=AskResponse)
def ask(
    request: AskRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Verify document belongs to user
    doc = db.query(Document).filter(
        Document.id == request.document_id,
        Document.user_id == current_user.id
    ).first()

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.status != "ready":
        raise HTTPException(
            status_code=400,
            detail=f"Document is still {doc.status}. Please wait."
        )

    # Get or create chat session
    if request.session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == request.session_id,
            ChatSession.user_id == current_user.id
        ).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        session = ChatSession(
            user_id=current_user.id,
            document_id=doc.id,
            title=request.question[:50]
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    # Build chat history
    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session.id
    ).order_by(ChatMessage.id).all()

    chat_history = [
        {
            "question": previous_messages[i].content,
            "answer": previous_messages[i+1].content
        }
        for i in range(0, len(previous_messages)-1, 2)
        if i+1 < len(previous_messages)
    ]

    # Get persona if available for better context
    persona = None
    try:
        from core.pipeline import get_document_persona
        persona = get_document_persona(doc.collection_name, doc.original_filename)
    except Exception:
        pass

    response = ask_question(
        question=request.question,
        collection_name=doc.collection_name,
        chat_history=chat_history,
        persona=persona
    )

    answer_text = response["answer"]
    confidence = response.get("confidence", "MEDIUM")
    sources = response.get("sources", [])
    used_web_search = False

    # Tavily fallback for low confidence answers
    try:
        from core.web_search import should_use_web_search, search_web
        if should_use_web_search(answer_text, confidence):
            web_result = search_web(request.question)
            if web_result["success"] and web_result["answer"]:
                answer_text = (
                    f"{web_result['answer']}\n\n"
                    f"*This answer is from web search — "
                    f"not found in your document.*"
                )
                sources = web_result["sources"]
                confidence = "WEB"
                used_web_search = True
    except Exception:
        # If Tavily fails or key not set — continue with RAG answer
        pass

    # Save user message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=request.question
    )
    db.add(user_msg)

    # Save assistant message
    source_pages = ""
    if sources and isinstance(sources[0], dict) and "page" in sources[0]:
        source_pages = ",".join(str(s["page"]) for s in sources)

    assistant_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=answer_text,
        confidence=confidence,
        source_pages=source_pages
    )
    db.add(assistant_msg)
    db.commit()

    return AskResponse(
        answer=answer_text,
        confidence=confidence,
        sources=sources,
        session_id=session.id,
        used_web_search=used_web_search
    )


@router.get("/sessions", response_model=List[SessionResponse])
def get_sessions(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).all()
    return sessions


@router.get("/sessions/{session_id}/messages",
            response_model=List[MessageResponse])
def get_messages(
    session_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.id).all()

    return messages