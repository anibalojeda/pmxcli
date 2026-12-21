"""Exercise failed API calls without opening a network connection."""
import http.client
import io
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock, patch

cli = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pmxcli"))
fetch = cli["fetch"]
settings = ("offline.invalid", 443, "demo@pve!test=token-value", None)


class ErrorTests(unittest.TestCase):
    def failure(self, status, response_body, endpoint="cluster/resources", **kwargs):
        body = response_body
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        sock = Mock()
        sock.makefile.return_value = io.BytesIO(
            b"HTTP/1.1 " + status.encode() + b"\r\n\r\n" + body)
        response = http.client.HTTPResponse(sock)
        response.begin()
        self.addCleanup(response.close)
        with patch("http.client.HTTPSConnection") as conn:
            conn.return_value.getresponse.return_value = response
            with self.assertRaises(cli["ProxmoxError"]) as raised:
                fetch(settings, endpoint, **kwargs)
            conn.return_value.request.assert_called_once()
            conn.return_value.close.assert_called_once()
        self.assertEqual(raised.exception.status, int(status[:3]))
        return str(raised.exception)

    def test_shutdown(self):
        result = self.failure("500 Internal Server Error", {"message": "VM is locked (backup)"},
                              "nodes/pve01/qemu/138/status/shutdown", method="POST")
        self.assertEqual(result, "ERROR: VM shutdown failed\n\nNode:       pve01\n"
                         "VMID:       138\nHTTP:       500\nReason:     Internal Server Error\n"
                         "Message:    VM is locked (backup)")

    def test_validation(self):
        result = self.failure("400 Parameter verification failed",
                              {"message": "Parameter verification failed",
                               "errors": {"cores": "must be positive", "memory": "invalid integer"}})
        self.assertEqual(result.count("Parameter verification failed"), 1)
        self.assertIn("cores - must be positive", result)
        self.assertIn("memory - invalid integer", result)

    def test_secrets(self):
        result = self.failure("403 denied token-value", {
            "message": "session-value csrf-value pass+word pass word demo@pve!test=token-value",
            "errors": {"password": "private-value", "note": "Authorization: Bearer other-value",
                       "name": "bad\n\x1b[31mname", "token-value": "secret"}},
            "nodes/demo/lxc/101/config?password=pass+word",
            headers={"Cookie": "PVEAuthCookie=session-value", "CSRFPreventionToken": "csrf-value"})
        for private in ("token-value", "session-value", "csrf-value", "pass word", "pass+word",
                        "private-value", "other-value", "demo@pve", "\x1b", "?password"):
            self.assertNotIn(private, result)
        self.assertIn("[redacted]", result)
        self.assertIn("Container request failed", result)

    def test_non_json_and_large_responses(self):
        for body in (b"<html>private</html>", b"{", b"[]", b"", b'{"message":"private"}' + b" "*65536):
            result = self.failure("502 Bad Gateway", body)
            self.assertIn("Bad Gateway", result)
            self.assertNotIn("private", result)

    def test_body_read_failure(self):
        with patch.object(http.client.HTTPResponse, "read", side_effect=TimeoutError):
            self.assertIn("Unauthorized", self.failure("401 Unauthorized", b""))

    def test_ticket_password(self):
        result = self.failure("401 Login failed", {"message": "invalid value: fake-login"},
                              "access/ticket", method="POST", body="password=fake-login")
        self.assertNotIn("fake-login", result)
