from answerer import answer, generate_document_summary

collection_name = "nasa_handbook_pdf"

# Test 1: Document summary
print("TEST 1: Document Summary")
print("="*60)
summary = generate_document_summary(
    collection_name,
    "NASA Systems Engineering Handbook"
)
print(summary)

# Test 2: Direct questions
print("\n\nTEST 2: Direct Questions")
questions = [
    "What is the Vee model?",
    "What are the main phases of a NASA project?",
    "How does risk management work?",
]

chat_history = []

for q in questions:
    print(f"\n{'='*60}")
    print(f"Q: {q}")
    print("="*60)

    result = answer(q, collection_name, chat_history)

    print(f"\nAnswer:\n{result['answer']}")
    print(f"\nConfidence: {result['confidence']}")
    pages = [f"Page {s['page']}" for s in result['sources']]
    print(f"Sources: {pages}")

    chat_history.append({
        "question": q,
        "answer": result["answer"]
    })

# Test 3: Follow-up question
print(f"\n{'='*60}")
print("TEST 3: Follow-up question (conversation memory)")
print("="*60)
followup = "Can you explain that in simpler terms?"
print(f"Q: {followup}")

result = answer(followup, collection_name, chat_history)
print(f"\nAnswer:\n{result['answer']}")
print(f"Confidence: {result['confidence']}")