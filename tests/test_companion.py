"""Phone companion mode: one explicitly configured Tailscale name, everything else unchanged.

Only fictional text. Servers run in-process on an ephemeral loopback port.
"""
import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

from pii.server import Handler, parse_trusted_host

TRUSTED = 'pii-laptop.tail1234.ts.net'
BODY = {'text': 'Sita Rao', 'entities': [{'start': 0, 'end': 4, 'label': 'PERSON', 'score': 1, 'source': 'manual'}]}


class _Server(unittest.TestCase):
    trusted = None

    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.server.trusted_host = cls.trusted
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def req(self, method, path, host, headers=None, body=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        hdrs = {'Host': host}
        data = None
        if body is not None:
            data = json.dumps(body).encode('utf-8')
            hdrs['Content-Type'] = 'application/json'
        hdrs.update(headers or {})
        conn.putrequest(method, path, skip_host=True)
        for k, v in hdrs.items():
            conn.putheader(k, v)
        if data is not None:
            conn.putheader('Content-Length', str(len(data)))
        conn.endheaders(data)
        resp = conn.getresponse()
        payload = resp.read().decode('utf-8', errors='replace')
        conn.close()
        return resp.status, payload

    def loopback(self):
        return f'127.0.0.1:{self.port}'


class TestParseTrustedHost(unittest.TestCase):
    def test_accepts_tailscale_names_and_normalises_case(self):
        self.assertEqual(parse_trusted_host(TRUSTED), TRUSTED)
        self.assertEqual(parse_trusted_host('  PII-Laptop.Tail1234.TS.NET '), TRUSTED)
        self.assertIsNone(parse_trusted_host(None))
        self.assertIsNone(parse_trusted_host(''))

    def test_rejects_anything_but_a_bare_tailscale_name(self):
        for bad in ('*', '*.ts.net', 'ts.net', 'tail1234.ts.net', 'evil.example', 'pii.tail1234.ts.net.evil.example',
                    'https://' + TRUSTED, TRUSTED + ':443', TRUSTED + '/', '100.64.0.1', '0.0.0.0',
                    'a_b.tail1234.ts.net', '-a.tail1234.ts.net', 'a..tail1234.ts.net', TRUSTED + ',evil.example',
                    'pii laptop.tail1234.ts.net', 'x' * 64 + '.tail1234.ts.net'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_trusted_host(bad)


class TestDefaultIsLoopbackOnly(_Server):
    trusted = None

    def test_tailscale_host_and_origin_rejected_without_configuration(self):
        self.assertEqual(self.req('GET', '/', TRUSTED)[0], 403)
        status, _ = self.req('POST', '/sanitize', self.loopback(), {'Origin': 'https://' + TRUSTED}, BODY)
        self.assertEqual(status, 403)

    def test_existing_loopback_flow_unchanged(self):
        self.assertEqual(self.req('GET', '/', self.loopback())[0], 200)
        status, payload = self.req('POST', '/sanitize', self.loopback(), {'Origin': 'http://' + self.loopback()}, BODY)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload)['sanitized'], '[PII_PERSON_1] Rao')


class TestTrustedTailscaleHost(_Server):
    trusted = TRUSTED

    def test_trusted_host_serves_ui_and_status(self):
        for host in (TRUSTED, TRUSTED + ':443', TRUSTED.upper()):
            with self.subTest(host=host):
                self.assertEqual(self.req('GET', '/', host)[0], 200)
                self.assertEqual(self.req('GET', '/model-status', host)[0], 200)

    def test_same_origin_https_post_allowed(self):
        hdrs = {'Origin': 'https://' + TRUSTED, 'Sec-Fetch-Site': 'same-origin'}
        for path, body in (('/sanitize', BODY), ('/analyze', {'text': 'mail demo@example.invalid', 'mode': 'rules'})):
            with self.subTest(path=path):
                status, payload = self.req('POST', path, TRUSTED, hdrs, body)
                self.assertEqual(status, 200, payload)
        # Tailscale Serve may also forward with the loopback Host; the https Origin is still accepted.
        self.assertEqual(self.req('POST', '/sanitize', self.loopback(), hdrs, BODY)[0], 200)

    def test_loopback_still_works_when_companion_enabled(self):
        self.assertEqual(self.req('GET', '/', self.loopback())[0], 200)
        hdrs = {'Origin': 'http://' + self.loopback()}
        self.assertEqual(self.req('POST', '/sanitize', self.loopback(), hdrs, BODY)[0], 200)

    def test_other_hosts_still_rejected(self):
        for host in ('evil.example', 'other.tail1234.ts.net', TRUSTED + '.evil.example', TRUSTED + ':8443',
                     '100.101.102.103', '100.101.102.103:8765', ''):
            with self.subTest(host=host):
                self.assertEqual(self.req('GET', '/', host)[0], 403)

    def test_unauthorised_origins_rejected(self):
        for origin in ('http://' + TRUSTED, 'https://evil.example', 'https://other.tail1234.ts.net',
                       'https://' + TRUSTED + ':8443', 'https://' + TRUSTED + '.evil.example', 'null'):
            with self.subTest(origin=origin):
                status, payload = self.req('POST', '/sanitize', TRUSTED, {'Origin': origin}, BODY)
                self.assertEqual(status, 403)
                self.assertNotIn('Sita', payload)

    def test_cross_site_fetch_metadata_rejected(self):
        hdrs = {'Origin': 'https://' + TRUSTED, 'Sec-Fetch-Site': 'cross-site'}
        self.assertEqual(self.req('POST', '/sanitize', TRUSTED, hdrs, BODY)[0], 403)

    def test_forwarded_headers_are_not_trusted(self):
        hdrs = {'X-Forwarded-Host': TRUSTED, 'X-Forwarded-Proto': 'https', 'Forwarded': 'host=' + TRUSTED}
        self.assertEqual(self.req('GET', '/', 'evil.example', hdrs)[0], 403)

    def test_no_cors_headers_and_form_posts_rejected(self):
        hdrs = {'Origin': 'https://' + TRUSTED}
        status, _ = self.req('OPTIONS', '/sanitize', TRUSTED, hdrs)
        self.assertNotEqual(status, 200)
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        conn.request('POST', '/sanitize', body=b'text=x', headers={'Host': TRUSTED, 'Origin': 'https://' + TRUSTED,
                                                                   'Content-Type': 'application/x-www-form-urlencoded'})
        resp = conn.getresponse(); resp.read()
        self.assertEqual(resp.status, 415)
        self.assertIsNone(resp.getheader('Access-Control-Allow-Origin'))
        conn.close()


class TestCompanionUi(unittest.TestCase):
    def test_companion_notice_hidden_by_default_and_honest(self):
        from pathlib import Path
        web = Path(__file__).resolve().parent.parent / 'web'
        html = (web / 'index.html').read_text(encoding='utf-8')
        self.assertIn('id="companion" class="companion" hidden', html)
        self.assertIn('inference always stays on the laptop', html.lower())
        app = (web / 'app.js').read_text(encoding='utf-8')
        self.assertIn('Cannot reach the laptop', app)
        self.assertIn('AbortController', app)


if __name__ == '__main__':
    unittest.main()
