"""B0: naive regex baseline (plan §12.2) — no cues, no Unicode digits, no names/addresses."""
from __future__ import annotations

import re

_PATTERNS = [
    ('EMAIL', re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')),
    ('ID_LIKE', re.compile(r'(?<![0-9])[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4}(?![0-9])')),
    ('PHONE', re.compile(r'(?<![0-9])(?:\+91[ -]?)?[6-9][0-9]{4}[ -]?[0-9]{5}(?![0-9])')),
    ('POSTAL_CODE', re.compile(r'(?<![0-9])[1-9][0-9]{5}(?![0-9])')),
]


def naive_detect(text: str) -> list[tuple[int, int, str]]:
    """First pattern in list order wins on overlap; returns sorted (start, end, label)."""
    taken: list[tuple[int, int, str]] = []
    for label, pattern in _PATTERNS:
        for m in pattern.finditer(text):
            if not any(m.start() < e and s < m.end() for s, e, _ in taken):
                taken.append((m.start(), m.end(), label))
    return sorted(taken)
