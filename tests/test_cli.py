"""Offline checks. No real configuration or network access."""
import os
import subprocess
import contextlib
import io
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

cli = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))
main = cli["main"]


class OfflineTests(unittest.TestCase):
    def setUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("Network disabled"))
        guard.start()
        self.addCleanup(guard.stop)
        self.output = io.StringIO()
        capture = contextlib.redirect_stdout(self.output)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)
        block = patch.dict(main.__globals__, CONFIG=Path("/nonexistent/pmxcli-test"))
        block.start()
        self.addCleanup(block.stop)

    def test_version_offline(self):
        for option in ("--version", "-version", "-v", "-V", "version"):
            main([option])
        self.assertEqual(self.output.getvalue().splitlines(),
                         ["pmxcli " + cli["__version__"]] * 5)

    def test_catalog(self):
        routes = set()
        for name, (method, path, *_) in cli["CAT"].items():
            self.assertIn(method, ("GET", "POST", "PUT", "DELETE"))
            self.assertIn(path, cli["parser_for"](name).format_help())
            self.assertNotIn((method, path), routes)
            routes.add((method, path))
        self.assertTrue(routes)

    def test_preview_defaults(self):
        for command in ("vm-stop", "vm-delete", "vm-create"):
            main([command, "--node", "lab", "--vmid", "901"])
        self.assertEqual(self.output.getvalue().count("PREVIEW ONLY"), 3)

    def test_indexed_field(self):
        main(["vm-create", "--node", "lab", "--vmid", "901",
              "--param", "scsi0=lab-storage:32", "--preview"])
        self.assertIn("scsi0", self.output.getvalue())

    def test_summary_previews(self):
        for command in ("resources", "cluster"):
            main([command, "--preview"])
        main(["vm-status", "example", "--preview"])

    def test_vm_lookup(self):
        guests = [{"name": "demo", "node": "lab", "type": "qemu", "vmid": 901}]
        def fetch(settings, endpoint, *args):
            if endpoint == "cluster/resources":
                return guests
            self.assertEqual(endpoint, "nodes/lab/qemu/901/status/current")
            return {"status": "running"}
        with patch.dict(main.__globals__, config=lambda _: (), fetch=fetch):
            main(["vm-status", "vmid", "DEMO"])
            self.assertIn("running", self.output.getvalue())
            guests.append(dict(guests[0], vmid=902))
            with self.assertRaisesRegex(ValueError, "Multiple matches"):
                main(["vm-status", "demo"])

    def test_config_init_is_private_and_never_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / ".pmxcli" / "config"
            key = "demo@pve!test=placeholder"
            with patch("builtins.input", side_effect=["192.0.2.10", ""]), patch(
                    "getpass.getpass", return_value=key), patch.dict(main.__globals__, CONFIG=target,
                    probe=lambda *a, **kw: None, fetch=lambda *a: []):
                main(["config-init"])
                main(["config-check"])
            self.assertEqual(cli["config"](target), ("192.0.2.10", 8006, key, ""))
            self.assertNotIn(key, self.output.getvalue())
            with target.open() as f:
                cli["check_private_file"](f)
            target.write_text("existing file")
            with self.assertRaises(ValueError):
                cli["init_config"](target)
            self.assertEqual(target.read_text(), "existing file")

    def test_config_init_invalid_or_cancelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / ".pmxcli" / "config"
            for host, value in [("https://lab", "bad"), ("lab:8006", "bad"),
                                ("lab", "invalid"), ("lab", KeyboardInterrupt())]:
                with patch("builtins.input", side_effect=[host, ""]), patch.dict(
                        main.__globals__, probe=lambda *a, **kw: None), patch(
                        "getpass.getpass", side_effect=[value]), self.assertRaises(ValueError):
                    cli["init_config"](target)
                self.assertFalse(target.exists())

    def test_config_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "config"
            p.write_text("cluster=lab.example.org\nkey=demo@pve!test=placeholder\n")
            if os.name == "nt":
                import win32security as security
                import win32api
                token = security.OpenProcessToken(win32api.GetCurrentProcess(), 8)
                sid = security.ConvertSidToStringSid(security.GetTokenInformation(token, security.TokenUser)[0])
                subprocess.run(["icacls", str(p), "/setowner", f"*{sid}"], check=True)
                subprocess.run(["icacls", str(p), "/inheritance:r", "/grant:r", f"*{sid}:F"], check=True)
            else:
                p.chmod(0o600)
            self.assertEqual(cli["config"](p)[1], 8006)
            with patch.dict(main.__globals__, CONFIG=p):
                main(["config-check"])
                self.assertIn("Configuration OK", self.output.getvalue())
                self.assertNotIn("placeholder", self.output.getvalue())
            if os.name == "nt":
                subprocess.run(["icacls", str(p), "/grant", "*S-1-1-0:R"], check=True)
            else:
                p.chmod(0o644)
            with self.assertRaises(ValueError):
                cli["config"](p)
