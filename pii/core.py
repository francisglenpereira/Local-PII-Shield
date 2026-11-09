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
# PHONE: separators only *between* digits, so the span always ends on a digit.
PHONE = re.compile(r'(?<!\w)(?:\+\s*91[\s-]?)?[6-9](?:[\s-]?\d){9}(?!\w)', re.UNICODE)
# PAN-like format (5 letters, 4 digits, 1 letter); accepted only with an ID cue. Format only.
PAN = re.compile(r'(?<![A-Za-z0-9])[A-Z]{5}[0-9]{4}[A-Z](?![A-Za-z0-9])')
PIN = re.compile(r'(?<!\w)[1-9]\d{5}(?!\w)', re.UNICODE)
ID = re.compile(r'(?<!\w)(?:\d[ -]?){11}\d(?!\w)', re.UNICODE)
# Explicit cue phrases: high-precision PERSON recognition, not general NER.
# Devanagari letters/marks + ZWNJ/ZWJ; excludes danda (U+0964/5), digits and U+0970.
_DEV = '\u0900-\u0963\u0971-\u097F\u200C\u200D'
_HONORIFIC = r'(?:(?:Mr|Mrs|Ms|Dr|Shri|Smt|Kumari)\.?[ \t]+|(?:श्रीमती|श्री|डॉ\.?|कुमारी)[ \t]+)?'
# Cue (case-insensitive only inside the cue) -> optional honorific -> up to 4 candidate
# tokens on one line. _person_span() then trims at the first non-name word.
PERSON_CUES = re.compile(
    r'(?:(?i:\bmy\s+name\s+is|\bmera\s+naa?m(?:\s+hai)?)\s+|(?i:\bname)\s*[:=]\s*|'
    r'मेरा\s+नाम(?:\s+है)?\s+|नाम\s*[:：]\s*)' + _HONORIFIC +
    r'([A-Za-z]+(?:[ \t]+[A-Za-z]+){0,3}|[' + _DEV + r']+(?:[ \t]+[' + _DEV + r']+){0,3})'
)
_NAME_TOKEN = re.compile(r'[A-Za-z]+|[' + _DEV + r']+')
# Words that end a cue-introduced name (copulas, postpositions, connectors, honorific -ji).
_NAME_STOP = frozenset({
    'hai', 'hain', 'hoon', 'hun', 'hu', 'tha', 'thi', 'aur', 'and', 'or', 'but', 'is', 'am',
    'was', 'from', 'the', 'here', 'please', 'my', 'mera', 'meri', 'naam', 'nam', 'ji', 'ko',
    'ne', 'ka', 'ki', 'ke', 'se', 'me', 'mein', 'main', 'i',
    'है', 'हैं', 'हूँ', 'हूं', 'था', 'थी', 'और', 'का', 'की', 'के', 'को', 'ने', 'से', 'में',
    'जी', 'मेरा', 'मेरी', 'नाम',
})
PHONE_CONTEXT = ('phone', 'mobile', 'contact', 'number', 'call', 'mob', 'फोन', 'मोबाइल', 'नंबर', 'number', 'phone no')
PIN_CONTEXT = ('pin', 'pincode', 'postal', 'zip', 'पिन', 'पिनकोड', 'postcode')
# Plan §8.3 ID cues: aadhaar, aadhar, आधार, ID, PAN, पहचान (+ 'identity').
ID_CONTEXT = ('aadhaar', 'aadhar', 'आधार', 'identity', 'id', 'pan', 'पहचान')
LABELS = frozenset({'EMAIL', 'PHONE', 'POSTAL_CODE', 'ID_LIKE', 'PERSON', 'ADDRESS'})
# Plan §8.6.3: contextual ID_LIKE outranks numeric PHONE when automatic spans collide.
PRIORITY = {'EMAIL': 0, 'ID_LIKE': 1, 'PHONE': 2, 'POSTAL_CODE': 3, 'ADDRESS': 4, 'PERSON': 5}
_cue_patterns: dict[tuple[str, ...], re.Pattern] = {}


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
    """True if a cue appears as a whole word in the `radius` code points before `start`.

    Whole word = not adjacent to a letter/digit/underscore or Devanagari letter/mark,
    so 'spinning' does not count as 'pin' and 'paid' does not count as 'id'.
    """
    pattern = _cue_patterns.get(cues)
    if pattern is None:
        alternatives = '|'.join(re.escape(c) for c in sorted(cues, key=len, reverse=True))
        pattern = re.compile(f'(?<![\\w{_DEV}])(?:{alternatives})(?![\\w{_DEV}])', re.IGNORECASE)
        _cue_patterns[cues] = pattern
    return pattern.search(text, max(0, start - radius), start) is not None


def rules_detect(text: str, use_context: bool = True) -> list[Entity]:
    """Rule proposals. use_context=False is the A1 ablation: no cue checks, no cue-PERSON."""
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
        if not use_context or _has_context(text, m.start(), PIN_CONTEXT):
            found.append(Entity(m.start(), m.end(), 'POSTAL_CODE', 0.90, 'rules'))
    for m in ID.finditer(normalized):
        if not use_context or _has_context(text, m.start(), ID_CONTEXT):
            found.append(Entity(m.start(), m.end(), 'ID_LIKE', 0.80, 'rules'))
    for m in PAN.finditer(text):
        if not use_context or _has_context(text, m.start(), ID_CONTEXT):
            found.append(Entity(m.start(), m.end(), 'ID_LIKE', 0.80, 'rules'))
    for m in (PERSON_CUES.finditer(text) if use_context else ()):
        span = _person_span(text, m.start(1), m.end(1))
        if span:
            found.append(Entity(span[0], span[1], 'PERSON', 0.65, 'cue'))
    return reconcile(text, found)


def _person_span(text: str, start: int, end: int) -> tuple[int, int] | None:
    """Trim a cue-captured candidate to the name tokens (offsets into original text).

    Stops at the first stop word; after a Capitalized first token, also stops at the
    first lowercase Latin token ("Ravi but" -> "Ravi"). Heuristic, reviewed in the UI.
    """
    first = last = None
    capitalized = None
    for t in _NAME_TOKEN.finditer(text, start, end):
        word = t.group()
        if word.lower() in _NAME_STOP:
            break
        if capitalized is None:
            capitalized = word[0].isupper()
        elif capitalized and word.isascii() and not word[0].isupper():
            break
        if first is None:
            first = t.start()
        last = t.end()
    return (first, last) if first is not None else None


def _validate(text: str, entities: list[Entity]) -> list[Entity]:
    for e in entities:
        if not (0 <= e.start < e.end <= len(text)):
            raise ValueError('invalid entity offset')
        if e.label not in LABELS:
            raise ValueError('unsupported label')
    return list(entities)


def reconcile(text: str, entities: list[Entity]) -> list[Entity]:
    """Resolve *automatic proposals* before review: keep non-overlapping spans by priority.

    Not used for final sanitization; see resolve_reviewed().
    """
    valid = _validate(text, entities)
    ordered = sorted(valid, key=lambda e: (PRIORITY[e.label], -e.score, -(e.end-e.start), e.start))
    kept = []
    for e in ordered:
        if not any(e.start < k.end and k.start < e.end for k in kept):
            kept.append(e)
    return sorted(kept, key=lambda e: (e.start, e.end))


def resolve_reviewed(text: str, entities: list[Entity]) -> list[Entity]:
    """Final spans from the user's reviewed selection (plan §8.6.2, §8.6.5).

    Overlapping selected spans are merged into their union, so the redaction never covers
    less text than the user selected and nothing is masked twice. The merged span takes the
    label of its longest member; on equal length a manual span wins, then label priority.
    Adjacent (touching) spans stay separate.
    """
    groups: list[list[Entity]] = []
    end = -1
    for e in sorted(_validate(text, entities), key=lambda e: (e.start, e.end)):
        if groups and e.start < end:
            groups[-1].append(e)
            end = max(end, e.end)
        else:
            groups.append([e])
            end = e.end
    resolved = []
    for members in groups:
        best = min(members, key=lambda e: (-(e.end - e.start), e.source != 'manual', PRIORITY[e.label]))
        start, stop = min(e.start for e in members), max(e.end for e in members)
        resolved.append(Entity(start, stop, best.label, best.score, best.source))
    return resolved


def sanitize(text: str, entities: list[Entity]) -> tuple[str, list[dict]]:
    """Redact the user's accepted spans from right to left, preserving the raw text elsewhere.

    Never sends entity values back in the API response mapping.
    """
    chosen = resolve_reviewed(text, entities)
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
