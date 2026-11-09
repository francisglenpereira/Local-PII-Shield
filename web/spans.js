'use strict';
// Pure span helpers shared by the browser UI (window.PiiSpans) and Node tests (module.exports).
// Server offsets are Python Unicode code points; JS strings index UTF-16 code units.
(function (root) {
  const cpToUtf16 = (s, cp) => Array.from(s).slice(0, cp).join('').length;
  const utf16ToCp = (s, u) => Array.from(s.slice(0, u)).length;
  const cpSlice = (s, a, b) => Array.from(s).slice(a, b).join('');

  // Split text into consecutive segments; each lists the indexes of entities covering it.
  // Invalid spans are ignored (the server rejects them on sanitize anyway).
  function highlightSegments(text, entities) {
    const chars = Array.from(text);
    const n = chars.length;
    const valid = entities
      .map((e, i) => ({ e, i }))
      .filter(({ e }) => Number.isInteger(e.start) && Number.isInteger(e.end) && e.start >= 0 && e.start < e.end && e.end <= n);
    const cuts = new Set([0, n]);
    valid.forEach(({ e }) => { cuts.add(e.start); cuts.add(e.end); });
    const points = [...cuts].sort((a, b) => a - b);
    const segments = [];
    for (let k = 0; k < points.length - 1; k++) {
      const a = points[k], b = points[k + 1];
      const ids = valid.filter(({ e }) => e.start <= a && b <= e.end).map(({ i }) => i);
      segments.push({ text: chars.slice(a, b).join(''), ids });
    }
    return segments;
  }

  // Rule scores are source-specific heuristics, not calibrated probabilities (plan §6.3 #5).
  function scoreLabel(e) {
    if (e.source === 'manual') return 'manual selection';
    return `${e.source} · heuristic score ${Number(e.score).toFixed(2)}`;
  }

  // Identifies exactly which text + accepted spans a sanitized output was produced from.
  function selectionKey(text, entities) {
    const accepted = entities.filter(e => e.accepted).map(e => [e.start, e.end, e.label]);
    return JSON.stringify([text, accepted]);
  }

  const canCopy = (state, text, entities) =>
    state.outputKey !== null && state.outputKey === selectionKey(text, entities);

  // Expand a UTF-16 selection outward to grapheme boundaries (never split emoji or conjuncts).
  function snapSelection(s, start, end) {
    if (!(typeof Intl !== 'undefined' && Intl.Segmenter)) return [start, end];
    const seg = new Intl.Segmenter(undefined, { granularity: 'grapheme' });
    const b = [0, ...Array.from(seg.segment(s), x => x.index), s.length];
    return [Math.max(...b.filter(x => x <= start)), Math.min(...b.filter(x => x >= end))];
  }

  // Textarea selection (UTF-16) -> grapheme-safe code-point [start, end), or null if empty.
  function rangeFromSelection(s, sel) {
    if (!sel || sel[0] === sel[1]) return null;
    const [a, b] = snapSelection(s, Math.min(sel[0], sel[1]), Math.max(sel[0], sel[1]));
    const start = utf16ToCp(s, a), end = utf16ToCp(s, b);
    return start < end ? [start, end] : null;
  }

  const api = { cpToUtf16, utf16ToCp, cpSlice, highlightSegments, scoreLabel, selectionKey, canCopy,
    snapSelection, rangeFromSelection };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.PiiSpans = api;
})(typeof window !== 'undefined' ? window : this);
