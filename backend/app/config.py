from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("CLAIMTRACE_DB_PATH", str(BASE_DIR / "claimtrace.db")))
CACHE_TTL_SECONDS = int(os.getenv("CLAIMTRACE_CACHE_TTL", str(7 * 24 * 3600)))

CROSSREF_EMAIL = os.getenv("CROSSREF_EMAIL", "claimtrace@example.org")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

DEFAULT_ABSTENTION_THRESHOLD = float(os.getenv("DEFAULT_ABSTENTION_THRESHOLD", "0.60"))
REQUEST_TIMEOUT_SECONDS = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "10.0"))

USER_AGENT = f"ClaimTrace/0.1 (mailto:{CROSSREF_EMAIL})"

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
