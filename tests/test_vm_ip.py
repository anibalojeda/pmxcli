import io
import json
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

main = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))["main"]
VM = dict(type="qemu", vmid=101, node="lab", name="Demo", status="running")
DATA = {"result": [{"name": "eth0", "ip-addresses": [
    {"ip-address": ip} for ip in ("127.0.0.1", "::1", "192.0.2.4", "2001:db8::2")]},
    {"name": "eth1"}]}


class VMIPTests(unittest.TestCase):
    def run_cli(self, args, *responses):
        self.fetch = Mock(side_effect=responses)
        out = io.StringIO()
        with patch.dict(main.__globals__, config=Mock(return_value="settings"),
                        fetch=self.fetch), redirect_stdout(out):
            main(args.split())
        return out.getvalue()

    def test_name(self):
        out = self.run_cli("vm-ip demo", [VM, dict(VM, type="lxc")], DATA)
        self.assertIn("192.0.2.4", out)
        self.assertIn("2001:db8::2", out)
        self.assertNotIn("127.0.0.1", out)
        self.fetch.assert_called_with("settings", "nodes/lab/qemu/101/agent/network-get-interfaces")

    def test_id_json(self):
        data = json.loads(self.run_cli("vm-ip 101 --json", [VM], DATA))
        self.assertEqual(data["vmid"], 101)
        self.assertEqual(len(data["addresses"]), 2)

    def test_name_collisions(self):
        guests = [VM, dict(VM, node="other", vmid=102)]
        with self.assertRaisesRegex(ValueError, "Multiple matches"):
            self.run_cli("vm-ip demo", guests)
        self.assertIn("eth0", self.run_cli("vm-ip demo --node lab", guests, DATA))

    def test_offline(self):
        self.assertIn("network-get-interfaces", self.run_cli("vm-ip demo --preview"))
        self.fetch.assert_not_called()

    def test_unavailable(self):
        for pattern, replies in [("stopped", [[dict(VM, status="stopped")]]),
                                 ("No matching", [[]]),
                                 ("Guest Agent", [[VM], ValueError("HTTP 500")]),
                                 ("no usable", [[VM], {"result": []}])]:
            with self.assertRaisesRegex(ValueError, pattern):
                self.run_cli("vm-ip demo", *replies)

    def test_status_lookup(self):
        self.run_cli("vm-status demo", [VM], {"status": "running"})
        self.assertEqual(self.fetch.call_args[0][1], "nodes/lab/qemu/101/status/current")
