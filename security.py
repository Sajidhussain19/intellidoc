# security.py
import os
import re
import time
from collections import defaultdict

MAX_QUESTION_LENGTH = 1000
MAX_REQUESTS = 20
TIME_WINDOW = 60

request_log = defaultdict(list)

DANGEROUS_PATTERNS = [
    r'<script',
    r'javascript:',
    r'onclick',
    r'onerror',
]

ALLOWED_EXTENSIONS = {'.pdf', '.docx'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


def sanitize_question(question: str) -> tuple:
    if not question or not question.strip():
        return False, "Please enter a question."

    if len(question) > MAX_QUESTION_LENGTH:
        return False, f"Question too long. Max {MAX_QUESTION_LENGTH} chars."

    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, question, re.IGNORECASE):
            return False, "Question contains invalid content."

    return True, question.strip()


def check_rate_limit(user_id: str = "default") -> tuple:
    now = time.time()
    recent = request_log[user_id]
    recent = [t for t in recent if now - t < TIME_WINDOW]
    request_log[user_id] = recent

    if len(recent) >= MAX_REQUESTS:
        wait = int(TIME_WINDOW - (now - recent[0]))
        return False, f"Too many requests. Wait {wait} seconds."

    request_log[user_id].append(now)
    return True, ""


def validate_upload(filename: str, size: int) -> tuple:
    ext = os.path.splitext(filename)[1].lower()

    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Only PDF and DOCX allowed. Got: {ext}"

    if size > MAX_FILE_SIZE:
        size_mb = size / (1024 * 1024)
        return False, f"File too large ({size_mb:.1f}MB). Max 50MB."

    return True, filename