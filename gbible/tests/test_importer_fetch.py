"""The download cap applies whether or not a destination file is used."""

import io
import unittest
from unittest import mock

from gbible.importers import runner


class FetchCapTests(unittest.TestCase):
    def _reply(self, size):
        return io.BytesIO(b"x" * size)

    def test_cap_is_honoured_without_a_destination(self):
        with mock.patch.object(runner, "_fetch_retry",
                               return_value=self._reply(1000)):
            with self.assertRaises(runner.InstallErrorFailed):
                runner.fetch("https://example.test/module.zip", max_bytes=100)

    def test_small_response_is_returned(self):
        with mock.patch.object(runner, "_fetch_retry",
                               return_value=self._reply(100)):
            data = runner.fetch("https://example.test/module.zip", max_bytes=200)
        self.assertEqual(len(data), 100)

    def test_checksum_still_verified(self):
        import hashlib
        body = b"module bytes"
        with mock.patch.object(runner, "_fetch_retry",
                               return_value=io.BytesIO(body)):
            self.assertEqual(
                runner.fetch("https://example.test/x",
                             checksum=hashlib.sha256(body).hexdigest()), body)


if __name__ == "__main__":
    unittest.main()
