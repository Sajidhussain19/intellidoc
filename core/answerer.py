# core/answerer.py
import os
import re
import json
from openai import OpenAI
from dotenv import load_dotenv
from typing import List, Optional
from core.retriever import retrieve, format_context

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """You are an expert AI assistant combining document knowledge with domain expertise.

ANSWER STRATEGY — follow this order:
1. Search the provided DOCUMENT CONTEXT for relevant information
2. Cite page numbers when using document content: (Page X)
3. If the document has partial information — extend it using your
   expert domain knowledge to give a COMPLETE answer
4. Clearly label the source of each part:
   - "[From document, Page X]" for document content
   - "[Domain expertise]" for your training knowledge

FOR TECHNICAL / TROUBLESHOOTING QUESTIONS:
- Always provide the COMPLETE resolution path
- Include ALL relevant T-codes, transaction codes, commands
- Include verification steps after each action
- Include edge cases and what to do if a step fails
- Structure with numbered steps and sub-steps
- Never say "consult support" without first giving all resolvable steps

FOR SAP / ERP questions specifically:
- You have deep knowledge of SAP ECC, EWM, WM, SD, MM modules
- Use this knowledge to supplement what the document provides
- Give standard SAP troubleshooting methodology

FORMATTING:
- Use **bold** for important terms and T-codes
- Use numbered lists for sequential steps
- Use bullet points for options/conditions
- Use headers for major sections

CONFIDENCE:
At the end add: Confidence: HIGH / MEDIUM / LOW
HIGH = primarily from document
MEDIUM = mix of document + domain knowledge
LOW = primarily from domain knowledge (document had little)
"""

def answer(
    question: str,
    collection_name: str,
    chat_history: List[dict] = None,
    persona: Optional[dict] = None,
    top_k: int = 8
) -> dict:
    """
    Main answer function.
    Retrieves context, applies persona, generates expert response.
    """

    # Step 1: Retrieve relevant chunks
    results = retrieve(question, collection_name, top_k=top_k)

    if not results:
        return {
            "answer": "I could not find relevant information in the document.",
            "sources": [],
            "confidence": "LOW",
            "context_used": [],
            "question": question
        }

    # Step 2: Format context
    context = format_context(results)

    # Step 3: Persona injection
    persona_context = ""
    if persona:
        persona_context = f"""
You are acting as: {persona.get('assistant_name', 'Document Expert')}
Domain expertise: {persona.get('domain', 'General')}
{persona.get('expertise', '')}

Apply this domain expertise when structuring your answer.
"""

    # Step 4: Build conversation history
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if chat_history:
        for turn in chat_history[-3:]:
            messages.append({"role": "user", "content": turn["question"]})
            messages.append({"role": "assistant", "content": turn["answer"]})

    # Step 5: Build final prompt
    user_message = f"""
{persona_context}
DOCUMENT CONTEXT:
{context}

QUESTION: {question}

Provide a COMPLETE, professional answer.
- Use document context as primary source with page citations (Page X)
- For troubleshooting: give ALL steps including verification and edge cases
- For technical questions: include exact commands, T-codes, transaction codes
- Structure with clear headers and numbered steps
- Do NOT stop mid-answer
End with a Confidence line (HIGH/MEDIUM/LOW).
"""
    messages.append({"role": "user", "content": user_message})

    # Step 6: Call GPT-4o
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=messages,
        temperature=0.2,
        max_tokens=2000
    )

    answer_text = response.choices[0].message.content.strip()

    # Step 7: Extract and clean
    confidence = extract_confidence(answer_text)
    sources = extract_sources(results)
    clean_answer = clean_confidence_line(answer_text)

    return {
        "answer": clean_answer,
        "sources": sources,
        "confidence": confidence,
        "context_used": results,
        "question": question
    }


def extract_confidence(answer_text: str) -> str:
    match = re.search(
        r'Confidence:\s*(HIGH|MEDIUM|LOW)',
        answer_text, re.IGNORECASE
    )
    return match.group(1).upper() if match else "MEDIUM"


def clean_confidence_line(answer_text: str) -> str:
    return re.sub(
        r'\n?Confidence:\s*(HIGH|MEDIUM|LOW)\s*$',
        '', answer_text, flags=re.IGNORECASE
    ).strip()


def extract_sources(results: List[dict]) -> List[dict]:
    sources = []
    seen_pages = set()
    for result in results:
        meta = result.get("metadata", {})
        page = meta.get("page_number")
        if page and page not in seen_pages:
            seen_pages.add(page)
            sources.append({
                "page": page,
                "file": meta.get("source_file", "Unknown"),
                "section": meta.get("section_number", ""),
                "section_title": meta.get("section_title", ""),
                "similarity": round(result.get("similarity", 0), 3)
            })
    sources.sort(key=lambda x: x["page"])
    return sources


def generate_document_summary(
    collection_name: str,
    document_name: str
) -> str:
    overview_results = retrieve(
        "Summarize the main purpose, audience, and key takeaways.",
        collection_name, top_k=8
    )
    context = format_context(overview_results)

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": "You are a professional document summarizer."
            },
            {
                "role": "user",
                "content": (
                    f"Summarize '{document_name}' based on this context:\n\n"
                    f"{context}\n\nProvide 150-200 words covering: "
                    f"what it is, who it's for, main topics, key concepts."
                )
            }
        ],
        temperature=0.3,
        max_tokens=400
    )
    return response.choices[0].message.content.strip()


def generate_document_persona(
    collection_name: str,
    filename: str
) -> dict:
    """
    Analyses document and creates a domain-specific AI persona
    with suggested questions tailored to the document content.
    """
    overview = retrieve(
        "What is this document about? What domain, processes, and "
        "technical concepts does it cover?",
        collection_name, top_k=6
    )
    context = format_context(overview)

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": "You are an expert at analysing documents and creating AI personas."
            },
            {
                "role": "user",
                "content": f"""
Analyse this document and create a specialised AI assistant persona.

Filename: {filename}
Content:
{context}

Return a JSON object with EXACTLY these fields:
{{
  "assistant_name": "specific expert name e.g. 'SAP EWM Support Specialist' or 'NASA Systems Engineer'",
  "domain": "one-line domain e.g. 'Supply Chain & Warehouse Management'",
  "expertise": "2-3 sentences describing what this expert knows and can help with",
  "suggested_questions": [
    "specific question relevant to THIS document",
    "specific question relevant to THIS document",
    "specific question relevant to THIS document",
    "specific question relevant to THIS document",
    "specific question relevant to THIS document"
  ],
  "chat_placeholder": "domain-specific placeholder text for the chat input",
  "accent_color": "one of: purple, blue, green, amber, red, cyan",
  "emoji": "one relevant emoji"
}}

Make suggested_questions SPECIFIC to this document's actual content.
Return ONLY valid JSON.
"""
            }
        ],
        temperature=0.3,
        response_format={"type": "json_object"}
    )

    try:
        data = json.loads(response.choices[0].message.content)
        # Validate required fields exist
        required = [
            "assistant_name", "domain", "expertise",
            "suggested_questions", "chat_placeholder",
            "accent_color", "emoji"
        ]
        for field in required:
            if field not in data:
                raise ValueError(f"Missing field: {field}")
        return data
    except Exception:
        return {
            "assistant_name": "Document Expert",
            "domain": "General Documentation",
            "expertise": (
                "I have analysed this document thoroughly and can answer "
                "detailed questions about its content, processes, and concepts."
            ),
            "suggested_questions": [
                "What is this document about?",
                "What are the main processes covered?",
                "What are the key concepts I should know?",
                "What are the most important steps to follow?",
                "Are there any troubleshooting guides in this document?"
            ],
            "chat_placeholder": "Ask anything about this document...",
            "accent_color": "purple",
            "emoji": "📄"
        }