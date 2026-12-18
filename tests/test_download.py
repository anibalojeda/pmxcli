"""Exercise the real HTTP response parser with local byte streams."""
import http.client
import io
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch

fetch = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))["fetch"]


class DownloadTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.target = Path(directory.name) / "restore.bin"

    def download(self, wire):
        sock = Mock()
        sock.makefile.return_value = io.BytesIO(b"HTTP/1.1 " + wire)
        response = http.client.HTTPResponse(sock)
        self.addCleanup(response.close)
        response.begin()
        with patch("http.client.HTTPSConnection") as conn:
            conn.return_value.getresponse.return_value = response
            return fetch(("offline.invalid", 443, "dummy", None), "test/download",
                         output=str(self.target))

    def test_short_body_and_retry(self):
        with self.assertRaisesRegex(ValueError, "expected 10 bytes, received 3"):
            self.download(b"200 OK\r\nContent-Length: 10\r\n\r\nabc")
        self.assertEqual(list(self.target.parent.iterdir()), [])
        result = self.download(b"200 OK\r\nContent-Length: 3\r\n\r\nabc")
        self.assertEqual(result, {"saved": str(self.target)})
        self.assertEqual(self.target.read_bytes(), b"abc")
        self.assertEqual(list(self.target.parent.iterdir()), [self.target])

    def test_partial_response(self):
        with self.assertRaisesRegex(ValueError, "206"):
            self.download(b"206 Partial Content\r\nContent-Length: 3\r\n\r\nabc")
        self.assertEqual(list(self.target.parent.iterdir()), [])

    def test_chunked(self):
        start = b"200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n"
        with self.assertRaises(http.client.IncompleteRead):
            self.download(start)
        self.assertEqual(list(self.target.parent.iterdir()), [])
        self.download(start + b"0\r\n\r\n")
        self.assertEqual(self.target.read_bytes(), b"abc")

    def test_timeout(self):
        with patch("shutil.copyfileobj", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                self.download(b"200 OK\r\n\r\nabc")
        self.assertEqual(list(self.target.parent.iterdir()), [])

    def test_existing_file(self):
        self.target.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            self.download(b"200 OK\r\n\r\nabc")
        self.assertEqual(self.target.read_bytes(), b"original")
        self.assertEqual(list(self.target.parent.iterdir()), [self.target])
