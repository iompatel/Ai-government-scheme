"""Rate limiting: sliding-window counters and exponential auth backoff.

In-memory and thread-safe. Correct for the single-process demo; a production
deployment with multiple workers must move the counters to a shared store
(Redis or the database). Every threshold comes from config, nothing hardcoded.
"""
import threading
import time
from collections import defaultdict, deque

from .config import (
    RATE_LIMIT_ENABLED,
    AUTH_BACKOFF_BASE_S,
    AUTH_BACKOFF_MAX_S,
    AUTH_MAX_DISTINCT_ACCOUNTS_PER_IP,
)

_lock = threading.Lock()
_windows: dict[str, deque] = defaultdict(deque)

# Failed authentication attempts -> exponential backoff state.
# Keyed by "account" (email), "ip:<addr>" and "ipacct:<addr>:<email>".
_backoff: dict[str, dict] = defaultdict(lambda: {"fails": 0, "locked_until": 0.0})

# Distinct accounts seen per IP during registration attempts (enumeration guard).
_accounts_per_ip: dict[str, set] = defaultdict(set)


class RateLimitExceeded(Exception):
    def __init__(self, retry_after_s: int, reason: str = "rate limit"):
        self.retry_after_s = max(1, int(retry_after_s))
        self.reason = reason
        super().__init__(f"{reason}: retry after {self.retry_after_s}s")


def client_ip(request) -> str:
    """Best-effort client IP. Trusts X-Forwarded-For only when it exists
    (the demo runs without a proxy); behind a real proxy a trusted-proxy
    allowlist must decide this instead."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check_rate(bucket: str, identifier: str, limit_per_min: int) -> None:
    """Sliding 60-second window. Raises RateLimitExceeded when over the limit."""
    if not RATE_LIMIT_ENABLED or limit_per_min <= 0:
        return
    now = time.time()
    key = f"{bucket}:{identifier}"
    with _lock:
        q = _windows[key]
        cutoff = now - 60
        while q and q[0] <= cutoff:
            q.popleft()
        if len(q) >= limit_per_min:
            retry_after = 60 - (now - q[0]) + 1
            raise RateLimitExceeded(retry_after, f"{bucket} limit")
        q.append(now)


def auth_lockout_remaining(*identifiers: str) -> int:
    """Seconds left in the current exponential lockout for any identifier."""
    if not RATE_LIMIT_ENABLED:
        return 0
    now = time.time()
    with _lock:
        remaining = 0
        for ident in identifiers:
            state = _backoff.get(ident)
            if state and state["locked_until"] > now:
                remaining = max(remaining, state["locked_until"] - now)
        return remaining


def register_auth_failure(*identifiers: str) -> int:
    """Records a failed attempt and grows the exponential lockout.
    Returns the new lockout duration in seconds (base * 2^fails, capped).
    Not a permanent blockout: the counter decays when attempts stop."""
    now = time.time()
    with _lock:
        duration = AUTH_BACKOFF_BASE_S
        for ident in identifiers:
            state = _backoff[ident]
            # Decay: failures older than twice the cap stop counting
            if state["locked_until"] and state["locked_until"] < now - AUTH_BACKOFF_MAX_S:
                state["fails"] = 0
            state["fails"] += 1
            duration = min(AUTH_BACKOFF_BASE_S * (2 ** (state["fails"] - 1)), AUTH_BACKOFF_MAX_S)
            state["locked_until"] = now + duration
        return duration


def clear_auth_failures(*identifiers: str) -> None:
    with _lock:
        for ident in identifiers:
            _backoff.pop(ident, None)


def note_account_for_ip(ip: str, email: str) -> None:
    """Tracks how many distinct accounts one IP has touched during auth,
    to slow large-scale credential stuffing without locking anyone out."""
    if not RATE_LIMIT_ENABLED:
        return
    with _lock:
        _accounts_per_ip[ip].add(email)


def distinct_account_limit_hit(ip: str) -> bool:
    if not RATE_LIMIT_ENABLED:
        return False
    with _lock:
        return len(_accounts_per_ip[ip]) > AUTH_MAX_DISTINCT_ACCOUNTS_PER_IP
