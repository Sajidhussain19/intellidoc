# pipeline.py
# Connects all components into one clean interface
# app.py only imports from this file

import os
from typing import List
from core.parser import parse_document
from core.chunker import chunk_blocks, get_chunk_stats
from core.embedder import embed_and_store, get_collection_name, collection_exists
from core.retriever import retrieve
from core.answerer import answer, generate_document_summary


# ── Document ingestion ───────────────────────────────────
def ingest_document(file_path: str) -> dict:
    """
    Full ingestion pipeline for a new document.

    Steps:
    1. Parse PDF or DOCX
    2. Chunk into sections
    3. Embed and store in ChromaDB

    Returns stats about what was processed.
    Called once per document upload.
    """

    filename = os.path.basename(file_path)
    collection_name = get_collection_name(filename)

    print(f"\nIngesting: {filename}")
    print(f"Collection: {collection_name}")

    # Check if already ingested
    if collection_exists(collection_name):
        print("Already ingested. Using existing embeddings.")
        return {
            "filename": filename,
            "collection_name": collection_name,
            "already_existed": True,
            "status": "ready"
        }

    # Step 1: Parse
    print("\nStep 1/3: Parsing document...")
    blocks = parse_document(file_path)

    # Step 2: Chunk
    print("\nStep 2/3: Chunking...")
    chunks = chunk_blocks(blocks)
    stats = get_chunk_stats(chunks)

    # Step 3: Embed and store
    print("\nStep 3/3: Embedding and storing...")
    count = embed_and_store(chunks, collection_name)

    print(f"\nIngestion complete for {filename}")

    return {
        "filename": filename,
        "collection_name": collection_name,
        "already_existed": False,
        "total_pages": stats.get("total_chunks", 0),
        "total_chunks": count,
        "avg_tokens": stats.get("avg_tokens_per_chunk", 0),
        "total_words": sum(
            len(c.text.split()) for c in chunks
        ),
        "status": "ready"
    }


# ── Question answering ───────────────────────────────────
def ask_question(
    question: str,
    collection_name: str,
    chat_history: List[dict] = None,
    persona: dict = None
) -> dict:
    if not question.strip():
        return {
            "answer": "Please enter a question.",
            "sources": [],
            "confidence": "LOW",
            "context_used": [],
            "question": question
        }

    return answer(
        question=question,
        collection_name=collection_name,
        chat_history=chat_history or [],
        persona=persona
    )
    """
    Answers a question about an ingested document.

    Returns structured response with:
    - answer text
    - page citations
    - confidence level
    - chunks used for context
    """

    if not question.strip():
        return {
            "answer": "Please enter a question.",
            "sources": [],
            "confidence": "LOW",
            "context_used": [],
            "question": question
        }

    return answer(
        question=question,
        collection_name=collection_name,
        chat_history=chat_history or []
    )


# ── Document summary ─────────────────────────────────────
def get_document_summary(
    collection_name: str,
    filename: str
) -> str:
    """
    Generates an automatic summary of the document.
    Called right after ingestion completes.
    """
    return generate_document_summary(collection_name, filename)


# ── Check document status ────────────────────────────────
def is_document_ready(collection_name: str) -> bool:
    """
    Checks if a document has been ingested and is ready.
    """
    return collection_exists(collection_name)

def get_document_persona(collection_name: str, filename: str) -> dict:
    """Generates AI persona for a document."""
    from core.answerer import generate_document_persona
    return generate_document_persona(collection_name, filename)