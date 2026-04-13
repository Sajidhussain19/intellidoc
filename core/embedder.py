# embedder.py
# Converts chunks to embeddings and stores them in ChromaDB
# This file handles both storing and searching

import os
import chromadb
from openai import OpenAI
from dotenv import load_dotenv
from typing import List
from core.chunker import Chunk

load_dotenv()

# ── Clients ──────────────────────────────────────────────
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ChromaDB persistent client
# PersistentClient saves vectors to disk in chroma_db/ folder
# So if you restart the app — vectors are still there
# No need to re-embed the document every time
chroma_client = chromadb.PersistentClient(path="chroma_db")

# Embedding model
# text-embedding-3-small:
#   - 1536 dimensions
#   - Very cheap ($0.00002 per 1000 tokens)
#   - Fast
#   - Great quality for retrieval tasks
EMBEDDING_MODEL = "text-embedding-3-small"

# How many chunks to embed in one API call
# OpenAI allows up to 2048 inputs per batch
# We use 100 to be safe and show progress
BATCH_SIZE = 100


# ── Get or create collection ─────────────────────────────
def get_collection(collection_name: str):
    """
    Gets an existing ChromaDB collection or creates a new one.

    A collection is like a table in a database.
    Each document gets its own collection.

    collection_name: usually derived from filename
    e.g. "nasa_handbook_pdf"
    """
    collection = chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
        # cosine = measure similarity by angle between vectors
        # This is the standard for text embeddings
    )
    return collection


def collection_exists(collection_name: str) -> bool:
    """
    Checks if a collection already has embeddings stored.
    If yes — skip re-embedding (saves time and money).
    """
    try:
        collection = chroma_client.get_collection(collection_name)
        return collection.count() > 0
    except Exception:
        return False


def get_collection_name(filename: str) -> str:
    """
    Converts filename to a valid ChromaDB collection name.

    ChromaDB collection names:
    - Must be 3-63 characters
    - Only letters, numbers, underscores, hyphens
    - No dots, spaces, slashes

    "nasa_handbook.pdf" → "nasa_handbook_pdf"
    "my document.docx"  → "my_document_docx"
    """
    name = filename.lower()
    name = name.replace(".", "_").replace(" ", "_").replace("-", "_")
    # Keep only valid characters
    import re
    name = re.sub(r'[^a-z0-9_]', '', name)
    # Ensure minimum length
    if len(name) < 3:
        name = "doc_" + name
    # Truncate to 63 characters
    return name[:63]


# ── Embed and store ──────────────────────────────────────
def embed_and_store(chunks: List[Chunk], collection_name: str) -> int:
    """
    Takes chunks, embeds them with OpenAI, stores in ChromaDB.

    Process:
    1. Check if already embedded (skip if yes)
    2. Send chunks to OpenAI in batches
    3. Store embedding + text + metadata in ChromaDB

    Returns number of chunks stored.
    """

    # Check if already embedded
    if collection_exists(collection_name):
        collection = get_collection(collection_name)
        count = collection.count()
        print(f"Collection '{collection_name}' already exists with {count} embeddings.")
        print("Skipping re-embedding. Delete chroma_db/ folder to re-embed.")
        return count

    collection = get_collection(collection_name)
    total_stored = 0

    print(f"Embedding {len(chunks)} chunks...")
    print(f"Using model: {EMBEDDING_MODEL}")
    print(f"Batch size: {BATCH_SIZE}")

    # Process in batches
    for batch_start in range(0, len(chunks), BATCH_SIZE):

        batch_end = min(batch_start + BATCH_SIZE, len(chunks))
        batch = chunks[batch_start:batch_end]

        print(f"  Embedding batch {batch_start}-{batch_end}...")

        # Extract texts for this batch
        texts = [chunk.text for chunk in batch]

        # Call OpenAI embeddings API
        # This converts all texts to vectors in one call
        response = openai_client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=texts
        )

        # Extract embeddings from response
        # response.data is a list of embedding objects
        # each has .embedding = list of 1536 floats
        embeddings = [item.embedding for item in response.data]

        # Prepare data for ChromaDB
        ids = [chunk.chunk_id for chunk in batch]

        # Metadata — stored alongside each vector
        # This is what we retrieve with search results
        metadatas = [
            {
                "page_number": chunk.page_number,
                "source_file": chunk.source_file,
                "section_number": chunk.section_number,
                "section_title": chunk.section_title,
                "is_heading": str(chunk.is_heading),
                "token_count": chunk.token_count,
                "chunk_index": chunk.chunk_index
            }
            for chunk in batch
        ]

        # Store in ChromaDB
        # add() takes:
        # - ids: unique identifier for each chunk
        # - embeddings: the vectors
        # - documents: the original text
        # - metadatas: any extra info to store
        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

        total_stored += len(batch)

    print(f"Done. Stored {total_stored} embeddings in ChromaDB.")
    return total_stored


# ── Search ───────────────────────────────────────────────
def search(
    query: str,
    collection_name: str,
    top_k: int = 5
) -> List[dict]:
    """
    Searches for chunks similar to the query.

    How it works:
    1. Convert query to embedding (same model as indexing)
    2. ChromaDB finds top_k most similar vectors
    3. Returns chunks with their metadata

    top_k: how many chunks to retrieve
    More chunks = more context but higher cost and risk of noise
    5 is usually the sweet spot

    Returns list of dicts with text, metadata, similarity score.
    """

    # Embed the query
    response = openai_client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=[query]
    )
    query_embedding = response.data[0].embedding

    # Get collection
    collection = get_collection(collection_name)

    # Search ChromaDB
    # query_embeddings: the query vector
    # n_results: how many results to return
    # include: what data to include in results
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )

    # Format results
    # results["documents"][0] = list of texts
    # results["metadatas"][0] = list of metadata dicts
    # results["distances"][0] = list of distances (lower = more similar)
    formatted = []
    for i in range(len(results["documents"][0])):
        # Convert distance to similarity score
        # ChromaDB cosine distance: 0 = identical, 2 = opposite
        # Similarity = 1 - (distance / 2) → 1 = identical, 0 = opposite
        distance = results["distances"][0][i]
        similarity = round(1 - (distance / 2), 3)

        formatted.append({
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "similarity": similarity
        })

    return formatted