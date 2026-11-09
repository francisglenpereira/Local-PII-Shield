"""Zero-dependency localhost development server. Only synthetic input is recommended.

Defences (M5): loopback bind; Host allow-list (DNS rebinding); POST requires JSON
content type, same-origin Origin / Sec-Fetch-Site (cross-site requests); bounded,
strictly typed request bodies; socket timeout; generic errors that never echo input.

Optional phone companion mode (--trusted-host NAME.ts.net): the server still binds only to
127.0.0.1; Tailscale Serve terminates HTTPS on the tailnet and proxies to loopback. Exactly one
explicitly configured *.ts.net name is added to the Host allow-list and as an https Origin.
Forwarded headers (X-Forwarded-*) are never consulted. Default behaviour is loopback-only.
"""
from __future__ import annotations
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse
import json
import math
import os
import re
from pathlib import Path
import threading
from .core import Entity, LABELS, MAX_CHARS, rules_detect, sanitize
from .gliner_adapter import GlinerAdapter, ModelUnavailable, MODEL_DIR
from .hybrid import hybrid_merge

ROOT = Path(__file__).resolve().parent.parent
MAX_BODY_BYTES = 60_000
MAX_ENTITIES = 1_000
ENTITY_KEYS = frozenset({'start', 'end', 'label', 'score', 'source'})
SOURCES = frozenset({'rules', 'cue', 'manual', 'model', 'hybrid'})
MODES = ('rules', 'ner', 'hybrid')
REVIEW_WARNING = 'Local detection is imperfect. Verify the highlighted spans.'
DEGRADED_WARNING = 'Local model not ready: rules-only detection used. Names and addresses are likely to be missed.'
_NO_MODEL = GlinerAdapter(model_dir=MODEL_DIR.parent / '__not_configured__')
STATIC = {
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/app.js': ('app.js', 'application/javascript; charset=utf-8'),
    '/spans.js': ('spans.js', 'application/javascript; charset=utf-8'),
    '/style.css': ('style.css', 'text/css; charset=utf-8'),
}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
_LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
_TS_HOST = re.compile(rf'(?={_LABEL}(?:\.{_LABEL})*\Z).{{1,253}}\Z')
_TS_SUFFIX = re.compile(rf'{_LABEL}\.{_LABEL}\.ts\.net\Z')  # <machine>.<tailnet>.ts.net


def parse_trusted_host(value: str | None) -> str | None:
    """Validate the single optional Tailscale MagicDNS name. Bare hostname only: no scheme,
    port, path, wildcard or IP. Raises ValueError on anything else; None/'' means disabled."""
    if value is None or value.strip() == '':
        return None
    name = value.strip().lower()
    if not (_TS_HOST.match(name) and _TS_SUFFIX.match(name)):
        raise ValueError('trusted host must be a Tailscale name like my-laptop.tailnet-name.ts.net')
    return name


class RequestError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def _parse_entities(raw) -> list[Entity]:
    """Strictly typed reviewed spans; anything unexpected is rejected, never coerced."""
    if not isinstance(raw, list) or len(raw) > MAX_ENTITIES:
        raise RequestError(422, 'invalid request')
    out = []
    for x in raw:
        if not isinstance(x, dict) or set(x) != ENTITY_KEYS:
            raise RequestError(422, 'invalid request')
        start, end, label, score, source = (x[k] for k in ('start', 'end', 'label', 'score', 'source'))
        if (type(start) is not int or type(end) is not int or label not in LABELS
                or isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score)
                or source not in SOURCES):
            raise RequestError(422, 'invalid request')
        out.append(Entity(start, end, label, float(score), source))
    return out


class Handler(BaseHTTPRequestHandler):
    timeout = 5  # seconds per socket read; a client that stalls mid-body is dropped

    def log_message(self, format, *args):
        # Never log prompt text, paths with queries, or request bodies.
        return

    def _send(self, status, payload, *, content_type='application/json; charset=utf-8'):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8') if not isinstance(payload, bytes) else payload
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', CSP)
        self.send_header('Content-Length', str(len(body)))
        if status >= 400:
            self.send_header('Connection', 'close')
            self.close_connection = True
        self.end_headers()
        self.wfile.write(body)

    def _loopback_hosts(self) -> set[str]:
        port = self.server.server_address[1]
        return {f'127.0.0.1:{port}', f'localhost:{port}'}

    def _trusted_host(self) -> str | None:
        return getattr(self.server, 'trusted_host', None)

    def _allowed_hosts(self) -> set[str]:
        hosts = self._loopback_hosts()
        trusted = self._trusted_host()
        if trusted:
            hosts |= {trusted, trusted + ':443'}
        return hosts

    def _allowed_origins(self) -> set[str]:
        origins = {'http://' + h for h in self._loopback_hosts()}
        trusted = self._trusted_host()
        if trusted:
            origins.add('https://' + trusted)  # HTTPS only: Tailscale Serve terminates TLS
        return origins

    def _check_host(self):
        if (self.headers.get('Host') or '').strip().lower() not in self._allowed_hosts():
            raise RequestError(403, 'forbidden')

    def _check_post_origin(self):
        origin = self.headers.get('Origin')
        if origin is not None and origin.lower() not in self._allowed_origins():
            raise RequestError(403, 'forbidden')
        if (self.headers.get('Sec-Fetch-Site') or 'same-origin').lower() not in ('same-origin', 'none'):
            raise RequestError(403, 'forbidden')
        ctype = (self.headers.get('Content-Type') or '').split(';')[0].strip().lower()
        if ctype != 'application/json':
            raise RequestError(415, 'content type must be application/json')

    def _read_json_body(self):
        if self.headers.get('Transfer-Encoding'):
            raise RequestError(411, 'length required')
        length = self.headers.get('Content-Length')
        if length is None:
            raise RequestError(411, 'length required')
        if not length.strip().isdigit():
            raise RequestError(400, 'invalid content length')
        size = int(length)
        if size == 0 or size > MAX_BODY_BYTES:
            raise RequestError(413, 'invalid request size')
        raw = self.rfile.read(size)  # bounded by `timeout`; TimeoutError handled by caller
        self._body_consumed = True
        if len(raw) != size:
            raise RequestError(400, 'incomplete body')
        try:
            data = json.loads(raw)
        except (ValueError, RecursionError):  # JSONDecodeError and UnicodeDecodeError are ValueErrors
            raise RequestError(422, 'invalid request') from None
        if not isinstance(data, dict) or not isinstance(data.get('text'), str):
            raise RequestError(422, 'invalid request')
        if len(data['text']) > MAX_CHARS:
            raise RequestError(422, 'text is invalid or too long')
        return data

    def _drain_body(self):
        """Read (and discard) a small unread request body before an early error reply, so the
        client is not reset mid-send (Windows WSAECONNABORTED). Oversized bodies are not read."""
        if self.command != 'POST' or getattr(self, '_body_consumed', False):
            return
        self._body_consumed = True
        if (self.headers.get('Transfer-Encoding') or '').strip().lower() == 'chunked':
            self._drain_chunked()
            return
        length = (self.headers.get('Content-Length') or '').strip()
        if length.isdigit() and 0 < int(length) <= MAX_BODY_BYTES and not self.headers.get('Transfer-Encoding'):
            try:
                self.rfile.read(int(length))
            except OSError:
                pass

    def _drain_chunked(self):
        """Discard a chunked body (bounded by MAX_BODY_BYTES and the socket timeout)."""
        total = 0
        try:
            while True:
                size = int(self.rfile.readline(64).split(b';')[0].strip() or b'0', 16)
                if size == 0:
                    self.rfile.readline(1024)  # final CRLF (no trailers expected)
                    return
                total += size
                if total > MAX_BODY_BYTES:
                    return
                self.rfile.read(size + 2)
        except (OSError, ValueError):
            return

    def _guarded(self, handler):
        try:
            self._check_host()
            handler()
        except RequestError as e:
            self._drain_body()
            self._send(e.status, {'error': e.message})
        except (TimeoutError, ConnectionError):
            self.close_connection = True  # client stalled or vanished; nothing to answer
        except ValueError:
            self._send(422, {'error': 'invalid request'})  # e.g. core offset/label validation
        except Exception:
            self._send(500, {'error': 'internal error'})  # generic; never includes input

    def do_GET(self):
        self._guarded(self._get)

    def do_POST(self):
        self._guarded(self._post)

    def _get(self):
        if self.path == '/health':
            ready = self._adapter().state == 'ready'
            return self._send(200, {'status': 'ok', 'local_only': True, 'engine': 'hybrid' if ready else 'rules',
                                    'model_ready': ready})
        if self.path == '/model-status':
            return self._send(200, self._adapter().status())
        if self.path in STATIC:
            name, ctype = STATIC[self.path]
            return self._send(200, (ROOT / 'web' / name).read_bytes(), content_type=ctype)
        return self._send(404, {'error': 'not found'})

    def _adapter(self) -> GlinerAdapter:
        return getattr(self.server, 'adapter', None) or _NO_MODEL

    def _analyze(self, text: str, mode):
        """Plan §9.3: engine_used is always the engine actually run; never silently 'hybrid'."""
        if mode != 'auto' and mode not in MODES:
            raise RequestError(422, 'invalid request')
        adapter = self._adapter()
        warnings = [REVIEW_WARNING]
        if mode == 'auto':
            mode = 'hybrid' if adapter.state == 'ready' else 'rules'
            if mode == 'rules':
                warnings.append(DEGRADED_WARNING)
        rules = rules_detect(text) if mode in ('rules', 'hybrid') else []
        model = []
        if mode in ('ner', 'hybrid'):
            try:
                model = adapter.predict(text)
            except ModelUnavailable:
                raise RequestError(503, 'model not available; use mode "rules"') from None
        entities = rules if mode == 'rules' else model if mode == 'ner' else hybrid_merge(text, rules, model)
        return self._send(200, {'entities': [e.to_dict() for e in entities], 'engine_used': mode, 'engine': mode,
                                'review_required': True, 'model_state': adapter.state, 'warnings': warnings})

    def _post(self):
        if self.path not in ('/analyze', '/sanitize'):
            return self._send(404, {'error': 'not found'})
        self._check_post_origin()
        data = self._read_json_body()
        text = data['text']
        if self.path == '/analyze':
            return self._analyze(text, data.get('mode', 'auto'))
        entities = _parse_entities(data.get('entities', []))
        # Explicitly reviewed spans only; no re-detection and no automatic priority
        # override of manual choices. Overlaps are unioned (see core.resolve_reviewed).
        result, mapping = sanitize(text, entities)
        return self._send(200, {'sanitized': result, 'mapping': mapping, 'redaction_count': len(mapping),
                                'merged_overlaps': len(entities) - len(mapping)})


def main():
    ap = argparse.ArgumentParser(description='Local PII Shield server (binds to 127.0.0.1 only).')
    ap.add_argument('--rules-only', action='store_true', help='do not load the local model')
    ap.add_argument('--trusted-host', default=os.environ.get('PII_TRUSTED_HOST'),
                    help='optional phone companion mode: this laptop\'s Tailscale name (NAME.TAILNET.ts.net); '
                         'also read from PII_TRUSTED_HOST')
    args = ap.parse_args()
    try:
        trusted = parse_trusted_host(args.trusted_host)
    except ValueError as e:
        ap.error(str(e))
    server = ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    server.trusted_host = trusted
    server.adapter = GlinerAdapter()
    if args.rules_only:
        server.adapter = _NO_MODEL
    elif server.adapter.state == 'not_loaded':
        # Background load: the rules + review UI is usable immediately (plan §6.3 #10).
        threading.Thread(target=server.adapter.load, daemon=True).start()
    print('Local PII proof of concept: http://127.0.0.1:8765')
    print(f'Local model: {server.adapter.state}. Do not enter real personal data.')
    if trusted:
        print(f'Phone companion mode: also accepting https://{trusted} (via Tailscale Serve to this loopback port).')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
