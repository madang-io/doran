"""Run the draft DORAN JSON-profile fixtures against a single-session TCP executor.

From the repository root, pass the executor command after the fixture path:
    python3 tests/conformance/check_json_profile.py tests/conformance/fixtures/json-profile.json python3 implementations/python/executor.py
    python3 tests/conformance/check_json_profile.py tests/conformance/fixtures/json-profile.json path/to/rust/executor
    python3 tests/conformance/check_json_profile.py tests/conformance/fixtures/json-profile.json node path/to/executor.js

Each case is followed by a distinct valid control request in the same connection.
Malformed input must yield no reply; the control must still get a valid reply.
An exact requestId value is checked after JSON decoding, not at the byte level.
"""
import argparse
import json
import selectors
import socket
import subprocess
from pathlib import Path

CONTROL_ID = "profile-test-control"
CONTROL = json.dumps({"type": "capabilities.request", "requestId": CONTROL_ID})


def probe(command, case):
    with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                if not selector.select(timeout=5):
                    raise RuntimeError("executor did not print its listening port")
                port = int(proc.stdout.readline())
            with socket.create_connection(("127.0.0.1", port), timeout=5) as conn:
                payload = (case["wire_json"] + "\n" + CONTROL + "\n").encode("utf-8")
                conn.sendall(payload)
                conn.shutdown(socket.SHUT_WR)
                with conn.makefile("rb") as replies:
                    messages = [json.loads(line) for line in replies]
            if proc.wait(timeout=5):
                raise RuntimeError("executor exited with a nonzero status")
        finally:
            if proc.poll() is None:
                proc.kill()
    expected = case["expected_request_id"]
    expected_ids = [CONTROL_ID] if expected is None else [expected, CONTROL_ID]
    return [
        (msg["type"], msg["requestId"], "summarize" in msg.get("capabilities", ()))
        for msg in messages
    ] == [("capabilities.response", rid, True) for rid in expected_ids]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("executor", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.executor:
        parser.error("an executor command is required")
    cases = json.loads(args.fixtures.read_text(encoding="utf-8"))
    mismatches = 0
    for case in cases:
        ok = probe(args.executor, case)
        print(("PASS" if ok else "MISMATCH") + " " + case["name"])
        mismatches += not ok
    print(f"{len(cases) - mismatches}/{len(cases)} matched the draft")
    return int(mismatches != 0)


if __name__ == "__main__":
    raise SystemExit(main())

