"""Deterministic, offline PII rule engine with Unicode code-point offsets.

This is a feasibility prototype, not a comprehensive privacy guarantee.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import re
import unicodedata

MAX_CHARS = 10_000

@dataclass(frozen=True)
class Entity:
    start: int
    end: int
    label: str
    score: float
    source: str

    def to_dict(self):
        return asdict(self)

# Format-only identifier matching. These are *not* identity validations.
# EMAIL end guard: reject a following word char/hyphen or a '.' that starts another
# domain label, but allow sentence punctuation such as a trailing '.' (not consumed).
EMAIL = re.compile(r'(?<![\w.+-])[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?![\w-]|\.[\w-])', re.UNICODE)
PHONE = re.compile(r'(?<!\w)(?:\+\s*91[\s-]?)?[6-9][\s-]?(?:\d[\s-]?){9}(?!\w)', re.UNICODE)
PIN = re.compile(r'(?<!\w)[1-9]\d{5}(?!\w)', re.UNICODE)
ID = re.compile(r'(?<!\w)(?:\d[ -]?){11}\d(?!\w)', re.UNICODE)
# Explicit cue phrases: high-precision PERSON recognition, not general NER.
PERSON_CUES = re.compile(
    r'(?i)(?:\bmy\s+name\s+is\s+|\bmera\s+naam\s+|\bmera\s+nam\s+|'
    r'\bname\s*[:=]\s*|मेरा\s+नाम\s+|मेरा\s+नाम\s+है\s*|नाम\s*[:：]\s*)'
    r'([A-Za-z][A-Za-z]*(?:\s+[A-Z][a-z]+){0,2}|[\u0900-\u097F]+(?:\s+[\u0900-\u097F]+){0,2})'
)
PHONE_CONTEXT = ('phone', 'mobile', 'contact', 'number', 'call', 'mob', 'फोन', 'मोबाइल', 'नंबर', 'number', 'phone no')
PIN_CONTEXT = ('pin', 'pincode', 'postal', 'zip', 'पिन', 'पिनकोड', 'postcode')
ID_CONTEXT = ('aadhaar', 'aadhar', 'आधार', 'identity', 'id no', 'id number')


def _ascii_digits(text: str) -> str:
    """One-to-one numeric normalization. Never changes string length or offsets."""
    chars = []
    for c in text:
        try:
            chars.append(str(unicodedata.decimal(c)))
        except (ValueError, TypeError):
            chars.append(c)
    return ''.join(chars)


def _has_context(text: str, start: int, cues: tuple[str, ...], radius: int = 45) -> bool:
    window = text[max(0, start-radius):start].lower()
    return any(cue in window for cue in cues)


def rules_detect(text: str) -> list[Entity]:
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    if len(text) > MAX_CHARS:
        raise ValueError(f'text exceeds {MAX_CHARS} Unicode code points')
    normalized = _ascii_digits(text)
    found: list[Entity] = []
    for m in EMAIL.finditer(text):
        found.append(Entity(m.start(), m.end(), 'EMAIL', 0.99, 'rules'))
    for m in PHONE.finditer(normalized):
        # Non-contextual format match; intentionally imperfect, reviewed in UI.
        found.append(Entity(m.start(), m.end(), 'PHONE', 0.92, 'rules'))
    for m in PIN.finditer(normalized):
        if _has_context(text, m.start(), PIN_CONTEXT):
            found.append(Entity(m.start(), m.end(), 'POSTAL_CODE', 0.90, 'rules'))
    for m in ID.finditer(normalized):
        if _has_context(text, m.start(), ID_CONTEXT):
            found.append(Entity(m.start(), m.end(), 'ID_LIKE', 0.80, 'rules'))
    for m in PERSON_CUES.finditer(text):
        name = m.group(1)
        # Exclude obvious connectors accidentally consumed by the cue-based heuristic.
        if name.lower() not in {'hai', 'is', 'my', 'mera', 'please', 'hai please'}:
            found.append(Entity(m.start(1), m.end(1), 'PERSON', 0.65, 'cue'))
    return reconcile(text, found)


def reconcile(text: str, entities: list[Entity]) -> list[Entity]:
    """Deterministically keep non-overlapping spans, prefer exact-format entities.

    UI users may add manual spans and then review all selections.
    """
    valid = []
    for e in entities:
        if not (0 <= e.start < e.end <= len(text)):
            raise ValueError('invalid entity offset')
        if e.label not in {'EMAIL', 'PHONE', 'POSTAL_CODE', 'ID_LIKE', 'PERSON', 'ADDRESS'}:
            raise ValueError('unsupported label')
        valid.append(e)
    priority = {'EMAIL': 0, 'PHONE': 1, 'ID_LIKE': 2, 'POSTAL_CODE': 3, 'ADDRESS': 4, 'PERSON': 5}
    ordered = sorted(valid, key=lambda e: (priority[e.label], -e.score, -(e.end-e.start), e.start))
    kept = []
    for e in ordered:
        if not any(e.start < k.end and k.start < e.end for k in kept):
            kept.append(e)
    return sorted(kept, key=lambda e: (e.start, e.end))


def sanitize(text: str, entities: list[Entity]) -> tuple[str, list[dict]]:
    """Redact accepted spans from right to left, preserving the raw text elsewhere.

    Never sends entity values back in the API response mapping.
    """
    chosen = reconcile(text, entities)
    counts: dict[str, int] = {}
    mapping = []
    sanitized = text
    occupied_tokens = set(re.findall(r'\[PII_[A-Z_]+_\d+\]', text))
    for e in chosen:
        counts[e.label] = counts.get(e.label, 0) + 1
        n = counts[e.label]
        placeholder = f'[PII_{e.label}_{n}]'
        while placeholder in text or placeholder in occupied_tokens:
            n += 1
            placeholder = f'[PII_{e.label}_{n}]'
        counts[e.label] = n
        occupied_tokens.add(placeholder)
        mapping.append({'start': e.start, 'end': e.end, 'label': e.label, 'placeholder': placeholder})
    for e, m in reversed(list(zip(chosen, mapping))):
        sanitized = sanitized[:e.start] + m['placeholder'] + sanitized[e.end:]
    return sanitized, mapping
