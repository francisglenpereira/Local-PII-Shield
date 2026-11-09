"""B4: deterministic reconciliation of rule (B2) and model (B3) proposals (plan §8.6).

Precedence tiers (lower wins on overlap):
  0 rules EMAIL · 1 rules ID_LIKE · 2 rules PHONE · 3 rules POSTAL_CODE   (format + context validated)
  4 PERSON (cue or model) and model ADDRESS                               (contextual entities)
  5 model EMAIL/PHONE/POSTAL_CODE/ID_LIKE, only with a plausible surface   (extra recall)
Within a tier: longer span, then higher score, then earlier start. Identical span+label from
rules and model is merged with source 'hybrid'. An ADDRESS that runs into a higher-tier span
is trimmed to its left part (minus trailing punctuation and postal cue words) instead of being
dropped. Output: sorted, non-overlapping proposals for human review — never final redaction.
"""
from __future__ import annotations

import re

from .core import Entity, _ascii_digits

_RULE_TIER = {'EMAIL': 0, 'ID_LIKE': 1, 'PHONE': 2, 'POSTAL_CODE': 3}
_TRAILING = re.compile(r'(?:[\s,.;:\-–।]+|(?i:pin\s*code|pincode|pin|postal\s*code|postal|zip|पिनकोड|पिन))+$')


def _tier(e: Entity) -> int | None:
    if e.source in ('rules', 'cue', 'hybrid') and e.label in _RULE_TIER:
        return _RULE_TIER[e.label]
    if e.label == 'PERSON' or (e.label == 'ADDRESS' and e.source != 'rules'):
        return 4
    if e.source == 'model':
        return 5
    return None


def _plausible(text: str, e: Entity) -> bool:
    surface = text[e.start:e.end]
    if e.source != 'model' or e.label in ('PERSON', 'ADDRESS'):
        return True
    if e.label == 'EMAIL':
        return '@' in surface and '.' in surface.split('@')[-1]
    return sum(c.isdigit() for c in _ascii_digits(surface)) >= 6


def _trim_left(text: str, e: Entity, blocker_start: int) -> Entity | None:
    if blocker_start <= e.start:
        return None
    left = text[e.start:blocker_start]
    m = _TRAILING.search(left)
    end = e.start + (m.start() if m else len(left))
    return Entity(e.start, end, e.label, e.score, e.source) if end - e.start >= 2 else None


def hybrid_merge(text: str, rule_entities: list[Entity], model_entities: list[Entity]) -> list[Entity]:
    by_key: dict[tuple[int, int, str], Entity] = {}
    for e in list(rule_entities) + list(model_entities):
        if not (0 <= e.start < e.end <= len(text)) or not _plausible(text, e):
            continue
        key = (e.start, e.end, e.label)
        prev = by_key.get(key)
        if prev is None:
            by_key[key] = e
        elif prev.source != e.source and 'model' in (prev.source, e.source):
            by_key[key] = Entity(e.start, e.end, e.label, max(prev.score, e.score), 'hybrid')
        elif e.score > prev.score:
            by_key[key] = e
    candidates = [e for e in by_key.values() if _tier(e) is not None]
    candidates.sort(key=lambda e: (_tier(e), -(e.end - e.start), -e.score, e.start, e.label))
    kept: list[Entity] = []
    for e in candidates:
        clash = [k for k in kept if e.start < k.end and k.start < e.end]
        if clash and e.label == 'ADDRESS':
            e = _trim_left(text, e, min(k.start for k in clash))
            clash = [] if e is None else [k for k in kept if e.start < k.end and k.start < e.end]
            if e is None:
                continue
        if not clash:
            kept.append(e)
    return sorted(kept, key=lambda e: (e.start, e.end))
