import contextlib
import io
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import MagicMock, patch

main = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))["main"]


class DoctorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "config"
        self.path.write_text("cluster=lab.example\nkey=test@pve!demo=hidden-secret\n")
        self.data = {"cluster/resources": [{"type": "qemu"}], "version": {"version": "8.4.1"},
                     "cluster/status": [{"type": "node"}], "access/permissions": {"/vms/101": {"VM.Audit": 0}}}
        self.socket = MagicMock()
        self.fetch = MagicMock(side_effect=lambda settings, endpoint: self.data[endpoint])
        self.private = MagicMock()
        mock = patch.dict(main.__globals__, CONFIG=self.path, socket=self.socket,
                          check_private_file=self.private, tls_connection=MagicMock(),
                          fetch=self.fetch, peer_pin=lambda conn: "b"*64)
        mock.start()
        self.addCleanup(mock.stop)

    def report(self, fails=False):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            if fails:
                with self.assertRaises(SystemExit) as err:
                    main(["doctor"])
                self.assertEqual(err.exception.code, 1)
            else:
                main(["doctor"])
        self.assertNotIn("hidden-secret", out.getvalue())
        return out.getvalue()

    def test_success(self):
        self.assertIn("10 passed", self.report())

    def test_missing_audit(self):
        self.data["cluster/resources"] = []
        self.data["access/permissions"] = {}
        report = self.report(True)
        self.assertIn("Missing VM.Audit permission", report)
        self.assertIn("8 passed, 1 warning, 1 failed", report)

    def test_unknown_rights(self):
        self.data["access/permissions"] = None
        self.assertIn("9 passed, 1 warning, 0 failed", self.report())

    def test_private_file(self):
        self.private.side_effect = ValueError("hidden-secret")
        self.assertIn("8 skipped", self.report(True))
        self.socket.getaddrinfo.assert_not_called()

    def test_pin_mismatch(self):
        with self.path.open("a") as stream:
            stream.write("fingerprint=" + "a"*64 + "\n")
        self.assertIn("5 skipped", self.report(True))
        self.fetch.assert_not_called()

    def test_auth_failure(self):
        self.fetch.side_effect = ValueError("HTTP 401 from Proxmox. hidden-secret")
        self.assertIn("HTTP 401", self.report(True))
        self.assertEqual(self.fetch.call_count, 1)

    def test_dns_failure(self):
        self.socket.getaddrinfo.side_effect = OSError("hidden-secret")
        self.assertIn("7 skipped", self.report(True))
        self.socket.create_connection.assert_not_called()
