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

# Optional Natural Language Inference model. Disabled by default so the MVP
# remains lightweight; enable it explicitly after installing requirements-nli.txt.
NLI_ENABLED = os.getenv("CLAIMTRACE_NLI_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
NLI_MODEL_NAME = os.getenv("CLAIMTRACE_NLI_MODEL", "cross-encoder/nli-deberta-v3-small")
NLI_DEVICE = os.getenv("CLAIMTRACE_NLI_DEVICE", "cpu").strip().lower()
NLI_MAX_LENGTH = int(os.getenv("CLAIMTRACE_NLI_MAX_LENGTH", "384"))
NLI_BATCH_SIZE = int(os.getenv("CLAIMTRACE_NLI_BATCH_SIZE", "8"))
NLI_NUM_THREADS = int(os.getenv("CLAIMTRACE_NLI_NUM_THREADS", "2"))
NLI_ENTAILMENT_THRESHOLD = float(os.getenv("CLAIMTRACE_NLI_ENTAILMENT_THRESHOLD", "0.72"))
NLI_CONTRADICTION_THRESHOLD = float(os.getenv("CLAIMTRACE_NLI_CONTRADICTION_THRESHOLD", "0.72"))
NLI_PARTIAL_THRESHOLD = float(os.getenv("CLAIMTRACE_NLI_PARTIAL_THRESHOLD", "0.52"))
NLI_DECISION_MARGIN = float(os.getenv("CLAIMTRACE_NLI_DECISION_MARGIN", "0.15"))
