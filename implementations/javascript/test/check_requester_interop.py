"""Use the actual Node.js requester with an independent executor."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "conformance"))
from check_json_profile import wait_for_port


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="node")
    parser.add_argument("--executor", required=True, nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.executor:
        parser.error("--executor requires a command")
    requester = ROOT / "implementations" / "javascript" / "tcp-requester.js"
    with subprocess.Popen(args.executor, stdout=subprocess.PIPE) as child:
        try:
            port = wait_for_port(child.stdout)
            run = subprocess.run(
                [args.node, str(requester), "--port", str(port)],
                capture_output=True, text=True, encoding="utf-8", timeout=15, check=True,
            )
            capability, summary, rejection = [json.loads(line) for line in run.stdout.splitlines()]
            assert capability["requestId"] == "q-01" and "summarize" in capability["capabilities"]
            assert summary["requestId"] == "t-01" and summary["status"] == "succeeded"
            assert summary["result"]["text"] == "금요일 회의에서 도란의 첫 통신 규칙을 논의한다."
            assert rejection["requestId"] == "t-02" and rejection["status"] == "rejected"
            assert rejection["error"]["code"] == "unsupported_capability"
            if child.wait(timeout=5):
                raise RuntimeError("executor exited with a nonzero status")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)
    print("Node.js requester: q-01, t-01, t-02 passed")


if __name__ == "__main__":
    main()
