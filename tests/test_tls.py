import contextlib
import io
from pathlib import Path
import runpy
import ssl
import tempfile
import unittest
from unittest.mock import Mock, patch

main = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))["main"]
key = "demo@pve!test=placeholder"
pin = "ab" * 32


class CertificateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "config"
        self.output = io.StringIO()
        self.fetch = Mock(return_value=[])
        self.probe = Mock(return_value=pin)
        for guard in (contextlib.redirect_stdout(self.output),
                      patch("socket.socket.connect", side_effect=AssertionError("network")),
                      patch.dict(main.__globals__, CONFIG=self.path, fetch=self.fetch, probe=self.probe)):
            guard.__enter__()
            self.addCleanup(guard.__exit__, None, None, None)

    def untrusted(self):
        error = ssl.SSLCertVerificationError()
        error.verify_message = "test CA"
        self.probe.side_effect = [error, pin]

    def test_pin_setup(self):
        self.untrusted()
        with patch("builtins.input", side_effect=["lab", "443", "yes"]), patch(
                "getpass.getpass", return_value=key):
            main(["config-init"])
        settings = ("lab", 443, key, pin)
        self.fetch.assert_called_once_with(settings, "cluster/resources")
        self.assertEqual(main.__globals__["config"](self.path), settings)
        self.assertNotIn(key, self.output.getvalue())

    def test_cancel_before_key(self):
        for response in ("", "no", EOFError(), KeyboardInterrupt()):
            self.untrusted()
            with patch("builtins.input", side_effect=["lab", "", response]), patch(
                    "getpass.getpass") as prompt, self.assertRaises(ValueError):
                main(["config-init"])
            prompt.assert_not_called()
            self.fetch.assert_not_called()
            self.assertFalse(self.path.exists())

    def test_connection_failure(self):
        self.fetch.side_effect = ValueError("denied")
        with patch("builtins.input", side_effect=["lab", ""]), patch(
                "getpass.getpass", return_value=key), self.assertRaisesRegex(ValueError, "denied"):
            main(["config-init"])
        self.assertFalse(self.path.exists())

    def test_update(self):
        write = main.__globals__["write_private"]
        write(self.path, f"# keep\ncluster=lab\nport=8443\nkey={key}\nfingerprint={'00'*32}\n")
        original = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "differs"):
            main(["fingerprint"])
        with patch("builtins.input", return_value=""), self.assertRaises(ValueError):
            main(["fingerprint", "--update"])
        self.probe.side_effect = [pin, "cd"*32]
        with patch("builtins.input", return_value="y"), self.assertRaisesRegex(ValueError, "changed"):
            main(["fingerprint", "--update"])
        self.assertEqual(self.path.read_bytes(), original)
        self.probe.side_effect = None
        with patch("builtins.input", return_value="y"):
            main(["fingerprint", "--update"])
        main(["fingerprint"])
        self.assertIn("# keep", self.path.read_text())
        main(["config-check"])
        self.fetch.assert_not_called()
        main(["config-check", "--connect"])
        self.fetch.assert_called_once_with(("lab", 8443, key, pin), "cluster/resources")
        self.assertNotIn(key, self.output.getvalue())

    def test_pin_mismatch_blocks_request(self):
        conn = Mock()
        conn.sock.getpeercert.return_value = b"unexpected certificate"
        fetch = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))["fetch"]
        with patch("http.client.HTTPSConnection", return_value=conn), self.assertRaisesRegex(
                ValueError, "fingerprint changed"):
            fetch(("lab", 8006, key, pin), "cluster/resources")
        conn.request.assert_not_called()
        conn.close.assert_called_once()
