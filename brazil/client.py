"""Thin HTTP client for BrasilAPI (https://brasilapi.com.br).

Contract used by every tool:
- 200 -> parsed JSON
- 404 -> None (the caller reports "not found", which is not an error)
- 400 -> ValueError with BrasilAPI's own message (bad input such as an invalid CNPJ)
- anything else / network failure -> BrasilApiError with a short, credential-free message
"""

from __future__ import annotations

from typing import Any

import requests

BASE_URL = "https://brasilapi.com.br/api"
TIMEOUT = (5, 20)  # (connect, read) seconds
USER_AGENT = "axternlabs-dify-brazil-data/0.1.0"


class BrasilApiError(Exception):
    """Upstream failure that the user cannot fix by changing the input."""


def get_json(path: str, params: dict[str, Any] | None = None) -> Any | None:
    url = f"{BASE_URL}/{path.lstrip('/')}"
    try:
        resp = requests.get(
            url,
            params=params,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            timeout=TIMEOUT,
        )
    except requests.Timeout as exc:
        raise BrasilApiError("BrasilAPI did not respond in time. Please try again.") from exc
    except requests.RequestException as exc:
        raise BrasilApiError(f"Could not reach BrasilAPI ({exc.__class__.__name__}).") from exc

    if resp.status_code == 404:
        return None
    if resp.status_code == 400:
        raise ValueError(_message(resp) or "BrasilAPI rejected the input as invalid.")
    if resp.status_code == 429:
        raise BrasilApiError("BrasilAPI rate limit reached. Wait a moment and try again.")
    if not resp.ok:
        detail = _message(resp)
        raise BrasilApiError(f"BrasilAPI returned HTTP {resp.status_code}" + (f": {detail}" if detail else "."))
    try:
        return resp.json()
    except ValueError as exc:
        raise BrasilApiError("BrasilAPI returned a response that is not valid JSON.") from exc


def _message(resp: requests.Response) -> str:
    try:
        body = resp.json()
    except ValueError:
        return ""
    if isinstance(body, dict):
        return str(body.get("message") or "")[:300]
    return ""
