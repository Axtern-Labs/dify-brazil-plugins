"""Offline CPF / CNPJ normalization and check-digit validation.

CNPJ supports both the classic numeric format and the alphanumeric format in force
since July 2026 (IN RFB 2.229/2024): the first 12 characters may be 0-9 or A-Z, the
last 2 (check digits) are always numeric. Each character is valued as ord(c) - 48
(so '0'..'9' -> 0..9 and 'A'..'Z' -> 17..42) and the usual modulo-11 rule applies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_CNPJ_W1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_CNPJ_W2 = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_CNPJ_RE = re.compile(r"^[0-9A-Z]{12}[0-9]{2}$")


def normalize(value: str) -> str:
    """Strip punctuation/whitespace and upper-case letters."""
    return re.sub(r"[^0-9A-Za-z]", "", str(value or "")).upper()


def only_digits(value: str) -> str:
    """Keep ASCII 0-9 only (\\D would also keep Arabic-Indic, full-width and other Unicode digits)."""
    return re.sub(r"[^0-9]", "", str(value or ""))


def _mod11(values: list[int], weights: tuple[int, ...]) -> int:
    rest = sum(v * w for v, w in zip(values, weights)) % 11
    return 0 if rest < 2 else 11 - rest


def is_valid_cnpj(value: str) -> bool:
    cnpj = normalize(value)
    if not _CNPJ_RE.match(cnpj):
        return False
    if len(set(cnpj)) == 1:
        return False
    vals = [ord(c) - 48 for c in cnpj[:12]]
    dv1 = _mod11(vals, _CNPJ_W1)
    dv2 = _mod11(vals + [dv1], _CNPJ_W2)
    return cnpj[12:] == f"{dv1}{dv2}"


def is_valid_cpf(value: str) -> bool:
    cpf = only_digits(value)
    if len(cpf) != 11 or len(set(cpf)) == 1:
        return False
    nums = [int(c) for c in cpf]
    for size in (9, 10):
        total = sum(n * w for n, w in zip(nums[:size], range(size + 1, 1, -1)))
        dv = (total * 10) % 11 % 10
        if dv != nums[size]:
            return False
    return True


def format_cnpj(value: str) -> str:
    c = normalize(value)
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}" if len(c) == 14 else c


def format_cpf(value: str) -> str:
    c = only_digits(value)
    return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}" if len(c) == 11 else c


@dataclass(frozen=True)
class DocumentCheck:
    valid: bool
    type: str  # "cpf" | "cnpj" | "unknown"
    normalized: str
    formatted: str
    reason: str

    def as_dict(self) -> dict:
        return {
            "valid": self.valid,
            "type": self.type,
            "normalized": self.normalized,
            "formatted": self.formatted,
            "reason": self.reason,
        }


def check_document(value: str) -> DocumentCheck:
    norm = normalize(value)
    if not norm:
        return DocumentCheck(False, "unknown", "", "", "Empty document.")
    if len(norm) == 11 and norm.isdigit():
        ok = is_valid_cpf(norm)
        return DocumentCheck(ok, "cpf", norm, format_cpf(norm), "OK" if ok else "Invalid CPF check digits.")
    if len(norm) == 14:
        if not _CNPJ_RE.match(norm):
            return DocumentCheck(
                False, "cnpj", norm, norm,
                "Invalid CNPJ format: the first 12 characters must be 0-9 or A-Z and the last 2 must be digits.",
            )
        ok = is_valid_cnpj(norm)
        return DocumentCheck(ok, "cnpj", norm, format_cnpj(norm), "OK" if ok else "Invalid CNPJ check digits.")
    return DocumentCheck(
        False, "unknown", norm, norm,
        f"Expected 11 characters (CPF) or 14 characters (CNPJ), got {len(norm)}.",
    )
