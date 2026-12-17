"""Offline checks. No real configuration or network access."""
import contextlib
import io
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

cli = runpy.run_path(str(Path(__file__).resolve().parents[1] / "proxmoxcli"))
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
        block = patch.dict(main.__globals__, CONFIG=Path("/nonexistent/proxmoxcli-test"))
        block.start()
        self.addCleanup(block.stop)

    def test_version_offline(self):
        for option in ("--version", "-version", "-v", "-V", "version"):
            main([option])
        self.assertEqual(self.output.getvalue().splitlines(),
                         ["proxmoxcli " + cli["__version__"]] * 5)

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

    def test_config_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "config"
            p.write_text("cluster=lab.example.org\nkey=demo@pve!test=placeholder\n")
            p.chmod(0o600)
            self.assertEqual(cli["config"](p)[1], 8006)
            p.chmod(0o644)
            with self.assertRaises(ValueError):
                cli["config"](p)
