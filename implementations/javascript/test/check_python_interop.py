"""Run the actual Python requester against the Node.js loopback executor."""

import argparse
import json
import queue
import subprocess
import sys
import threading
from pathlib import Path


def read_port(stream, lines):
    lines.put(stream.readline())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="node", help="Node.js executable")
    args = parser.parse_args()
    executor = Path(__file__).resolve().parents[1]
    requester = executor.parent / "python" / "requester.py"
    with subprocess.Popen(
        [args.node, str(executor / "tcp-executor.js")],
        stdout=subprocess.PIPE,
        text=True,
        encoding="ascii",
    ) as child:
        lines = queue.Queue(maxsize=1)
        reader = threading.Thread(target=read_port, args=(child.stdout, lines), daemon=True)
        reader.start()
        try:
            try:
                port = int(lines.get(timeout=5))
            except (ValueError, queue.Empty) as exc:
                raise RuntimeError("Node.js executor did not announce its port") from exc
            if not 1 <= port <= 65535:
                raise RuntimeError(f"invalid port: {port}")
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(requester), "--port", str(port)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            if result.returncode:
                raise RuntimeError(result.stderr.strip() or "Python requester failed")
            replies = [json.loads(line) for line in result.stdout.splitlines()]
            if [reply.get("requestId") for reply in replies] != ["q-01", "t-01", "t-02"]:
                raise AssertionError("expected exactly the three RFC-0001 replies, in order")
            if child.wait(timeout=5) != 0:
                raise RuntimeError("Node.js executor did not exit cleanly")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)
            reader.join(timeout=5)
    print("Python requester -> Node.js executor: q-01, t-01, t-02 passed")


if __name__ == "__main__":
    main()
