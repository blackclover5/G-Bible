"""Live HTTP checks for the local server's request plumbing.

The route table has plenty of contract tests; these cover the transport around
it -- the Host/Origin and CSRF guards, and request framing that used to be able
to pin a server thread.
"""

import http.client
import os
import shutil
import socket
import tempfile
import threading
import unittest
from unittest import mock

from gbible.server.app import serve
from gbible.server.routes import CSRF_HEADER, CSRF_TOKEN


class ServerHTTPTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.mkdtemp(prefix="gbible-http-")
        self.addCleanup(lambda: shutil.rmtree(home, True))
        patcher = mock.patch.dict(os.environ, {"GBIBLE_HOME": home})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.httpd = serve("127.0.0.1", 0)
        self.addCleanup(self._stop)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.port = self.httpd.server_address[1]

    def _stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def request(self, method, path, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        h = {"Host": f"127.0.0.1:{self.port}"}
        h.update(headers or {})
        conn.request(method, path, headers=h)
        response = conn.getresponse()
        status = response.status
        response.read()
        conn.close()
        return status

    def test_host_guard_refuses_foreign_host(self):
        self.assertEqual(self.request("GET", "/"), 200)
        self.assertEqual(self.request("GET", "/", {"Host": "evil.example"}), 403)

    def test_api_requires_csrf_token(self):
        self.assertEqual(self.request("GET", "/api/status"), 403)
        self.assertEqual(
            self.request("GET", "/api/status", {CSRF_HEADER: CSRF_TOKEN}), 200)

    def test_static_path_cannot_escape_web_dir(self):
        self.assertEqual(self.request("GET", "/media/../gbible/__init__.py"), 403)

    def test_negative_content_length_is_refused_without_blocking(self):
        # rfile.read(-1) waits for EOF.  A crafted header used to pin a thread
        # on a connection that never sent a body; the reply must be immediate.
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as sock:
            sock.sendall((
                f"POST /api/status HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.port}\r\n"
                f"{CSRF_HEADER}: {CSRF_TOKEN}\r\n"
                f"Content-Length: -1\r\n\r\n").encode())
            sock.settimeout(3)
            line = sock.recv(200).split(b"\r\n", 1)[0].decode("ascii")
        self.assertIn("400", line)


class RequestHelpersTests(unittest.TestCase):
    def test_source_budget_is_clamped(self):
        from gbible.server.routes.common import _source_budget
        self.assertIsNone(_source_budget(None))
        self.assertIsNone(_source_budget(""))
        self.assertIsNone(_source_budget("abc"))
        self.assertEqual(_source_budget("5"), 5)
        self.assertEqual(_source_budget("1000000"), 30)
        self.assertEqual(_source_budget("-3"), 1)


if __name__ == "__main__":
    unittest.main()
