'use strict';
// UI wiring only. Span math lives in spans.js (unit-tested with node --test).
// All user text is rendered with textContent / text nodes, never as HTML.
const S = window.PiiSpans;
const $ = id => document.getElementById(id);
const LABELS = ['PERSON', 'EMAIL', 'PHONE', 'ADDRESS', 'POSTAL_CODE', 'ID_LIKE'];
let entities = [];
let selectedRange = null;
let outputKey = null; // selectionKey() of the text+selection the shown output was made from

function msg(t) { $('status').textContent = t; }

// Any change to the text or the selection makes the previous sanitized output stale.
function invalidateOutput(note) {
  const hadOutput = outputKey !== null;
  outputKey = null;
  $('copy').disabled = true;
  if (hadOutput || note) $('output').textContent = note || 'Selection changed. Click "Sanitize selected spans" again before copying.';
}

function render() {
  renderList();
  renderHighlight();
  $('count').textContent = entities.filter(e => e.accepted).length + ' selected';
}

function renderList() {
  const container = $('entities');
  const text = $('prompt').value;
  container.replaceChildren();
  entities.forEach((e, i) => {
    const row = document.createElement('div'); row.className = 'entity' + (e.accepted ? '' : ' rejected');
    const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = e.accepted;
    cb.setAttribute('aria-label', 'Redact ' + e.label + ' span ' + (i + 1));
    cb.addEventListener('change', () => { e.accepted = cb.checked; invalidateOutput(); render(); });
    const kind = document.createElement('select'); kind.className = 'type'; kind.setAttribute('aria-label', 'Label for span ' + (i + 1));
    LABELS.forEach(l => { const o = document.createElement('option'); o.textContent = l; o.selected = l === e.label; kind.append(o); });
    kind.addEventListener('change', () => { e.label = kind.value; e.source = 'manual'; e.score = 1; invalidateOutput(); render(); });
    const value = document.createElement('code'); value.textContent = S.cpSlice(text, e.start, e.end);
    const where = document.createElement('span'); where.className = 'where'; where.textContent = 'chars ' + e.start + '–' + e.end;
    const source = document.createElement('span'); source.className = 'source'; source.textContent = S.scoreLabel(e);
    const remove = document.createElement('button'); remove.className = 'secondary'; remove.textContent = 'Remove'; remove.type = 'button';
    remove.addEventListener('click', () => { entities.splice(i, 1); invalidateOutput(); render(); });
    const adjust = document.createElement('button'); adjust.className = 'secondary'; adjust.type = 'button';
    adjust.textContent = 'Set to selection'; adjust.setAttribute('aria-label', 'Set span ' + (i + 1) + ' to the text selected in the prompt');
    adjust.addEventListener('click', () => {
      const r = S.rangeFromSelection($('prompt').value, selectedRange);
      if (!r) return msg('Select the correct text in the prompt box first, then click "Set to selection".');
      [e.start, e.end] = r; e.source = 'manual'; e.score = 1; e.accepted = true;
      invalidateOutput(); render(); msg('Span ' + (i + 1) + ' range updated.');
    });
    row.append(cb, kind, value, where, source, adjust, remove); container.append(row);
  });
  if (!entities.length) container.textContent = 'No spans. Add a missed span manually if needed.';
}

function renderHighlight() {
  const box = $('highlight');
  box.replaceChildren();
  if (!entities.length) { box.textContent = 'Detected spans will be highlighted here.'; return; }
  for (const seg of S.highlightSegments($('prompt').value, entities)) {
    if (!seg.ids.length) { box.append(document.createTextNode(seg.text)); continue; }
    const covering = seg.ids.map(i => entities[i]);
    const mark = document.createElement('mark');
    mark.className = covering.some(e => e.accepted) ? 'accepted' : 'rejected';
    const labels = [...new Set(covering.map(e => e.label))].join(' + ');
    mark.title = labels + (mark.className === 'accepted' ? ' — will be redacted' : ' — not selected');
    mark.textContent = seg.text;
    box.append(mark);
  }
}

// Phone companion mode = this page was opened through Tailscale Serve rather than on the laptop itself.
const COMPANION = !['127.0.0.1', 'localhost'].includes(location.hostname);
if (COMPANION) $('companion').hidden = false;
const UNREACHABLE = COMPANION
  ? 'Cannot reach the laptop. Check that the laptop is awake, Local PII Shield is running there, and Tailscale is connected on both devices.'
  : 'Cannot reach the local server. Is Local PII Shield (pii.server) still running?';
const REQUEST_TIMEOUT_MS = 90000;

async function post(path, payload) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), REQUEST_TIMEOUT_MS);
  let response;
  try {
    response = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal: ctrl.signal });
  } catch (e) {
    throw Error(e.name === 'AbortError' ? 'The laptop did not answer within 90 seconds. Try shorter text or Rules only.' : UNREACHABLE);
  } finally { clearTimeout(timer); }
  let data;
  try { data = await response.json(); }
  catch (e) { throw Error('The server did not answer correctly (HTTP ' + response.status + '). ' + UNREACHABLE); }
  if (!response.ok) throw Error(data.error || 'Request failed'); return data;
}

$('analyze').addEventListener('click', async () => {
  try {
    const mode = $('mode').value, text = $('prompt').value;
    if (!text.trim()) return msg('Paste or type some text first.');
    msg('Detecting…');
    $('analyze').setAttribute('aria-busy', 'true'); // presentation only: spinner while waiting
    const data = await post('/analyze', mode === 'auto' ? { text } : { text, mode });
    // Never apply spans computed for different text (plan §10.3).
    if ($('prompt').value !== text) return msg('Text changed during detection; results discarded. Run detection again.');
    entities = data.entities.map(e => ({ ...e, accepted: true }));
    invalidateOutput('No sanitized output yet.'); render();
    msg('Engine used: ' + data.engine_used + '. ' + (data.warnings || []).join(' '));
  } catch (e) { msg('Detection failed: ' + e.message); }
  finally { $('analyze').removeAttribute('aria-busy'); }
});

// Model status is shown truthfully; the rules + review flow never waits for the model.
const MODEL_TEXT = { ready: 'ready (offline, CPU)', loading: 'loading…', not_loaded: 'loading…',
  not_installed: 'not installed — rules-only mode', error: 'failed to load — rules-only mode' };
async function refreshModelState(attempt = 0) {
  try {
    const s = await (await fetch('/model-status')).json();
    $('model-state').textContent = 'Local model (' + s.model_id + '): ' + (MODEL_TEXT[s.state] || s.state);
    $('model-state').dataset.state = String(s.state); // presentation only: status dot colour
    if ((s.state === 'loading' || s.state === 'not_loaded') && attempt < 60) setTimeout(() => refreshModelState(attempt + 1), 3000);
  } catch (e) {
    $('model-state').textContent = COMPANION ? 'Laptop not reachable.' : 'Local model status unavailable.';
    $('model-state').dataset.state = 'unavailable';
  }
}
refreshModelState();
$('prompt').addEventListener('select', () => { selectedRange = [$('prompt').selectionStart, $('prompt').selectionEnd]; });
$('prompt').addEventListener('input', () => { entities = []; selectedRange = null; invalidateOutput('Text changed. Run detection again.'); render(); });

$('add').addEventListener('click', () => {
  const s = $('prompt').value; if (!selectedRange || selectedRange[0] === selectedRange[1]) return msg('First select the exact missed text inside the prompt field.');
  const r = S.rangeFromSelection(s, selectedRange);
  if (!r) return msg('Invalid selected span');
  const [start, end] = r;
  const overlaps = entities.some(e => e.accepted && e.start < end && start < e.end);
  entities.push({ start, end, label: $('manual-label').value, score: 1, source: 'manual', accepted: true });
  invalidateOutput(); render();
  msg(overlaps ? 'Manual span added. It overlaps another selected span; overlapping selections are merged into one redaction.' : 'Manual span added.');
});
$('sanitize').addEventListener('click', async () => {
  try {
    $('sanitize').setAttribute('aria-busy', 'true'); // presentation only
    const text = $('prompt').value;
    const key = S.selectionKey(text, entities);
    const chosen = entities.filter(e => e.accepted).map(({ start, end, label, score, source }) => ({ start, end, label, score, source }));
    const data = await post('/sanitize', { text, entities: chosen });
    if (S.selectionKey($('prompt').value, entities) !== key) return msg('Selection changed while sanitizing. Click Sanitize again.');
    $('output').textContent = data.sanitized; outputKey = key; $('copy').disabled = false;
    const merged = data.merged_overlaps ? ' ' + data.merged_overlaps + ' overlapping selection(s) merged.' : '';
    msg(data.redaction_count + ' spans redacted.' + merged + ' Inspect the output before copying.');
  } catch (e) { msg('Sanitization failed: ' + e.message); }
  finally { $('sanitize').removeAttribute('aria-busy'); }
});
$('copy').addEventListener('click', async () => {
  if (!S.canCopy({ outputKey }, $('prompt').value, entities)) { invalidateOutput(); return msg('Output is out of date. Sanitize again before copying.'); }
  try { await navigator.clipboard.writeText($('output').textContent); msg('Sanitized text copied. Clipboard history may retain it.'); }
  catch (e) {
    // Fallback: select the sanitized output so the user can press Ctrl+C / long-press Copy.
    const range = document.createRange(); range.selectNodeContents($('output'));
    const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(range);
    msg('Clipboard blocked by the browser. The sanitized output is selected: press Ctrl+C (or long-press → Copy).');
  }
});
$('reset').addEventListener('click', () => {
  $('prompt').value = ''; entities = []; selectedRange = null;
  invalidateOutput('No sanitized output yet.'); render(); msg('Cleared visible fields.');
});
render();
