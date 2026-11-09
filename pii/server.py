"""Zero-dependency localhost development server. Only synthetic input is recommended."""
from __future__ import annotations
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from .core import Entity, MAX_CHARS, rules_detect, sanitize

ROOT = Path(__file__).resolve().parent.parent

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Never log prompt text, paths with queries, or request bodies.
        return

    def _send(self, status, payload, *, content_type='application/json; charset=utf-8'):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8') if not isinstance(payload, bytes) else payload
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'")
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/health':
            return self._send(200, {'status': 'ok', 'engine': 'rules', 'local_only': True})
        if self.path == '/':
            return self._send(200, (ROOT / 'web' / 'index.html').read_bytes(), content_type='text/html; charset=utf-8')
        if self.path in ('/app.js', '/spans.js'):
            return self._send(200, (ROOT / 'web' / self.path[1:]).read_bytes(), content_type='application/javascript; charset=utf-8')
        if self.path == '/style.css':
            return self._send(200, (ROOT / 'web' / 'style.css').read_bytes(), content_type='text/css; charset=utf-8')
        return self._send(404, {'error': 'not found'})

    def do_POST(self):
        if self.path not in ('/analyze', '/sanitize'):
            return self._send(404, {'error': 'not found'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size <= 0 or size > 60000:
                return self._send(413, {'error': 'invalid request size'})
            data = json.loads(self.rfile.read(size))
            text = data['text']
            if not isinstance(text, str) or len(text) > MAX_CHARS:
                return self._send(422, {'error': 'text is invalid or too long'})
            if self.path == '/analyze':
                entities = rules_detect(text)
                return self._send(200, {'entities': [e.to_dict() for e in entities], 'engine': 'rules', 'review_required': True})
            entities = [Entity(**x) for x in data.get('entities', [])]
            # Explicitly reviewed spans only; no re-detection and no automatic priority
            # override of manual choices. Overlaps are unioned (see core.resolve_reviewed).
            result, mapping = sanitize(text, entities)
            return self._send(200, {'sanitized': result, 'mapping': mapping, 'redaction_count': len(mapping),
                                    'merged_overlaps': len(entities) - len(mapping)})
        except (KeyError, ValueError, TypeError, json.JSONDecodeError):
            return self._send(422, {'error': 'invalid request'})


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
