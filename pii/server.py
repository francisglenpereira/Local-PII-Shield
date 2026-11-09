"""Zero-dependency localhost development server. Only synthetic input is recommended.

Defences (M5): loopback bind; Host allow-list (DNS rebinding); POST requires JSON
content type, same-origin Origin / Sec-Fetch-Site (cross-site requests); bounded,
strictly typed request bodies; socket timeout; generic errors that never echo input.
"""
from __future__ import annotations
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
from .core import Entity, LABELS, MAX_CHARS, rules_detect, sanitize

ROOT = Path(__file__).resolve().parent.parent
MAX_BODY_BYTES = 60_000
MAX_ENTITIES = 1_000
ENTITY_KEYS = frozenset({'start', 'end', 'label', 'score', 'source'})
SOURCES = frozenset({'rules', 'cue', 'manual'})
STATIC = {
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/app.js': ('app.js', 'application/javascript; charset=utf-8'),
    '/spans.js': ('spans.js', 'application/javascript; charset=utf-8'),
    '/style.css': ('style.css', 'text/css; charset=utf-8'),
}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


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

    def _allowed_hosts(self) -> set[str]:
        port = self.server.server_address[1]
        return {f'127.0.0.1:{port}', f'localhost:{port}'}

    def _check_host(self):
        if (self.headers.get('Host') or '').strip().lower() not in self._allowed_hosts():
            raise RequestError(403, 'forbidden')

    def _check_post_origin(self):
        origin = self.headers.get('Origin')
        if origin is not None and origin.lower() not in {'http://' + h for h in self._allowed_hosts()}:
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

    def _guarded(self, handler):
        try:
            self._check_host()
            handler()
        except RequestError as e:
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
            return self._send(200, {'status': 'ok', 'engine': 'rules', 'local_only': True})
        if self.path in STATIC:
            name, ctype = STATIC[self.path]
            return self._send(200, (ROOT / 'web' / name).read_bytes(), content_type=ctype)
        return self._send(404, {'error': 'not found'})

    def _post(self):
        if self.path not in ('/analyze', '/sanitize'):
            return self._send(404, {'error': 'not found'})
        self._check_post_origin()
        data = self._read_json_body()
        text = data['text']
        if self.path == '/analyze':
            entities = rules_detect(text)
            return self._send(200, {'entities': [e.to_dict() for e in entities], 'engine': 'rules', 'review_required': True})
        entities = _parse_entities(data.get('entities', []))
        # Explicitly reviewed spans only; no re-detection and no automatic priority
        # override of manual choices. Overlaps are unioned (see core.resolve_reviewed).
        result, mapping = sanitize(text, entities)
        return self._send(200, {'sanitized': result, 'mapping': mapping, 'redaction_count': len(mapping),
                                'merged_overlaps': len(entities) - len(mapping)})


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    print('Local PII proof of concept: http://127.0.0.1:8765')
    print('Offline rules engine only. Do not enter real personal data.')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == '__main__':
    main()
