# test_embedder.py
from parser import parse_document
from chunker import chunk_blocks
from embedder import embed_and_store, search, get_collection_name

# Step 1: Parse
print("Step 1: Parsing...")
blocks = parse_document("data/nasa_handbook.pdf")
print(f"Got {len(blocks)} blocks")

# Step 2: Chunk
print("\nStep 2: Chunking...")
chunks = chunk_blocks(blocks)
print(f"Got {len(chunks)} chunks")

# Step 3: Embed and store
print("\nStep 3: Embedding and storing...")
collection_name = get_collection_name("nasa_handbook.pdf")
print(f"Collection name: {collection_name}")
count = embed_and_store(chunks, collection_name)
print(f"Stored {count} embeddings")

# Step 4: Test search
print("\nStep 4: Testing search...")
test_queries = [
    "What is the Vee model?",
    "What are the systems engineering processes?",
    "How does risk management work?"
]

for query in test_queries:
    print(f"\nQuery: '{query}'")
    results = search(query, collection_name, top_k=3)
    for i, result in enumerate(results):
        meta = result["metadata"]
        print(f"  Result {i+1} "
              f"[Page {meta['page_number']}] "
              f"[Score: {result['similarity']}]")
        print(f"  Text: {result['text'][:100]}...")