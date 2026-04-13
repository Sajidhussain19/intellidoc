# chunker.py
# Splits parsed blocks into smaller overlapping chunks
# This is the most critical step — chunk quality = answer quality

import tiktoken
from dataclasses import dataclass
from typing import List
from core.parser import ParsedBlock

# ── Data structure for a chunk ───────────────────────────
@dataclass
class Chunk:
    """
    One chunk = one unit that gets embedded and stored.

    Think of it as one flashcard from the document.
    Each flashcard has the content AND where it came from.
    """
    text: str               # the chunk content
    chunk_id: str           # unique ID e.g. "nasa_handbook_42_0"
    page_number: int        # which page this came from
    source_file: str        # which file
    section_number: str     # section number if detected
    section_title: str      # section title if detected
    is_heading: bool        # does this chunk start with a heading?
    token_count: int        # how many tokens (for context window mgmt)
    chunk_index: int        # position in document


# ── Token counter ────────────────────────────────────────
# tiktoken is OpenAI's tokenizer
# We use it to count tokens accurately
# Why? Because OpenAI charges by token and has token limits
# "cl100k_base" is the encoding used by GPT-4o and embeddings

ENCODING = tiktoken.get_encoding("cl100k_base")

def count_tokens(text: str) -> int:
    """
    Counts how many tokens a piece of text uses.

    Tokens are not words. A token is roughly 4 characters.
    "systems engineering" = 3 tokens
    "NASA" = 1 token

    Why this matters:
    - OpenAI embedding model limit = 8191 tokens per chunk
    - GPT-4o context window = 128,000 tokens total
    - We must ensure no single chunk exceeds the limit
    """
    return len(ENCODING.encode(text))


# ── Configuration ────────────────────────────────────────
MAX_CHUNK_TOKENS = 400      # max tokens per chunk (sweet spot)
MIN_CHUNK_TOKENS = 50       # skip chunks smaller than this
OVERLAP_TOKENS = 50         # how many tokens to repeat between chunks


# ── Main chunker ─────────────────────────────────────────
def chunk_blocks(blocks: List[ParsedBlock]) -> List[Chunk]:
    """
    Takes parsed blocks (one per page) and splits them
    into smaller overlapping chunks.

    Strategy:
    1. If a block is small enough → keep as one chunk
    2. If a block is too large → split into multiple chunks
    3. Add overlap between consecutive chunks
    4. Attach heading info to chunks that follow a heading
    5. Skip chunks that are too small (noise)

    Returns list of Chunk objects ready for embedding.
    """

    chunks = []
    chunk_index = 0

    # Track current heading context
    # When we see a heading, we attach it to subsequent chunks
    # This way every chunk knows which section it belongs to
    current_section_number = ""
    current_section_title = ""

    for block in blocks:

        # Update heading context if this block is a heading
        if block.is_heading:
            if block.section_number:
                current_section_number = block.section_number
                current_section_title = block.section_title
            elif block.section_title:
                current_section_title = block.section_title

        # Count tokens in this block
        block_tokens = count_tokens(block.text)

        # Case 1: Block fits in one chunk → keep as is
        if block_tokens <= MAX_CHUNK_TOKENS:

            # Skip tiny blocks (page numbers, headers, noise)
            if block_tokens < MIN_CHUNK_TOKENS:
                continue

            chunk_id = (
                f"{block.source_file.replace('.', '_')}"
                f"_p{block.page_number}"
                f"_c{chunk_index}"
            )

            chunk = Chunk(
                text=block.text,
                chunk_id=chunk_id,
                page_number=block.page_number,
                source_file=block.source_file,
                section_number=current_section_number,
                section_title=current_section_title,
                is_heading=block.is_heading,
                token_count=block_tokens,
                chunk_index=chunk_index
            )
            chunks.append(chunk)
            chunk_index += 1

        # Case 2: Block is too large → split into multiple chunks
        else:
            # Split the text into sentences first
            # Then group sentences into chunks of MAX_CHUNK_TOKENS
            sub_chunks = split_text_into_chunks(
                text=block.text,
                max_tokens=MAX_CHUNK_TOKENS,
                overlap_tokens=OVERLAP_TOKENS
            )

            for sub_idx, sub_text in enumerate(sub_chunks):

                token_count = count_tokens(sub_text)

                # Skip tiny sub-chunks
                if token_count < MIN_CHUNK_TOKENS:
                    continue

                chunk_id = (
                    f"{block.source_file.replace('.', '_')}"
                    f"_p{block.page_number}"
                    f"_c{chunk_index}"
                    f"_s{sub_idx}"
                )

                chunk = Chunk(
                    text=sub_text,
                    chunk_id=chunk_id,
                    page_number=block.page_number,
                    source_file=block.source_file,
                    section_number=current_section_number,
                    section_title=current_section_title,
                    is_heading=(block.is_heading and sub_idx == 0),
                    token_count=token_count,
                    chunk_index=chunk_index
                )
                chunks.append(chunk)
                chunk_index += 1

    print(f"Chunking complete: {len(blocks)} blocks → {len(chunks)} chunks")
    return chunks


# ── Text splitter ────────────────────────────────────────
def split_text_into_chunks(
    text: str,
    max_tokens: int,
    overlap_tokens: int
) -> List[str]:
    """
    Splits a large text into overlapping chunks.

    How it works:
    1. Split text into sentences (split on ". " and "\n")
    2. Keep adding sentences until we hit max_tokens
    3. Save that as one chunk
    4. Back up by overlap_tokens worth of text
    5. Start building the next chunk from there
    6. Repeat until text is fully chunked

    This preserves sentence boundaries — we never
    cut in the middle of a sentence.
    """

    # Split into sentences
    # We split on newlines and periods followed by space
    import re
    sentences = re.split(r'(?<=[.!?])\s+|\n+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return [text]

    chunks = []
    current_sentences = []
    current_tokens = 0

    for sentence in sentences:
        sentence_tokens = count_tokens(sentence)

        # If single sentence exceeds max — add it alone
        if sentence_tokens > max_tokens:
            if current_sentences:
                chunks.append(" ".join(current_sentences))
                current_sentences = []
                current_tokens = 0
            chunks.append(sentence)
            continue

        # Adding this sentence would exceed limit
        if current_tokens + sentence_tokens > max_tokens:
            # Save current chunk
            if current_sentences:
                chunks.append(" ".join(current_sentences))

            # Start next chunk with overlap
            # Take sentences from end of current chunk
            overlap_text = []
            overlap_count = 0
            for s in reversed(current_sentences):
                s_tokens = count_tokens(s)
                if overlap_count + s_tokens <= overlap_tokens:
                    overlap_text.insert(0, s)
                    overlap_count += s_tokens
                else:
                    break

            current_sentences = overlap_text + [sentence]
            current_tokens = overlap_count + sentence_tokens

        else:
            current_sentences.append(sentence)
            current_tokens += sentence_tokens

    # Add remaining sentences as final chunk
    if current_sentences:
        chunks.append(" ".join(current_sentences))

    return chunks


# ── Stats helper ─────────────────────────────────────────
def get_chunk_stats(chunks: List[Chunk]) -> dict:
    """
    Returns stats about the chunks for display.
    """
    if not chunks:
        return {}

    token_counts = [c.token_count for c in chunks]
    avg_tokens = sum(token_counts) / len(token_counts)
    max_tokens = max(token_counts)
    min_tokens = min(token_counts)

    return {
        "total_chunks": len(chunks),
        "avg_tokens_per_chunk": round(avg_tokens, 1),
        "max_tokens": max_tokens,
        "min_tokens": min_tokens,
        "total_tokens": sum(token_counts)
    }