# test_retriever.py
from retriever import retrieve, format_context

collection_name = "nasa_handbook_pdf"

queries = [
    "What is the Vee model in systems engineering?",
    "How does risk management work in NASA projects?",
    "What are the key decision points in system design?",
]

for query in queries:
    print(f"\n{'='*60}")
    print(f"Query: {query}")
    print('='*60)

    results = retrieve(query, collection_name)
    context = format_context(results)

    print("\nFormatted context:")
    print(context[:600])
    print("...")