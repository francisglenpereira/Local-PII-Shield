"""HTTP-level tests against pii.server.Handler on an ephemeral loopback port.

Only fictional text. The server is started in-process and shut down after the class.
"""
import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

from pii.server import Handler

SECRET = 'demo@example.invalid'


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


if __name__ == '__main__':
    unittest.main()
