"""B3: local GLiNER CPU adapter (plan §8.4, §8.5). Offline only; no remote fallback.

- Pinned checkpoint, loaded from the project-local snapshot prepared by
  research/gliner_cpu_feasibility.py (safetensors only; see docs/LICENSE_AUDIT.md).
- Long prompts are split into overlapping whole-word windows; spans are mapped back to
  Python code-point offsets of the ORIGINAL text and verified (text[start:end] == surface).
- Errors never contain prompt text.
"""
from __future__ import annotations

import os
import re
import threading
from pathlib import Path

from .core import MAX_CHARS, Entity

ROOT = Path(__file__).resolve().parent.parent
MODEL_ID = 'urchade/gliner_multi-v2.1'
MODEL_REV = '443d26d654e0324125a96bebd8e796c14ff2efe6'
MODEL_DIR = ROOT / 'models' / 'gliner_multi-v2.1'
HF_HOME = ROOT / 'models' / 'hf_home'
# Model label prompts -> canonical labels. Any other label is ignored, never cast.
LABEL_PROMPTS = {'person': 'PERSON', 'address': 'ADDRESS', 'phone number': 'PHONE', 'email': 'EMAIL',
                 'postal code': 'POSTAL_CODE', 'national id number': 'ID_LIKE'}
WINDOW_WORDS = 120   # well under the checkpoint's max_len=384 (gliner_config.json)
OVERLAP_WORDS = 30
_WORD = re.compile(r'\S+')


class ModelUnavailable(RuntimeError):
    """The model is not installed, still loading, or failed. Message never contains input."""


def windows(text: str, window_words: int = WINDOW_WORDS, overlap_words: int = OVERLAP_WORDS) -> list[tuple[int, int]]:
    """Overlapping [start, end) code-point windows that begin and end on whole words."""
    if not 0 <= overlap_words < window_words:
        raise ValueError('need 0 <= overlap_words < window_words')
    words = [m.span() for m in _WORD.finditer(text)]
    if not words:
        return []
    if len(words) <= window_words:
        return [(0, len(text))]
    out, step, i = [], window_words - overlap_words, 0
    while True:
        j = min(i + window_words, len(words)) - 1
        out.append((0 if i == 0 else words[i][0], len(text) if j == len(words) - 1 else words[j][1]))
        if j == len(words) - 1:
            return out
        i += step


class GlinerAdapter:
    def __init__(self, model_dir: Path = MODEL_DIR, threshold: float = 0.5,
                 window_words: int = WINDOW_WORDS, overlap_words: int = OVERLAP_WORDS, predictor=None):
        self.model_dir = Path(model_dir)
        self.threshold = threshold
        self.window_words, self.overlap_words = window_words, overlap_words
        self._predict = predictor            # callable(text, labels, threshold) -> list[dict]
        self._lock = threading.Lock()
        self._infer_lock = threading.Lock()
        self._state = 'ready' if predictor else ('not_installed' if not self._installed() else 'not_loaded')
        self.error_code: str | None = None
        self.last_offset_rejections = 0

    def _installed(self) -> bool:
        return all((self.model_dir / f).is_file() for f in ('gliner_config.json', 'model.safetensors', 'spm.model'))

    @property
    def state(self) -> str:
        return self._state

    def status(self) -> dict:
        return {'model_id': MODEL_ID, 'revision': MODEL_REV, 'state': self._state, 'device': 'cpu',
                'offline_runtime': True, 'error_code': self.error_code}

    def load(self) -> None:
        """Load once, offline, CPU. Safe to call from a background thread."""
        with self._lock:
            if self._state in ('ready', 'not_installed'):
                return
            self._state = 'loading'
            os.environ.setdefault('HF_HOME', str(HF_HOME))
            os.environ['HF_HUB_OFFLINE'] = '1'
            os.environ['TRANSFORMERS_OFFLINE'] = '1'
            os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
            try:
                import torch
                from gliner import GLiNER
                torch.set_grad_enabled(False)
                model = GLiNER.from_pretrained(str(self.model_dir), local_files_only=True, map_location='cpu')
                model.eval()
                self._predict = lambda text, labels, threshold: model.predict_entities(text, labels, threshold=threshold)
                self._state = 'ready'
            except Exception as exc:  # noqa: BLE001 - reported as a code, never with input text
                self._state, self.error_code = 'error', type(exc).__name__

    def predict(self, text: str) -> list[Entity]:
        if not isinstance(text, str) or len(text) > MAX_CHARS:
            raise ValueError('text is invalid or too long')
        if self._state != 'ready':
            raise ModelUnavailable(f'model state: {self._state}')
        self.last_offset_rejections = 0
        found: dict[tuple[int, int, str], Entity] = {}
        for ws, we in windows(text, self.window_words, self.overlap_words):
            chunk = text[ws:we]
            try:
                with self._infer_lock:  # torch modules are not guaranteed thread-safe
                    raw = self._predict(chunk, list(LABEL_PROMPTS), self.threshold)
            except Exception as exc:  # noqa: BLE001
                raise ModelUnavailable(f'inference failed: {type(exc).__name__}') from None
            for r in raw:
                label = LABEL_PROMPTS.get(r.get('label'))
                if label is None:
                    continue
                s, e = r.get('start'), r.get('end')
                if not (isinstance(s, int) and isinstance(e, int) and 0 <= s < e <= len(chunk)
                        and chunk[s:e] == r.get('text')):
                    self.last_offset_rejections += 1
                    continue
                # A span touching an interior window edge may be truncated; the overlapping
                # neighbour window sees it whole.
                if (s == 0 and ws > 0) or (e == len(chunk) and we < len(text)):
                    continue
                key = (ws + s, ws + e, label)
                score = round(float(r.get('score', 0.0)), 4)
                if key not in found or found[key].score < score:
                    found[key] = Entity(ws + s, ws + e, label, score, 'model')
        return sorted(found.values(), key=lambda x: (x.start, x.end, x.label))
