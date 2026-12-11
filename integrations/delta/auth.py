"""Delta Exchange request-authentication helpers."""

from __future__ import annotations

import hashlib
import hmac


def build_request_signature(
    *,
    method: str,
    timestamp: str,
    path: str,
    query: str,
    body: str,
    api_secret: str,
) -> str:
    message = method.upper() + timestamp + path + query + body
    return hmac.new(
        api_secret.encode(), message.encode(), hashlib.sha256
    ).hexdigest()
