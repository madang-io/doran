"""Serve one RFC-0001 session, then exit."""

import argparse
import socket
import sys

from transport import receive_messages, send_message


SUMMARY = "금요일 회의에서 도란의 첫 통신 규칙을 논의한다."


def respond(request):
    request_id = request.get("requestId")
    if not isinstance(request_id, str) or not request_id:
        return None
    if request.get("type") == "capabilities.request":
        return {"type": "capabilities.response", "requestId": request_id,
                "capabilities": ["summarize"]}
    if request.get("type") != "task.request":
        return None

    capability = request.get("capability")
    task_input = request.get("input")
    if not isinstance(capability, str) or not isinstance(task_input, dict):
        return None
    response = {"type": "task.response", "requestId": request_id}
    if capability != "summarize":
        return {**response, "status": "rejected", "error": {"code": "unsupported_capability"}}
    if isinstance(task_input.get("text"), str):
        return {**response, "status": "succeeded", "result": {"text": SUMMARY}}
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0, help="loopback TCP port (default: ephemeral)")
    args = parser.parse_args()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", args.port))
        listener.listen(1)
        print(listener.getsockname()[1], flush=True)
        connection, _ = listener.accept()
    with connection:
        for request in receive_messages(connection):
            response = respond(request)
            if response is None:
                print("Malformed request ignored", file=sys.stderr)
            else:
                send_message(connection, response)


if __name__ == "__main__":
    main()
