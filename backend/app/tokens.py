"""Anonymous client tokens.

CyberGuard has no accounts. The browser creates a long random secret and sends it in
the X-Client-Token header. The server stores only a SHA-256 hash of it, so a database
leak does not reveal usable tokens. This is NOT a login system: whoever holds the token
can read that history, and losing the token means losing access to it.
"""

import hashlib
import re

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{32,128}$")
MIN_DISTINCT_CHARS = 16  # random tokens easily pass; guessable ones like "aaaa..." do not


def is_valid_token(token) -> bool:
    return (
        isinstance(token, str)
        and TOKEN_RE.fullmatch(token) is not None
        and len(set(token)) >= MIN_DISTINCT_CHARS
    )


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
