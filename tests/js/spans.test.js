'use strict';
// M4: pure UI span helpers. Run: node --test tests/js
// Node built-ins only (node:test, node:assert); fictional text only.
const test = require('node:test');
const assert = require('node:assert/strict');
const S = require('../../web/spans.js');

const TEXT = '😀 मेरा नाम सीता है। Email demo@example.invalid.';
// Python code-point offsets of 'सीता' and the email in TEXT:
const cp = s => Array.from(TEXT).join('').indexOf(s); // UTF-16 index, converted below
const cpIndex = s => Array.from(TEXT.slice(0, cp(s))).length;

test('code point <-> UTF-16 round trip with emoji and Devanagari', () => {
  for (let i = 0; i <= Array.from(TEXT).length; i++) {
    assert.equal(S.utf16ToCp(TEXT, S.cpToUtf16(TEXT, i)), i);
  }
  assert.equal(S.cpToUtf16(TEXT, 1), 2); // emoji is 2 UTF-16 units
});

test('cpSlice returns the exact original substring for Python offsets', () => {
  const start = cpIndex('सीता');
  assert.equal(S.cpSlice(TEXT, start, start + 4), 'सीता');
  const e = cpIndex('demo@');
  assert.equal(S.cpSlice(TEXT, e, e + 20), 'demo@example.invalid');
});

test('highlightSegments covers the text exactly and tags entity spans', () => {
  const p = cpIndex('सीता'), e = cpIndex('demo@');
  const entities = [
    { start: e, end: e + 20, label: 'EMAIL', accepted: true },
    { start: p, end: p + 4, label: 'PERSON', accepted: false },
  ];
  const segs = S.highlightSegments(TEXT, entities);
  assert.equal(segs.map(s => s.text).join(''), TEXT);               // nothing lost or duplicated
  const marked = segs.filter(s => s.ids.length).map(s => [s.text, s.ids]);
  assert.deepEqual(marked, [['सीता', [1]], ['demo@example.invalid', [0]]]);
});

test('highlightSegments splits overlapping spans without losing characters', () => {
  const t = 'aa Sita Rao Demo bb';
  const segs = S.highlightSegments(t, [{ start: 3, end: 11 }, { start: 8, end: 16 }]);
  assert.equal(segs.map(s => s.text).join(''), t);
  assert.deepEqual(segs.filter(s => s.ids.length).map(s => [s.text, s.ids]),
    [['Sita ', [0]], ['Rao', [0, 1]], [' Demo', [1]]]);
});

test('highlightSegments ignores invalid spans instead of throwing', () => {
  const segs = S.highlightSegments('abc', [{ start: 2, end: 1 }, { start: -1, end: 2 }, { start: 0, end: 99 }]);
  assert.equal(segs.map(s => s.text).join(''), 'abc');
  assert.ok(segs.every(s => s.ids.length === 0));
});

test('scoreLabel never presents a percentage or probability', () => {
  for (const e of [{ source: 'rules', score: 0.92 }, { source: 'cue', score: 0.65 }, { source: 'manual', score: 1 }]) {
    const label = S.scoreLabel(e);
    assert.doesNotMatch(label, /%|probab|confiden/i);
  }
  assert.equal(S.scoreLabel({ source: 'manual', score: 1 }), 'manual selection');
  assert.equal(S.scoreLabel({ source: 'rules', score: 0.92 }), 'rules · heuristic score 0.92');
});

test('selectionKey changes whenever the text or accepted selection changes', () => {
  const ents = [{ start: 0, end: 4, label: 'PERSON', accepted: true }, { start: 5, end: 9, label: 'EMAIL', accepted: true }];
  const k1 = S.selectionKey('abcd efgh', ents);
  assert.equal(S.selectionKey('abcd efgh', ents.map(e => ({ ...e }))), k1);             // stable
  assert.notEqual(S.selectionKey('abcd efgh', [{ ...ents[0] }, { ...ents[1], accepted: false }]), k1); // toggle
  assert.notEqual(S.selectionKey('abcd efgh', [ents[0]].concat({ ...ents[1], label: 'PHONE' })), k1);  // relabel
  assert.notEqual(S.selectionKey('abcd efgh', [ents[0]]), k1);                          // remove
  assert.notEqual(S.selectionKey('abcd efgX', ents), k1);                               // text edit
});

test('canCopy only when output was produced for the current selection', () => {
  const ents = [{ start: 0, end: 4, label: 'PERSON', accepted: true }];
  const key = S.selectionKey('abcd', ents);
  assert.equal(S.canCopy({ outputKey: key }, 'abcd', ents), true);
  assert.equal(S.canCopy({ outputKey: null }, 'abcd', ents), false);
  assert.equal(S.canCopy({ outputKey: key }, 'abcd', [{ ...ents[0], accepted: false }]), false);
});

test('snapSelection never splits a grapheme (emoji, Devanagari conjunct with virama)', () => {
  const s = 'x 😀 लक्ष्मी y';
  const e = s.indexOf('😀');
  assert.deepEqual(S.snapSelection(s, e + 1, e + 1), [e, e + 2]);           // inside surrogate pair
  const k = s.indexOf('क्ष');
  const [a, b] = S.snapSelection(s, k + 1, k + 2);                          // inside conjunct
  assert.ok(a <= k + 1 && b >= k + 2);
  assert.equal(S.utf16ToCp(s, S.snapSelection(s, 0, 1)[1]), 1);            // ASCII unchanged
});

test('rangeFromSelection returns code-point offsets or null for empty selections', () => {
  const s = '😀 Sita Rao';
  const u = s.indexOf('Sita');
  assert.deepEqual(S.rangeFromSelection(s, [u, u + 8]), [2, 10]);
  assert.equal(S.rangeFromSelection(s, [u, u]), null);
  assert.equal(S.rangeFromSelection(s, null), null);
});
