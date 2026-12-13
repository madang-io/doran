"""Run the actual Node and Python example CLIs over loopback."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from queue import Empty, Queue
import socket
import subprocess
import sys
from threading import Event, Thread
import unittest


HERE = Path(__file__).resolve().parent


def run_exchange(test, server_args, *, capability, source, wait_ms, release=None):
    with subprocess.Popen([sys.executable, "-B", *server_args],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True) as server:
        try:
            ready = Queue()
            reader = Thread(target=lambda: ready.put(server.stdout.readline()), daemon=True)
            reader.start()
            try:
                ready_line = ready.get(timeout=5)
            except Empty:
                test.fail("executor did not report a listening port")
            if not ready_line.strip().isdigit():
                _, stderr = server.communicate(timeout=5)
                test.fail(f"executor did not report a listening port: {stderr}")
            client = subprocess.run(
                ["node", str(HERE / "requester.mjs"), "--port", ready_line.strip(),
                 "--wait-ms", str(wait_ms), "--capability", capability, "--text", source],
                capture_output=True, text=True, timeout=8,
            )
            _, stderr = server.communicate(release, timeout=8)
            test.assertEqual(server.returncode, 0, stderr)
            test.assertEqual(client.stderr, "")
            response = json.loads(client.stdout)
            events = [json.loads(line) for line in stderr.splitlines()]
            test.assertTrue(all(event["requestId"] == "task-1" for event in events))
            return client.returncode, response, [event["event"] for event in events]
        finally:
            if server.poll() is None:
                server.kill()
                server.wait(timeout=4)


@contextmanager
def chat_stub(status, body, *, hold_reply=False):
    requests = []
    release = Event()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, payload))
            if hold_reply:
                release.wait()
                return
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05},
                        daemon=True)
        worker.start()
        try:
            yield server.server_port, requests
        finally:
            release.set()
            server.shutdown()
            worker.join()


def completion(text, finish_reason="stop"):
    return json.dumps({"choices": [
        {"finish_reason": finish_reason, "message": {"content": text}},
    ]}).encode("utf-8")


class MockDelegationTests(unittest.TestCase):
    def exchange(self, mode, *, capability="summarize", source="The meeting is on Friday.",
                 wait_ms=1500):
        server_args = [str(HERE / "fake_executor.py"), "--mode", mode]
        if mode == "delay":
            server_args.append("--wait-for-release")
        return run_exchange(self, server_args, capability=capability, source=source,
                            wait_ms=wait_ms, release="release\n" if mode == "delay" else None)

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


class LocalModelAdapterTests(unittest.TestCase):
    def exchange(self, port, *, capability="summarize", source="The meeting is on Friday.",
                 io_timeout=2):
        server_args = [str(HERE / "local_model_executor.py"), "--model-port", str(port),
                       "--model", "test-model", "--model-io-timeout", str(io_timeout)]
        # Leave enough time for the adapter to time out before the Doran requester.
        return run_exchange(self, server_args, capability=capability, source=source,
                            wait_ms=5000)

    def assert_single_call(self, requests, source):
        self.assertEqual(len(requests), 1)
        path, payload = requests[0]
        self.assertEqual(path, "/v1/chat/completions")
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual(payload["messages"][-1], {"role": "user", "content": source})
        self.assertIs(payload["stream"], False)

    def assert_unconfirmed(self, exchange):
        code, response, events = exchange
        self.assertEqual(code, 1)
        self.assertEqual(response, {"outcome": "unconfirmed", "reason": "connection_ended",
                                    "requestId": "task-1"})
        self.assertEqual(events, ["model_called", "model_error"])

    def test_success_forwards_input_and_returns_backend_text(self):
        for source, expected in (("Synthetic input A.", "Fixed result A."),
                                 ("Synthetic input B.", "Fixed result B.")):
            with self.subTest(source=source):
                with chat_stub(200, completion(f" {expected} ")) as (port, requests):
                    code, response, events = self.exchange(port, source=source)
                self.assert_single_call(requests, source)
                self.assertEqual(code, 0)
                self.assertEqual(response, {
                    "outcome": "succeeded",
                    "reply": {"type": "task.response", "requestId": "task-1",
                              "status": "succeeded", "result": {"text": expected}},
                })
                self.assertEqual(events, ["model_called", "reply_attempted"])

    def test_http_error_is_unconfirmed(self):
        with chat_stub(500, b"{}") as (port, requests):
            result = self.exchange(port, source="Synthetic input.")
        self.assert_unconfirmed(result)
        self.assert_single_call(requests, "Synthetic input.")

    def test_truncated_output_is_unconfirmed(self):
        with chat_stub(200, completion("Partial result", "length")) as (port, requests):
            result = self.exchange(port, source="Synthetic input.")
        self.assert_unconfirmed(result)
        self.assert_single_call(requests, "Synthetic input.")

    def test_blank_output_is_unconfirmed(self):
        with chat_stub(200, completion(" \t")) as (port, requests):
            result = self.exchange(port, source="Synthetic input.")
        self.assert_unconfirmed(result)
        self.assert_single_call(requests, "Synthetic input.")

    def test_backend_io_timeout_is_not_requester_deadline(self):
        with chat_stub(200, b"", hold_reply=True) as (port, requests):
            result = self.exchange(port, source="Synthetic input.", io_timeout=1)
        self.assert_unconfirmed(result)
        self.assert_single_call(requests, "Synthetic input.")

    def test_backend_not_listening_is_unconfirmed(self):
        # Reserve the port without calling listen, rather than racing on a released port.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reserved:
            reserved.bind(("127.0.0.1", 0))
            self.assert_unconfirmed(self.exchange(reserved.getsockname()[1]))

    def test_unsupported_request_makes_no_backend_call(self):
        with chat_stub(200, completion("Must not be used")) as (port, requests):
            code, response, events = self.exchange(port, capability="translate")
        self.assertEqual(requests, [])
        self.assertEqual(code, 0)
        self.assertEqual(response, {
            "outcome": "rejected",
            "reply": {"type": "task.response", "requestId": "task-1",
                      "status": "rejected", "error": {"code": "unsupported_capability"}},
        })
        self.assertEqual(events, ["reply_attempted"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
