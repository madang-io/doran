"""Serve one loopback task using a fake summarizer, not a model."""

import argparse
import json
from pathlib import Path
import socket
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "implementations" / "python"))
from executor import respond
from transport import receive_messages, send_message


class ModelError(Exception):
    """The fake backend failed after it was invoked."""


def log(event, request_id):
    print(json.dumps({"event": event, "requestId": request_id}), file=sys.stderr, flush=True)


def fake_summary(text, request_id, mode, delay_ms, wait_for_release):
    log("model_called", request_id)
    if mode == "error":
        raise ModelError("injected error")
    if mode == "delay":
        if wait_for_release:
            # Test harness releases the fake only after the requester has exited.
            if sys.stdin.readline().strip() != "release":
                raise ModelError("test gate closed")
        else:
            time.sleep(delay_ms / 1000)
    return f"Mock: {text.splitlines()[0][:80] if text else ''}"


def serve(connection, summarize):
    for request in receive_messages(connection):
        response = respond(request)  # Reuse RFC validation and the existing unsupported reply.
        if response is None:
            continue
        if response["type"] == "capabilities.response":
            send_message(connection, response)
            continue

        request_id = response["requestId"]
        if response["status"] == "succeeded":
            try:
                summary = summarize(request["input"]["text"], request_id)
            except ModelError:
                log("model_error", request_id)
                return  # Closing this one-task connection is not a new wire error.
            response["result"] = {"text": summary}

        log("reply_attempted", request_id)
        try:
            send_message(connection, response)
        except OSError:
            log("reply_not_delivered", request_id)
        return


def serve_once(summarize):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        print(listener.getsockname()[1], flush=True)
        connection, _ = listener.accept()
    with connection:
        serve(connection, summarize)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("success", "error", "delay"), default="success")
    parser.add_argument("--delay-ms", type=int, default=1500)
    parser.add_argument("--wait-for-release", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 0 <= args.delay_ms <= 60000:
        parser.error("--delay-ms must be between 0 and 60000")
    if args.wait_for_release and args.mode != "delay":
        parser.error("--wait-for-release requires --mode delay")
    serve_once(lambda text, request_id: fake_summary(
        text, request_id, args.mode, args.delay_ms, args.wait_for_release
    ))


if __name__ == "__main__":
    main()
