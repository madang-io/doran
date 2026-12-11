"""Run JSON profile edge cases for executors and the Python requester.

Executor: pass --executor followed by the executor command.
Python requester: pass --python-requester-dir implementations/python.
Execute this suite manually; it is not part of default CI.
"""
import argparse
import importlib
import json
import socket
import subprocess
import sys
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from check_json_profile import CONTROL, CONTROL_ID, wait_for_port

FIXTURES = Path(__file__).parent / "fixtures/json-profile-followup.json"
CONTROL_REPLY = {
    "type": "capabilities.response", "requestId": CONTROL_ID,
    "capabilities": ["summarize"],
}


def executor_outcome(command, case):
    with subprocess.Popen(command, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as child:
        try:
            port = wait_for_port(child.stdout)
            with socket.create_connection(("127.0.0.1", port), timeout=5) as conn:
                conn.sendall((case["wire_json"] + "\n" + CONTROL + "\n").encode("utf-8"))
                conn.shutdown(socket.SHUT_WR)
                with conn.makefile("rb") as replies:
                    received = [json.loads(line.decode("utf-8")) for line in replies]
            if child.wait(timeout=5):
                raise RuntimeError("executor exited with a nonzero status")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)
    expected = case["expected_response"]
    expected_messages = [CONTROL_REPLY] if expected is None else [expected, CONTROL_REPLY]
    return len(received) == len(expected_messages) and all(
        response_matches(message, want) for message, want in zip(received, expected_messages)
    )


def executor_results(command, cases):
    for case in cases:
        try:
            yield case["name"], executor_outcome(command, case)
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
            print(f"{case['name']}: {error}", file=sys.stderr)
            yield case["name"], False


def response_matches(message, want):
    if not isinstance(message, dict):
        return False
    if "error" in want:
        error = message.get("error")
        if (not isinstance(error, dict) or "result" in message
                or error.get("code") != want["error"]["code"]
                or not isinstance(error.get("message", ""), str)):
            return False
        return all(message.get(key) == value for key, value in want.items() if key != "error")
    capabilities = message.get("capabilities")
    return (message.get("type") == want["type"]
            and message.get("requestId") == want["requestId"]
            and isinstance(capabilities, list)
            and all(isinstance(value, str) for value in capabilities)
            and all(value in capabilities for value in want["capabilities"]))


def python_requester_results(directory):
    sys.path.insert(0, str(directory.resolve()))
    requester = importlib.import_module("requester")
    fixtures = FIXTURES.with_name("requester-responses.json")
    for case in json.loads(fixtures.read_text(encoding="utf-8")):
        request = case["request"]
        wire = "".join(line + "\n" for line in case["wire_replies"]) + case.get("partial_tail", "")
        a, b = socket.socketpair()
        with a, b, redirect_stderr(StringIO()):
            a.settimeout(5)
            b.sendall(wire.encode("utf-8"))
            b.shutdown(socket.SHUT_WR)
            try:
                if request["type"] == "capabilities.request":
                    reply = next(requester.run(a))
                else:
                    reply = requester.exchange(a, requester.receive_messages(a), request)
            except ValueError as exc:
                expected_error = ("Peer did not advertise summarize" if request["type"] == "capabilities.request"
                                  else f"Connection closed with request {request['requestId']} unresolved")
                yield case["name"], case["expected"] is None and str(exc) == expected_error
                continue
        expected = case["expected"]
        yield case["name"], (expected is not None and reply["requestId"] == request["requestId"]
                             and all(reply.get(key) == value for key, value in expected.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--executor", nargs=argparse.REMAINDER)
    mode.add_argument("--python-requester-dir", type=Path)
    args = parser.parse_args()
    if args.python_requester_dir:
        results = python_requester_results(args.python_requester_dir)
    elif args.executor:
        cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
        results = executor_results(args.executor, cases)
    else:
        parser.error("--executor requires an executor command")
    passed = total = 0
    for name, ok in results:
        total += 1
        passed += ok
        print(("PASS" if ok else "MISMATCH") + " " + name)
    print(f"{passed}/{total} passed")
    return int(passed != total)


if __name__ == "__main__":
    raise SystemExit(main())
