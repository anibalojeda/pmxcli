import contextlib
import csv
import io
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

main = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))["main"]
rows = [
    dict(type="qemu", vmid=101, node="pve01", status="running", name='web, "A"'),
    dict(type="lxc", vmid=102, node="pve01", status="running", name="cache"),
    dict(type="qemu", vmid=103, node="pve02", status="stopped", name="db"),
    dict(type="node", node="pve01", status="online", id="node/pve01", uptime=50),
]


class ResourcesTests(unittest.TestCase):
    def render(self, *options):
        out = io.StringIO()
        with patch.dict(main.__globals__, config=lambda _: (), fetch=lambda *_: rows), contextlib.redirect_stdout(out):
            main(["resources", *options])
        return out.getvalue()

    def test_filters(self):
        for flag, value, indices in [("--type", "vm", [0, 2]), ("--status", "running", [0, 1]),
                                     ("--node", "PVE01", [0, 1, 3])]:
            self.assertEqual(json.loads(self.render(flag, value, "--json")), [rows[i] for i in indices])
        self.assertEqual(json.loads(self.render("--output", "json")), rows)
        self.assertEqual(self.render(), self.render("--output", "table"))
        self.assertNotIn("cache", self.render("--type", "vm"))
        self.assertIn("node/pve01", self.render("--type", "node"))
        self.assertEqual(json.loads(self.render("--node", "missing", "--json")), [])

    def test_csv(self):
        data = list(csv.DictReader(io.StringIO(self.render("--output", "csv"))))
        self.assertEqual(data[0]["name"], rows[0]["name"])
        self.assertEqual(data[0]["uptime"], "")
        self.assertEqual(data[3]["uptime"], "50")
        result = self.render("--type", "vm", "--node", "pve01", "--status", "running", "--output", "csv")
        self.assertEqual([r["vmid"] for r in csv.DictReader(io.StringIO(result))], ["101"])
