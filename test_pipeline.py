# test_pipeline.py
from pipeline import ingest_document, ask_question, get_document_summary

# Test with NASA handbook
file_path = "data/nasa_handbook.pdf"

print("STEP 1: Ingest document")
print("="*60)
result = ingest_document(file_path)
print(f"Status:     {result['status']}")
print(f"Collection: {result['collection_name']}")
if not result['already_existed']:
    print(f"Chunks:     {result['total_chunks']}")

print("\nSTEP 2: Get summary")
print("="*60)
summary = get_document_summary(
    result['collection_name'],
    result['filename']
)
print(summary)

print("\nSTEP 3: Ask questions")
print("="*60)

chat_history = []
questions = [
    "What are the main phases of a NASA project?",
    "What happens in Phase B specifically?",
    "How does risk management fit into these phases?",
]

for q in questions:
    print(f"\nQ: {q}")
    response = ask_question(q, result['collection_name'], chat_history)
    print(f"A: {response['answer'][:300]}...")
    print(f"Confidence: {response['confidence']}")
    pages = [f"Page {s['page']}" for s in response['sources']]
    print(f"Sources: {pages}")

    chat_history.append({
        "question": q,
        "answer": response["answer"]
    })