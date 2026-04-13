# retriever.py
# Smart retrieval — goes beyond simple vector search
# Handles cross-references, reranking, deduplication

import re
from typing import List, Dict
from core.embedder import search, get_collection

# ── Configuration ────────────────────────────────────────
MIN_SIMILARITY_SCORE = 0.60   # below this = not relevant, skip
TOP_K_INITIAL = 12          # fetch more initially, filter down
TOP_K_FINAL = 8               # return this many to answerer

# ── Cross-reference detector ─────────────────────────────
# Matches patterns like:
# "Section 4.2", "see 6.3.1", "Figure 2-1", "Appendix C"
CROSS_REF_PATTERNS = [
    r'[Ss]ection\s+(\d+\.?\d*\.?\d*)',
    r'[Ss]ee\s+(\d+\.?\d*\.?\d*)',
    r'[Cc]hapter\s+(\d+)',
    r'[Aa]ppendix\s+([A-Z])',
    r'[Ff]igure\s+(\d+[\.\-]\d+)',
]


def detect_cross_references(text: str) -> List[str]:
    """
    Finds cross-references in a chunk of text.

    Example:
    "As described in Section 4.2, the Vee model..."
    → returns ["4.2"]

    "See Chapter 6 and Appendix C for details"
    → returns ["6", "C"]

    These section numbers are then used to fetch
    the referenced sections from ChromaDB.
    """
    references = []
    for pattern in CROSS_REF_PATTERNS:
        matches = re.findall(pattern, text)
        references.extend(matches)

    # Remove duplicates while preserving order
    seen = set()
    unique_refs = []
    for ref in references:
        if ref not in seen:
            seen.add(ref)
            unique_refs.append(ref)

    return unique_refs


def fetch_referenced_chunks(
    references: List[str],
    collection_name: str,
    all_results: List[dict]
) -> List[dict]:
    """
    For each cross-reference detected — fetch the
    chunk that matches that section number.

    How:
    We search ChromaDB for chunks whose section_number
    metadata matches the reference.

    Example:
    reference = "4.2"
    → find chunk where metadata["section_number"] = "4.2"
    → add that chunk to results
    """
    additional_chunks = []
    existing_texts = {r["text"] for r in all_results}

    collection = get_collection(collection_name)

    for ref in references:
        # Search ChromaDB metadata for this section number
        try:
            results = collection.get(
                where={"section_number": ref},
                include=["documents", "metadatas"]
            )

            if results["documents"]:
                for i, doc in enumerate(results["documents"]):
                    # Skip if already in results
                    if doc in existing_texts:
                        continue

                    additional_chunks.append({
                        "text": doc,
                        "metadata": results["metadatas"][i],
                        "similarity": 0.75,  # assumed relevance
                        "is_cross_reference": True
                    })
                    existing_texts.add(doc)

        except Exception:
            # Section not found — skip silently
            pass

    return additional_chunks


def rerank_results(results: List[dict]) -> List[dict]:
    """
    Reranks results to put the most useful chunks first.

    Ranking factors:
    1. Similarity score (higher = better)
    2. Is it a heading chunk? (headings give context)
    3. Is it a cross-reference? (always include these)

    This ensures the most relevant content reaches GPT-4o first.
    """

    def rank_score(result: dict) -> float:
        score = result["similarity"]

        # Boost heading chunks slightly
        # Headings give section context
        if result["metadata"].get("is_heading") == "True":
            score += 0.05

        # Cross-references are already relevant
        if result.get("is_cross_reference"):
            score += 0.03

        return score

    return sorted(results, key=rank_score, reverse=True)


def deduplicate(results: List[dict]) -> List[dict]:
    """
    Removes duplicate chunks.
    Sometimes the same chunk appears multiple times
    with slightly different scores.
    We keep the highest-scoring version.
    """
    seen_texts = set()
    unique = []

    for result in results:
        # Use first 100 chars as deduplication key
        key = result["text"][:100]
        if key not in seen_texts:
            seen_texts.add(key)
            unique.append(result)

    return unique


def retrieve(
    query: str,
    collection_name: str,
    top_k: int = TOP_K_FINAL
) -> List[dict]:
    """
    Main retrieval function.

    Full pipeline:
    1. Search ChromaDB for similar chunks
    2. Filter by minimum similarity score
    3. Detect cross-references in top results
    4. Fetch referenced sections
    5. Deduplicate
    6. Rerank
    7. Return top_k results

    Returns list of result dicts ready for answerer.py
    """

    print(f"\nRetrieving for: '{query}'")

    # Step 1: Initial search — fetch more than we need
    initial_results = search(
        query=query,
        collection_name=collection_name,
        top_k=TOP_K_INITIAL
    )
    print(f"  Found {len(initial_results)} initial results")

    # Step 2: Filter by minimum score
    filtered = [
        r for r in initial_results
        if r["similarity"] >= MIN_SIMILARITY_SCORE
    ]
    print(f"  After score filter (>={MIN_SIMILARITY_SCORE}): {len(filtered)}")

    if not filtered:
        print("  Warning: No results above threshold. Lowering threshold.")
        # Return top 3 anyway — better than nothing
        filtered = initial_results[:3]

    # Step 3: Detect cross-references in top 3 results
    cross_refs = []
    for result in filtered[:3]:
        refs = detect_cross_references(result["text"])
        cross_refs.extend(refs)

    cross_refs = list(set(cross_refs))  # deduplicate
    if cross_refs:
        print(f"  Cross-references detected: {cross_refs}")

    # Step 4: Fetch referenced sections
    if cross_refs:
        additional = fetch_referenced_chunks(
            cross_refs,
            collection_name,
            filtered
        )
        print(f"  Added {len(additional)} cross-referenced chunks")
        filtered.extend(additional)

    # Step 5: Deduplicate
    filtered = deduplicate(filtered)

    # Step 6: Rerank
    filtered = rerank_results(filtered)

    # Step 7: Return top_k
    final = filtered[:top_k]
    print(f"  Returning {len(final)} final chunks")

    return final


def format_context(results: List[dict]) -> str:
    """
    Formats retrieved chunks into a context string
    that gets injected into the GPT-4o prompt.

    Each chunk is labelled with its source so GPT-4o
    can generate accurate citations.

    Example output:
    [Source: nasa_handbook.pdf | Page 42 | Section 4.2]
    The Vee model represents...

    [Source: nasa_handbook.pdf | Page 43 | Section 4.3]
    The left side of the Vee...
    """
    context_parts = []

    for i, result in enumerate(results):
        meta = result["metadata"]
        page = meta.get("page_number", "?")
        source = meta.get("source_file", "unknown")
        section = meta.get("section_number", "")
        section_title = meta.get("section_title", "")

        # Build citation header
        citation = f"[Source: {source} | Page {page}"
        if section:
            citation += f" | Section {section}"
        if section_title:
            citation += f" | {section_title}"
        citation += "]"

        context_parts.append(f"{citation}\n{result['text']}")

    return "\n\n".join(context_parts)