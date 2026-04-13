# test_chunker.py
from parser import parse_document
from chunker import chunk_blocks, get_chunk_stats

# Parse the document
print("Step 1: Parsing...")
blocks = parse_document("data/nasa_handbook.pdf")
print(f"Got {len(blocks)} blocks")

# Chunk the blocks
print("\nStep 2: Chunking...")
chunks = chunk_blocks(blocks)

# Show stats
stats = get_chunk_stats(chunks)
print("\nChunk Stats:")
print(f"  Total chunks:     {stats['total_chunks']}")
print(f"  Avg tokens:       {stats['avg_tokens_per_chunk']}")
print(f"  Max tokens:       {stats['max_tokens']}")
print(f"  Min tokens:       {stats['min_tokens']}")
print(f"  Total tokens:     {stats['total_tokens']:,}")

# Show first 5 chunks
print("\nFirst 5 chunks:")
for chunk in chunks[:5]:
    print(f"\n  Chunk {chunk.chunk_index}")
    print(f"  ID:      {chunk.chunk_id}")
    print(f"  Page:    {chunk.page_number}")
    print(f"  Tokens:  {chunk.token_count}")
    print(f"  Section: {chunk.section_number} {chunk.section_title}")
    print(f"  Text:    {chunk.text[:120]}...")