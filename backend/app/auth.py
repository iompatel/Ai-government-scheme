"""Authentication helpers: password hashing and session tokens.

Passwords use PBKDF2-HMAC-SHA256 from the standard library, so the demo
needs no extra packages. Sessions are opaque random tokens stored server
side with an expiry, validated on every privileged request.
"""
import hashlib
import secrets
import datetime
from .db import get_connection

# The working roles in this build.
ROLES = ("citizen", "admin")

ROLE_LABELS = {
    "citizen": "Citizen",
    "admin": "Administrator",
}

# Roles allowed to replay decisions and see the governance console.
STAFF_ROLES = ("admin",)

SESSION_HOURS = 24
_PBKDF2_ITERATIONS = 100_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), _PBKDF2_ITERATIONS
    ).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt, digest = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations)
        ).hex()
        return secrets.compare_digest(candidate, digest)
    except (ValueError, TypeError):
        return False


def create_session(citizen_id: str) -> tuple[str, str]:
    """Creates a session token; returns (token, expires_at ISO string)."""
    conn = get_connection()
    c = conn.cursor()
    token = secrets.token_urlsafe(32)
    expires = (datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=SESSION_HOURS)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    c.execute(
        "INSERT INTO user_session (token, citizen_id, expires_at, last_seen_at) "
        "VALUES (?, ?, ?, datetime('now'));",
        (token, citizen_id, expires),
    )
    conn.commit()
    conn.close()
    return token, expires


def delete_session(token: str, reason: str = "user_logout") -> None:
    conn = get_connection()
    conn.execute(
        "UPDATE user_session SET logged_out_at = COALESCE(logged_out_at, datetime('now')), "
        "logout_reason = COALESCE(logout_reason, ?) WHERE token = ?;",
        (reason, token),
    )
    conn.commit()
    conn.close()


def revoke_user_sessions(citizen_id: str, reason: str = "admin_deactivated") -> int:
    conn = get_connection()
    cursor = conn.execute(
        "UPDATE user_session SET logged_out_at = COALESCE(logged_out_at, datetime('now')), "
        "logout_reason = COALESCE(logout_reason, ?) "
        "WHERE citizen_id = ? AND logged_out_at IS NULL;",
        (reason, citizen_id),
    )
    conn.commit()
    conn.close()
    return cursor.rowcount


def user_from_token(token: str):
    """Returns the citizen row for a valid, unexpired token, else None."""
    if not token:
        return None
    conn = get_connection()
    row = conn.execute(
        """
        SELECT cz.* FROM user_session us
        JOIN citizen cz ON cz.citizen_id = us.citizen_id
        WHERE us.token = ? AND us.expires_at > datetime('now')
          AND us.logged_out_at IS NULL AND cz.erased_at IS NULL;
        """,
        (token,),
    ).fetchone()
    if row:
        conn.execute(
            "UPDATE user_session SET last_seen_at = datetime('now') WHERE token = ?;", (token,)
        )
        conn.commit()
    conn.close()
    return row


def token_from_authorization(header_value: str | None) -> str | None:
    if not header_value:
        return None
    parts = header_value.split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None
