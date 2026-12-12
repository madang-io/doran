"""Run the actual Node and Python example CLIs over loopback."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


HERE = Path(__file__).resolve().parent


class MockDelegationTests(unittest.TestCase):
    def exchange(self, mode, *, capability="summarize", source="The meeting is on Friday.",
                 wait_ms=1500):
        server_args = [sys.executable, "-B", str(HERE / "fake_executor.py"), "--mode", mode]
        if mode == "delay":
            server_args.append("--wait-for-release")
        with subprocess.Popen(server_args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as server:
            try:
                port = int(server.stdout.readline().strip())
                client = subprocess.run(
                    ["node", str(HERE / "requester.mjs"), "--port", str(port),
                     "--wait-ms", str(wait_ms), "--capability", capability, "--text", source],
                    capture_output=True, text=True, timeout=8,
                )
                # A must have exited before the delayed response can be sent.
                _, stderr = server.communicate("release\n" if mode == "delay" else None,
                                               timeout=8)
                self.assertEqual(server.returncode, 0, stderr)
                self.assertEqual(client.stderr, "")
                response = json.loads(client.stdout)
                events = [json.loads(line) for line in stderr.splitlines()]
                self.assertTrue(all(event["requestId"] == "task-1" for event in events))
                return client.returncode, response, [event["event"] for event in events]
            finally:
                if server.poll() is None:
                    server.kill()
                    server.communicate(timeout=4)

    def test_success_uses_matching_id_and_supplied_input(self):
        for source in ("The meeting is on Friday.", "The report is due on Monday."):
            with self.subTest(source=source):
                code, response, events = self.exchange("success", source=source)
                self.assertEqual(code, 0)
                self.assertEqual(response, {
                    "outcome": "succeeded",
                    "reply": {"type": "task.response", "requestId": "task-1",
                              "status": "succeeded", "result": {"text": "Mock: " + source}},
                })
                self.assertEqual(events, ["model_called", "reply_attempted"])

    def test_model_error_is_unconfirmed_not_rejected(self):
        code, response, events = self.exchange("error")
        self.assertEqual(code, 1)
        self.assertEqual(response, {"outcome": "unconfirmed", "reason": "connection_ended",
                                    "requestId": "task-1"})
        self.assertEqual(events, ["model_called", "model_error"])

    def test_late_reply_cannot_turn_unconfirmed_into_success(self):
        code, response, events = self.exchange("delay", wait_ms=300)
        self.assertEqual(code, 1)
        self.assertEqual(response, {"outcome": "unconfirmed", "reason": "deadline",
                                    "requestId": "task-1"})
        self.assertEqual(events.count("model_called"), 1)
        self.assertIn("reply_attempted", events)
        self.assertNotIn("model_error", events)

    def test_unsupported_request_is_rejected_before_model(self):
        code, response, events = self.exchange("error", capability="translate")
        self.assertEqual(code, 0)
        self.assertEqual(response, {
            "outcome": "rejected",
            "reply": {"type": "task.response", "requestId": "task-1",
                      "status": "rejected", "error": {"code": "unsupported_capability"}},
        })
        self.assertEqual(events, ["reply_attempted"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
