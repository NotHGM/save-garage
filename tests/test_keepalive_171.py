"""The page's server keeps its connections (1.71.0). It answered HTTP/1.0: a new connection for every file, closed right
after the answer. On some Windows PCs dozens of those at once were reset (net::ERR_CONNECTION_RESET), so the window said
"Save Garage's page is taking long to open" and the browser stayed empty as well. .topnotch found it on 22 Dec 2026: with
HTTP/1.1 the page opened at once.

Kept connections need care the old ones didn't: a body that wasn't read must never be taken for the next request, and an
answer must not wait for the browser's next word.
"""
import http.client
import json
import socket
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'engine'))
import app  # noqa: E402

JSON = {'Content-Type': 'application/json'}


class Kept(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        make = getattr(app, 'PageServer', app.ThreadingHTTPServer)
        cls.srv = make(('127.0.0.1', 0), app.H)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.token = patch.object(app, 'TOKEN', '')
        cls.token.start()

    @classmethod
    def tearDownClass(cls):
        cls.token.stop()
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        self.c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=20)
        self.addCleanup(self.c.close)

    def ask(self, method, path, body=None, headers=None):
        self.c.request(method, path, body=body, headers=headers or {})
        r = self.c.getresponse()
        return r.status, r.read(), r

    def raw(self, data, wait=5):
        """The bytes a client gets for these bytes, until the server closes or says nothing for a while."""
        s = socket.create_connection(('127.0.0.1', self.port), timeout=wait)
        self.addCleanup(s.close)
        s.sendall(data)
        got = b''
        try:
            while True:
                x = s.recv(65536)
                if not x:
                    return got, True
                got += x
        except (socket.timeout, TimeoutError):
            return got, False
        except ConnectionResetError:
            return got, True

    def test_the_files_of_the_page_on_one_connection(self):
        sock = None
        for name in ('styles.css', 'app.js', 'tokens.css', 'boot-check.js', 'no-such-file.js', 'styles.css'):
            status, body, r = self.ask('GET', '/' + name)
            self.assertEqual(r.version, 11)
            self.assertFalse(r.will_close, name)
            self.assertEqual(len(body), int(r.getheader('Content-Length')))
            if (ROOT / 'ui' / name).is_file():
                self.assertEqual((status, body), (200, (ROOT / 'ui' / name).read_bytes()), name)
            else:
                self.assertEqual(status, 404)
            self.assertIsNotNone(self.c.sock)
            self.assertIs(sock or self.c.sock, self.c.sock)      # the same connection all along
            sock = self.c.sock

    def test_a_refused_body_is_never_the_next_request(self):
        # a form's Content-Type is refused before the body is read: what is in it looks like a request of its own
        inner = b'GET /api/state HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n'
        got, closed = self.raw(b'POST /api/network HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: text/plain\r\n'
                               b'Content-Length: %d\r\n\r\n' % len(inner) + inner)
        self.assertEqual(got.count(b'HTTP/1.1 '), 1, got[:300])
        self.assertIn(b'Connection: close', got)
        self.assertTrue(closed)

    def test_a_length_that_is_no_number_ends_the_connection(self):
        for head in (b'Content-Length: x', b'Transfer-Encoding: chunked'):
            got, closed = self.raw(b'POST /api/network HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n'
                                   + head + b'\r\n\r\n0\r\n\r\nGET /styles.css HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n')
            self.assertLessEqual(got.count(b'HTTP/1.1 '), 1, head)
            self.assertTrue(closed, head)

    def test_a_read_body_keeps_the_connection(self):
        with patch.object(app.G, 'reachable', return_value=True):
            for _ in range(3):
                status, body, r = self.ask('POST', '/api/network', b'{}', JSON)
                self.assertEqual(status, 200, body)
                self.assertFalse(r.will_close)

    def test_an_error_keeps_answers_in_step(self):
        with patch.object(app, 'public_state', side_effect=RuntimeError('x')):
            status, body, _ = self.ask('GET', '/api/state')
        self.assertEqual((status, json.loads(body)['error']), (500, 'internal'))
        self.assertEqual(self.ask('GET', '/styles.css')[1], (ROOT / 'ui' / 'styles.css').read_bytes())

    def test_a_client_that_wants_it_closed_gets_that(self):
        for data in (b'GET /tokens.css HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n',
                     b'GET /tokens.css HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n'):
            got, closed = self.raw(data)
            self.assertTrue(closed)
            self.assertTrue(got.endswith((ROOT / 'ui' / 'tokens.css').read_bytes()))

    def test_no_wait_between_the_head_and_the_body_of_an_answer(self):
        self.assertTrue(app.H.disable_nagle_algorithm)
        self.ask('GET', '/tokens.css')
        t = time.monotonic()
        for _ in range(40):
            self.ask('GET', '/tokens.css')
        self.assertLess(time.monotonic() - t, 40 * .035)         # 40 ms each with the wait

    def test_an_idle_connection_goes_away(self):
        with patch.object(app.H, 'IDLE', .4, create=True):
            self.assertEqual(self.ask('GET', '/tokens.css')[0], 200)
            s = self.c.sock
            s.settimeout(5)
            self.assertEqual(s.recv(1), b'')

    def test_a_slow_answer_is_not_an_idle_connection(self):
        def slow(*_, **__):
            time.sleep(1)
            return {'slow': True}
        with patch.object(app.H, 'IDLE', .3, create=True), patch.object(app, 'public_state', side_effect=slow):
            status, body, _ = self.ask('GET', '/api/state')
        self.assertEqual((status, json.loads(body)), (200, {'slow': True}))

    def test_a_stopped_server_doesnt_answer_on_a_kept_connection(self):
        self.assertEqual(self.ask('GET', '/tokens.css')[0], 200)
        with patch.dict(app.SRV, {'over': True}):
            with self.assertRaises((http.client.HTTPException, OSError)):
                self.ask('GET', '/tokens.css')

    def test_sixty_files_at_once(self):
        want, bad = (ROOT / 'ui' / 'tokens.css').read_bytes(), []

        def one():
            try:
                c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=30)
                c.request('GET', '/tokens.css')
                if c.getresponse().read() != want:
                    bad.append('other bytes')
                c.close()
            except Exception as e:
                bad.append(repr(e))
        ts = [threading.Thread(target=one) for _ in range(60)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(bad, [])
        self.assertGreaterEqual(self.srv.request_queue_size, 60)


if __name__ == '__main__':
    unittest.main()
