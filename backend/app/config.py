import os
import time
import random

ENGINE_VERSION = "3.0.0"
OPERATOR_REGISTRY_VERSION = "1.0.0"
UNIT_TABLE_VERSION = "1.0.0"
CONTRACT_VERSION = "1.0.0"

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./yojanamitra.db")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_CONNECT_TIMEOUT_S = float(os.environ.get("GEMINI_CONNECT_TIMEOUT_S", "2.0"))
GEMINI_READ_TIMEOUT_S = float(os.environ.get("GEMINI_READ_TIMEOUT_S", "6.0"))

# --- Secrets (must come from the environment; defaults are demo-only) ---
# Fixed OTP for the DPDP erasure demo. Production must replace this with real
# SMS delivery and per-request codes; the fixed value must never ship as-is.
DEMO_ERASURE_OTP = os.environ.get("DEMO_ERASURE_OTP", "123456")

# --- CORS ---
ALLOWED_ORIGINS = [
    o.strip() for o in os.environ.get(
        "ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",") if o.strip()
]

# --- Rate limiting (all thresholds configurable; sliding 60-second windows) ---
RATE_LIMIT_ENABLED = os.environ.get("RATE_LIMIT_ENABLED", "1") == "1"

# Authentication routes: strict. Attempts per IP per minute; on repeated
# failures an exponential lockout applies per account (and per IP), not a
# permanent block.
RATE_LIMIT_AUTH_PER_MIN = int(os.environ.get("RATE_LIMIT_AUTH_PER_MIN", "10"))
AUTH_BACKOFF_BASE_S = float(os.environ.get("AUTH_BACKOFF_BASE_S", "5"))
AUTH_BACKOFF_MAX_S = float(os.environ.get("AUTH_BACKOFF_MAX_S", "900"))
AUTH_MAX_DISTINCT_ACCOUNTS_PER_IP = int(os.environ.get("AUTH_MAX_DISTINCT_ACCOUNTS_PER_IP", "10"))

# Expensive AI extraction: own, stricter bucket.
RATE_LIMIT_EXTRACT_PER_MIN = int(os.environ.get("RATE_LIMIT_EXTRACT_PER_MIN", "10"))

# Public read-only endpoints (scheme catalogue, consent notice, health).
RATE_LIMIT_PUBLIC_PER_MIN = int(os.environ.get("RATE_LIMIT_PUBLIC_PER_MIN", "60"))

# Everything else (screening, applications, admin): looser, still bounded.
RATE_LIMIT_API_PER_MIN = int(os.environ.get("RATE_LIMIT_API_PER_MIN", "120"))

# Per-session DPDP screening budgets (separate from per-IP minute limits).
ANON_EXTRACT_BUDGET = int(os.environ.get("ANON_EXTRACT_BUDGET", "50"))
ANON_CHECK_BUDGET = int(os.environ.get("ANON_CHECK_BUDGET", "50"))

# --- Logging ---
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")

# 26-char Crockford Base32 alphabet (no I, L, O, U)
CROCKFORD_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"

def generate_crockford_ulid() -> str:
    """Generates a 26-character Crockford Base32 string (timestamp + randomness).
    Matches the pattern: ^[0-9ABCDEFGHJKMNPQRSTVWXYZ]{26}$
    """
    ts_ms = int(time.time() * 1000)
    # 10 chars of timestamp
    time_chars = []
    t = ts_ms
    for _ in range(10):
        time_chars.append(CROCKFORD_ALPHABET[t % 32])
        t //= 32
    time_chars.reverse()
    
    # 16 chars of randomness
    rand_chars = [random.choice(CROCKFORD_ALPHABET) for _ in range(16)]
    return "".join(time_chars) + "".join(rand_chars)
