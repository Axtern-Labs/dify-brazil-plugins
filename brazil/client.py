"""Thin HTTP client for BrasilAPI (https://brasilapi.com.br).

Contract used by every tool:
- 200 -> parsed JSON (optionally checked against an expected top-level type)
- 404 -> None (the caller reports "not found", which is not an error)
- 400 -> ValueError with BrasilAPI's own message (bad input such as an invalid CNPJ)
- anything else / network failure -> BrasilApiError with a short, credential-free message

Hardening:
- Redirects are never followed (a compromised or misconfigured upstream must not be able
  to point the plugin at internal hosts such as cloud metadata endpoints).
- Bodies are streamed and capped at MAX_BYTES after decompression (no memory blow-up from
  huge or gzip-bomb responses).
- Each request has a total wall-clock deadline, not just per-socket-operation timeouts, so
  a slow-drip server cannot hold a call open indefinitely. Callers making several requests
  can pass a shared, earlier deadline.
"""

from __future__ import annotations

import json
import time
from typing import Any

import requests

from brazil.sanitize import clean_text

BASE_URL = "https://brasilapi.com.br/api"
CONNECT_TIMEOUT = 5.0  # seconds
READ_TIMEOUT = 20.0  # seconds, per socket read
REQUEST_DEADLINE = 25.0  # seconds, total per request
MAX_BYTES = 5 * 1024 * 1024  # decompressed body limit
CHUNK_SIZE = 64 * 1024
USER_AGENT = "axternlabs-dify-brazil-data/0.1.0"

_TIMEOUT_MSG = "BrasilAPI did not respond in time. Please try again."
_SHAPE_MSG = "BrasilAPI returned a response in an unexpected format."


class BrasilApiError(Exception):
    """Upstream failure that the user cannot fix by changing the input."""


def get_json(
    path: str,
    params: dict[str, Any] | None = None,
    *,
    expect: type | None = None,
    deadline: float | None = None,
) -> Any | None:
    """GET a BrasilAPI path. `expect` (dict or list) validates the top-level JSON type;
    `deadline` is an absolute time.monotonic() value shared across several calls."""
    url = f"{BASE_URL}/{path.lstrip('/')}"
    now = time.monotonic()
    deadline = min(deadline, now + REQUEST_DEADLINE) if deadline is not None else now + REQUEST_DEADLINE
    remaining = deadline - now
    if remaining <= 0:
        raise BrasilApiError(_TIMEOUT_MSG)

    try:
        with requests.get(
            url,
            params=params,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            timeout=(min(CONNECT_TIMEOUT, remaining), min(READ_TIMEOUT, remaining)),
            allow_redirects=False,
            stream=True,
        ) as resp:
            status = resp.status_code
            if 300 <= status < 400:
                raise BrasilApiError(f"BrasilAPI returned an unexpected redirect (HTTP {status}); it was not followed.")
            body = read_limited(resp, deadline)
    except requests.Timeout as exc:
        raise BrasilApiError(_TIMEOUT_MSG) from exc
    except requests.RequestException as exc:
        raise BrasilApiError(f"Could not reach BrasilAPI ({exc.__class__.__name__}).") from exc

    if status == 404:
        return None
    if status == 400:
        raise ValueError(_message(body) or "BrasilAPI rejected the input as invalid.")
    if status == 429:
        raise BrasilApiError("BrasilAPI rate limit reached. Wait a moment and try again.")
    if not 200 <= status < 300:
        detail = _message(body)
        raise BrasilApiError(f"BrasilAPI returned HTTP {status}" + (f": {detail}" if detail else "."))
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise BrasilApiError("BrasilAPI returned a response that is not valid JSON.") from exc
    if expect is not None and not isinstance(data, expect):
        raise BrasilApiError(_SHAPE_MSG)
    return data


def read_limited(resp: requests.Response, deadline: float) -> bytes:
    """Read the (decompressed) body, enforcing MAX_BYTES and the wall-clock deadline."""
    length = resp.headers.get("Content-Length", "")
    if length.isdigit() and int(length) > MAX_BYTES:
        raise BrasilApiError("BrasilAPI response is too large.")
    buf = bytearray()
    for chunk in resp.iter_content(CHUNK_SIZE):
        buf += chunk
        if len(buf) > MAX_BYTES:
            raise BrasilApiError("BrasilAPI response is too large.")
        if time.monotonic() > deadline:
            raise BrasilApiError(_TIMEOUT_MSG)
    return bytes(buf)


def dicts(value: Any) -> list[dict]:
    """The dict items of a list from the upstream response; anything else is dropped."""
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def obj(value: Any) -> dict:
    """`value` if it is a dict, else an empty dict (for optional nested objects)."""
    return value if isinstance(value, dict) else {}


def _message(body: bytes) -> str:
    try:
        data = json.loads(body)
    except ValueError:
        return ""
    if isinstance(data, dict):
        return clean_text(str(data.get("message") or ""), limit=300)
    return ""
