"""HTTP-level tests against pii.server.Handler on an ephemeral loopback port.

Only fictional text. The server is started in-process and shut down after the class.
"""
import http.client
import json
import socket
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from pii.server import Handler

SECRET = 'demo@example.invalid'
VALID_ENTITY = {'start': 0, 'end': 4, 'label': 'PERSON', 'score': 1, 'source': 'manual'}


class ServerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, method, path, body=None, headers=None, raw=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        hdrs = {'Content-Type': 'application/json'} if (body is not None or raw is not None) else {}
        hdrs.update(headers or {})
        data = raw if raw is not None else (json.dumps(body).encode('utf-8') if body is not None else None)
        conn.request(method, path, body=data, headers=hdrs)
        resp = conn.getresponse()
        payload = resp.read().decode('utf-8', errors='replace')
        result = resp.status, {k.lower(): v for k, v in resp.getheaders()}, payload
        conn.close()
        return result


class TestStaticFiles(ServerTestCase):
    def test_ui_files_served_with_js_type(self):
        for path in ('/app.js', '/spans.js'):
            status, headers, _ = self.request('GET', path)
            self.assertEqual(status, 200, path)
            self.assertTrue(headers['content-type'].startswith('application/javascript'), path)


class TestSanitizeEndpoint(ServerTestCase):
    def test_manual_relabel_survives_http_sanitize(self):
        # Automatic ID_LIKE outranks PHONE in proposals, but the user's explicit relabel must win.
        text = 'id 9000000000 now'
        entities = [{'start': 3, 'end': 13, 'label': 'ID_LIKE', 'score': 0.8, 'source': 'rules'},
                    {'start': 3, 'end': 13, 'label': 'PHONE', 'score': 1, 'source': 'manual'}]
        status, _, body = self.request('POST', '/sanitize', {'text': text, 'entities': entities})
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data['sanitized'], 'id [PII_PHONE_1] now')
        self.assertEqual(data['redaction_count'], 1)

    def test_partial_overlap_not_dropped_over_http(self):
        text = 'aa Sita Rao Demo bb'
        entities = [{'start': 3, 'end': 11, 'label': 'PERSON', 'score': 0.65, 'source': 'cue'},
                    {'start': 8, 'end': 16, 'label': 'PERSON', 'score': 1, 'source': 'manual'}]
        status, _, body = self.request('POST', '/sanitize', {'text': text, 'entities': entities})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['sanitized'], 'aa [PII_PERSON_1] bb')

    def test_nested_selection_redacts_union(self):
        text = 'Email ' + SECRET + ' now'
        entities = [{'start': 6, 'end': 26, 'label': 'EMAIL', 'score': 0.99, 'source': 'rules'},
                    {'start': 6, 'end': 10, 'label': 'PERSON', 'score': 1, 'source': 'manual'}]
        status, _, body = self.request('POST', '/sanitize', {'text': text, 'entities': entities})
        self.assertEqual(status, 200)
        self.assertNotIn('example.invalid', json.loads(body)['sanitized'])


class TestHostAndOriginChecks(ServerTestCase):
    """DNS-rebinding and cross-site request defences (plan §9.5: no arbitrary CORS)."""

    def test_foreign_host_header_rejected_on_every_route(self):
        for method, path, body in [('GET', '/', None), ('GET', '/health', None),
                                   ('POST', '/analyze', {'text': SECRET})]:
            for host in ['evil.example', 'evil.example:%d' % self.port, '127.0.0.1.evil.example',
                         '192.168.1.5:%d' % self.port]:
                with self.subTest(method=method, path=path, host=host):
                    status, _, payload = self.request(method, path, body, headers={'Host': host})
                    self.assertEqual(status, 403)
                    self.assertNotIn(SECRET, payload)

    def test_loopback_host_names_allowed(self):
        for host in ['127.0.0.1:%d' % self.port, 'localhost:%d' % self.port]:
            with self.subTest(host=host):
                self.assertEqual(self.request('GET', '/health', headers={'Host': host})[0], 200)

    def test_cross_origin_post_rejected(self):
        for origin in ['http://evil.example', 'null', 'http://127.0.0.1:1', 'https://127.0.0.1:%d' % self.port]:
            with self.subTest(origin=origin):
                status, _, payload = self.request('POST', '/analyze', {'text': SECRET}, headers={'Origin': origin})
                self.assertEqual(status, 403)
                self.assertNotIn(SECRET, payload)

    def test_same_origin_post_allowed(self):
        for origin in ['http://127.0.0.1:%d' % self.port, 'http://localhost:%d' % self.port]:
            with self.subTest(origin=origin):
                status, _, _ = self.request('POST', '/analyze', {'text': SECRET},
                                            headers={'Origin': origin, 'Sec-Fetch-Site': 'same-origin'})
                self.assertEqual(status, 200)

    def test_cross_site_fetch_metadata_rejected(self):
        status, _, _ = self.request('POST', '/analyze', {'text': SECRET}, headers={'Sec-Fetch-Site': 'cross-site'})
        self.assertEqual(status, 403)

    def test_simple_form_content_types_rejected(self):
        # Browsers can send these cross-site without a CORS preflight.
        for ctype in ['text/plain', 'application/x-www-form-urlencoded', 'multipart/form-data']:
            with self.subTest(ctype=ctype):
                status, _, _ = self.request('POST', '/analyze', {'text': SECRET}, headers={'Content-Type': ctype})
                self.assertEqual(status, 415)

    def test_json_with_charset_allowed(self):
        status, _, _ = self.request('POST', '/analyze', {'text': SECRET},
                                    headers={'Content-Type': 'application/json; charset=utf-8'})
        self.assertEqual(status, 200)

    def test_preflight_and_other_methods_not_allowed(self):
        for method in ['OPTIONS', 'PUT', 'DELETE']:
            with self.subTest(method=method):
                status, headers, _ = self.request(method, '/analyze')
                self.assertGreaterEqual(status, 400)
                self.assertNotIn('access-control-allow-origin', headers)


class TestRequestValidation(ServerTestCase):
    def assertRejected(self, status, payload, expected=422):
        self.assertEqual(status, expected)
        self.assertNotIn(SECRET, payload)
        self.assertNotIn('Traceback', payload)

    def test_bad_content_length(self):
        for value, expected in [('abc', 400), ('-5', 400), ('60001', 413)]:
            with self.subTest(value=value):
                conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
                conn.putrequest('POST', '/analyze')
                conn.putheader('Content-Type', 'application/json')
                conn.putheader('Content-Length', value)
                conn.endheaders()
                resp = conn.getresponse()
                self.assertRejected(resp.status, resp.read().decode(), expected)
                conn.close()

    def test_missing_length_or_chunked_body_rejected(self):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        conn.request('POST', '/analyze', body=iter([json.dumps({'text': SECRET}).encode()]),
                     headers={'Content-Type': 'application/json'}, encode_chunked=True)
        resp = conn.getresponse()
        self.assertRejected(resp.status, resp.read().decode(), 411)
        conn.close()

    def test_truncated_body_does_not_hang_server(self):
        with socket.create_connection(('127.0.0.1', self.port), timeout=15) as sock:
            sock.sendall(('POST /analyze HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nContent-Type: application/json\r\n'
                          'Content-Length: 500\r\n\r\n{"text": "' % self.port).encode())
            started = time.monotonic()
            data = sock.recv(4096)  # server must give up and close, not wait forever
            self.assertLess(time.monotonic() - started, (Handler.timeout or 99) + 3)
            self.assertNotIn(SECRET.encode(), data)
        self.assertEqual(self.request('GET', '/health')[0], 200)  # still serving

    def test_deeply_nested_json_gives_generic_error(self):
        status, _, payload = self.request('POST', '/analyze', raw=b'[' * 50000)
        self.assertIn(status, (400, 422))
        self.assertNotIn('Traceback', payload)

    def test_body_must_be_object_with_string_text(self):
        for body in [[SECRET], SECRET, {'text': 5}, {'text': [SECRET]}, {'text': None}]:
            with self.subTest(body=body):
                status, _, payload = self.request('POST', '/analyze', body)
                self.assertRejected(status, payload)

    def test_entity_field_types_strict(self):
        bad = [
            {**VALID_ENTITY, 'start': 0.0}, {**VALID_ENTITY, 'start': True}, {**VALID_ENTITY, 'end': '4'},
            {**VALID_ENTITY, 'score': 'high'}, {**VALID_ENTITY, 'score': float('nan')},
            {**VALID_ENTITY, 'source': 'unknown'}, {**VALID_ENTITY, 'label': None},
            {**VALID_ENTITY, 'extra': SECRET}, {k: v for k, v in VALID_ENTITY.items() if k != 'score'}, [0, 4],
        ]
        for entity in bad:
            with self.subTest(entity=entity):
                raw = json.dumps({'text': SECRET, 'entities': [entity]}, allow_nan=True).encode()
                status, _, payload = self.request('POST', '/sanitize', raw=raw)
                self.assertRejected(status, payload)

    def test_entities_must_be_a_list(self):
        for entities in [VALID_ENTITY, 'x', None]:
            with self.subTest(kind=type(entities).__name__):
                status, _, payload = self.request('POST', '/sanitize', {'text': SECRET, 'entities': entities})
                self.assertRejected(status, payload)

    def test_entity_count_is_capped(self):
        # The 60 KB body cap already bounds real requests; the count cap is defence in depth.
        with mock.patch('pii.server.MAX_ENTITIES', 2):
            status, _, payload = self.request('POST', '/sanitize', {'text': SECRET, 'entities': [VALID_ENTITY] * 3})
        self.assertRejected(status, payload)

    def test_valid_sanitize_still_works(self):
        status, _, payload = self.request('POST', '/sanitize', {'text': SECRET, 'entities': [VALID_ENTITY]})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload)['sanitized'], '[PII_PERSON_1]@example.invalid')


class TestSecurityHeaders(ServerTestCase):
    def test_headers_on_success_and_error_responses(self):
        for path, headers in [('/', {}), ('/nope', {}), ('/', {'Host': 'evil.example'})]:
            with self.subTest(path=path, headers=headers):
                _, h, _ = self.request('GET', path, headers=headers)
                self.assertEqual(h.get('cache-control'), 'no-store')
                self.assertEqual(h.get('x-content-type-options'), 'nosniff')
                self.assertEqual(h.get('referrer-policy'), 'no-referrer')
                self.assertEqual(h.get('x-frame-options'), 'DENY')
                self.assertIn("frame-ancestors 'none'", h.get('content-security-policy', ''))
                self.assertNotIn('access-control-allow-origin', h)


if __name__ == '__main__':
    unittest.main()
