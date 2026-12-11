import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import unittest
from contextlib import contextmanager
from unittest.mock import Mock

from check_json_profile import wait_for_port


IMPLEMENTATION = Path(__file__).resolve().parents[2] / "implementations" / "python"
sys.path.insert(0, str(IMPLEMENTATION))
from transport import receive_messages


PASSAGE = "회의는 금요일이다. 안건은 도란의 첫 통신 규칙이다."
SUMMARY = "금요일 회의에서 도란의 첫 통신 규칙을 논의한다."
HOST = "127.0.0.1"
TIMEOUT = 5


def packet(message):
    return json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n"


@contextmanager
def node(name, *options):
    process = subprocess.Popen(
        [sys.executable, "-B", str(IMPLEMENTATION / (name + ".py")), *options],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    try:
        yield process
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=TIMEOUT)


class FramingTests(unittest.TestCase):
    def test_receive_boundaries(self):
        first = {"input": {"text": "한글\n문장"}}
        second = {"requestId": "42"}
        data = packet(first)
        split = data.index("한".encode()) + 1
        for chunks in ([data[:split], data[split:], packet(second)],
                       [data + packet(second)], [bytes([b]) for b in data + packet(second)]):
            with self.subTest(reads=len(chunks)):
                sock = Mock()
                sock.recv.side_effect = [*chunks, b""]
                self.assertEqual(list(receive_messages(sock)), [first, second])

    def test_unterminated_valid_json_is_not_a_message(self):
        sock = Mock()
        sock.recv.side_effect = [b'{}\n{"requestId":"unfinished"}', b""]
        self.assertEqual(list(receive_messages(sock)), [{}])


class LocalExchangeTests(unittest.TestCase):
    def test_three_exchanges_between_separate_processes(self):
        with node("executor") as executor:
            with node("requester", "--port", str(wait_for_port(executor.stdout, TIMEOUT))) as requester:
                output, errors = requester.communicate(timeout=TIMEOUT)
                self.assertEqual(requester.returncode, 0, errors)
            _, errors = executor.communicate(timeout=TIMEOUT)
            self.assertEqual(executor.returncode, 0, errors)
        capabilities, summary, rejection = map(json.loads, output.splitlines())
        self.assertEqual(capabilities, {"type": "capabilities.response", "requestId": "q-01",
                                        "capabilities": ["summarize"]})
        self.assertEqual(summary, {"type": "task.response", "requestId": "t-01",
                                   "status": "succeeded", "result": {"text": SUMMARY}})
        self.assertEqual(rejection["type"], "task.response")
        self.assertEqual(rejection["requestId"], "t-02")
        self.assertEqual(rejection["status"], "rejected")
        self.assertEqual(rejection["error"]["code"], "unsupported_capability")
        self.assertNotIn("result", rejection)

    def test_executor_frames_and_validates_direct_tasks(self):
        task = {"type": "task.request", "requestId": "42", "capability": "summarize",
                "input": {"text": PASSAGE}}
        unsupported = dict(task, capability="translate", input={}, requestId="43", extra=True)
        with node("executor") as executor:
            with socket.create_connection((HOST, wait_for_port(executor.stdout, TIMEOUT)), TIMEOUT) as conn:
                # Include bad UTF-8, incomplete request fields, and an invalid summary.
                conn.sendall(b'\xff\n[]\n' + packet({"type": "task.request"})
                             + packet(dict(task, input=None)) + packet(dict(task, input={})))
                wire = packet(task)
                cut = wire.index("회".encode()) + 1
                conn.sendall(wire[:cut])
                conn.sendall(wire[cut:] + packet(unsupported) + wire[:-1])
                conn.shutdown(socket.SHUT_WR)
                with conn.makefile("rb") as stream:
                    summary, denial = [json.loads(line) for line in stream]
            _, errors = executor.communicate(timeout=TIMEOUT)
            self.assertEqual(executor.returncode, 0, errors)
        self.assertEqual((summary["requestId"], summary["result"]["text"]), ("42", SUMMARY))
        self.assertEqual((denial["requestId"], denial["error"]["code"]), ("43", "unsupported_capability"))

    def test_requester_waits_for_valid_matching_response(self):
        with socket.socket() as listener:
            listener.bind((HOST, 0))
            listener.listen(1)
            listener.settimeout(TIMEOUT)
            with node("requester", "--port", str(listener.getsockname()[1])) as requester:
                conn, _ = listener.accept()
                with conn, conn.makefile("rb") as stream:
                    conn.settimeout(TIMEOUT)
                    query = json.loads(stream.readline())
                    self.assertEqual(query["type"], "capabilities.request")
                    caps = {"type": "capabilities.response", "requestId": query["requestId"],
                            "capabilities": ["summarize"]}
                    conn.sendall(packet(caps))
                    task = json.loads(stream.readline())
                    self.assertEqual(task["input"]["text"], PASSAGE)
                    self.assertEqual(task["capability"], "summarize")
                    reply = {"type": "task.response", "requestId": task["requestId"],
                             "status": "succeeded", "result": {"text": SUMMARY}}
                    invalid = [dict(caps, requestId=task["requestId"]),
                               dict(reply, requestId=query["requestId"]),
                               dict(reply, result={}), dict(reply, error={})]
                    conn.sendall(b"".join(map(packet, invalid)) + packet(reply))
                    translation = json.loads(stream.readline())
                    self.assertEqual(translation["capability"], "translate")
                    self.assertEqual(len({r["requestId"] for r in (query, task, translation)}), 3)
                    conn.sendall(packet({"type": "task.response", "requestId": translation["requestId"],
                                         "status": "rejected", "error": {"code": "unsupported_capability"}}))
                output, errors = requester.communicate(timeout=TIMEOUT)
                self.assertEqual(requester.returncode, 0, errors)
                self.assertEqual(json.loads(output.splitlines()[1]), reply)


    def test_requester_rejects_invalid_profile_without_consuming_request(self):
        fixtures = json.loads(
            (Path(__file__).parent / "fixtures/json-profile.json").read_text(encoding="utf-8")
        )
        names = {"duplicate-known-key", "duplicate-nested-decoded-key", "unpaired-surrogate",
                 "noncharacter-name", "noncharacter-value", "binary64-overflow"}
        cases = []
        for case in fixtures:
            if case["name"] not in names:
                continue
            wire = case["wire_json"].replace('"capabilities.request"', '"capabilities.response"')
            prefix, separator, tail = wire.partition('"requestId":"')
            self.assertTrue(separator)
            _, closing, fields = tail.partition('"')
            self.assertTrue(closing)
            wire = prefix + separator + "q-01" + closing + fields
            wire = wire[:-1] + ',"capabilities":["summarize","invalid-marker"]}'
            cases.append((case["name"], wire.encode("utf-8") + b"\n"))
        self.assertEqual({name for name, _ in cases}, names)
        cases.append(("invalid-utf8", b'{"type":"capabilities.response","requestId":"q-01",'
                      b'"capabilities":["summarize","invalid-marker"],"extra":"\xff"}\n'))
        good = {"type": "capabilities.response", "requestId": "q-01",
                "capabilities": ["summarize"], "extra": {"tag": "한국어🙂", "fraction": 0.1}}
        for name, malformed in cases:
            for valid_follows in (True, False):
                with self.subTest(case=name, valid_follows=valid_follows):
                    with socket.socket() as listener:
                        listener.bind((HOST, 0))
                        listener.listen(1)
                        listener.settimeout(TIMEOUT)
                        with node("requester", "--port", str(listener.getsockname()[1])) as requester:
                            with listener.accept()[0] as conn, conn.makefile("rb") as stream:
                                conn.settimeout(TIMEOUT)
                                self.assertEqual(json.loads(stream.readline())["requestId"], "q-01")
                                conn.sendall(malformed)
                                if valid_follows:
                                    conn.sendall(packet(good))
                                    for status, payload in [
                                        ("succeeded", {"result": {"text": SUMMARY}}),
                                        ("rejected", {"error": {"code": "unsupported_capability"}}),
                                    ]:
                                        request = json.loads(stream.readline())
                                        conn.sendall(packet({
                                            "type": "task.response",
                                            "requestId": request["requestId"],
                                            "status": status,
                                            **payload,
                                        }))
                                else:
                                    conn.shutdown(socket.SHUT_WR)
                                    # No further request may follow an invalid reply.
                                    self.assertEqual(stream.readline(), b"")
                            output, errors = requester.communicate(timeout=TIMEOUT)
                    if valid_follows:
                        self.assertEqual(requester.returncode, 0, errors)
                        self.assertEqual(len(output.splitlines()), 3)
                        self.assertEqual(json.loads(output.splitlines()[0]), good)
                    else:
                        self.assertNotEqual(requester.returncode, 0)
                        self.assertEqual(output, "")
                        self.assertIn("q-01 unresolved", errors)


if __name__ == "__main__":
    unittest.main()
