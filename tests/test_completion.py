"""Offline shell completion tests."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import os
import runpy
import shutil
import subprocess
import unittest
from unittest.mock import patch

cli = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))


class CompletionTests(unittest.TestCase):
    def generate(self, shell):
        buf = StringIO()
        with redirect_stdout(buf), patch.dict(cli["main"].__globals__,
                                             config=None, fetch=None):
            cli["main"](["completion", shell])
        return buf.getvalue()

    def test_shell_scripts(self):
        for shell in ("zsh", "bash", "fish"):
            with self.subTest(shell=shell):
                script = self.generate(shell)
                for name in cli["CAT"]:
                    self.assertIn(name, script)
                for word in ("resources", "--vmid", "--preview", "--json"):
                    self.assertIn(word, script)
                if shutil.which(shell) and os.name == "posix":
                    subprocess.run([shell, "-n"], input=script, text=True, check=True)

    def test_invalid_shell(self):
        with self.assertRaises(ValueError):
            cli["main"](["completion", "unknown"])

    @unittest.skipUnless(shutil.which("bash") and os.name == "posix", "Needs Bash")
    def test_bash_suggestions(self):
        script = self.generate("bash") + """
COMP_WORDS=(pmxcli reso)
COMP_CWORD=1
_pmxcli
echo "${COMPREPLY[*]}"
COMP_WORDS=(pmxcli --json vm-status --vmi)
COMP_CWORD=3
_pmxcli
echo "${COMPREPLY[*]}"
"""
        self.assertEqual(subprocess.check_output(["bash"], input=script, text=True),
                         "resources\n--vmid\n")
