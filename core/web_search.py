# core/web_search.py
# Tavily web search fallback
# Used when document doesn't contain the answer

import os
from tavily import TavilyClient
from dotenv import load_dotenv

load_dotenv()

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


def search_web(query: str) -> dict:
    """
    Searches the web using Tavily API.
    Returns answer + sources.

    Called when RAG returns LOW confidence
    or "I cannot find this information".
    """
    try:
        response = client.search(
            query=query,
            search_depth="basic",
            max_results=3,
            include_answer=True
        )

        return {
            "answer": response.get("answer", ""),
            "sources": [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", "")[:200]
                }
                for r in response.get("results", [])
            ],
            "success": True
        }

    except Exception as e:
        return {
            "answer": "",
            "sources": [],
            "success": False,
            "error": str(e)
        }


def should_use_web_search(answer: str, confidence: str) -> bool:
    """
    Decides if web search fallback should be triggered.

    Triggers when:
    - Confidence is LOW
    - Answer contains "cannot find"
    - Answer contains "not in the document"
    """
    if confidence == "LOW":
        return True

    trigger_phrases = [
        "cannot find this information",
        "not in the document",
        "not mentioned in",
        "no information about",
        "i don't have information"
    ]

    answer_lower = answer.lower()
    return any(phrase in answer_lower for phrase in trigger_phrases)