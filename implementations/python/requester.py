"""Run the three RFC-0001 exchanges on one loopback connection."""

import argparse
import json
import socket
import sys

from transport import receive_messages, send_message


PASSAGE = "회의는 금요일이다. 안건은 도란의 첫 통신 규칙이다."


def valid_response(response, request):
    if response.get("requestId") != request["requestId"]:
        return False
    if request["type"] == "capabilities.request":
        capabilities = response.get("capabilities")
        return (response.get("type") == "capabilities.response"
                and isinstance(capabilities, list)
                and all(isinstance(value, str) for value in capabilities))

    if response.get("type") != "task.response":
        return False
    if response.get("status") == "rejected":
        error = response.get("error")
        return ("result" not in response and isinstance(error, dict)
                and isinstance(error.get("code"), str)
                and isinstance(error.get("message", ""), str))
    result = response.get("result")
    return (response.get("status") == "succeeded" and "error" not in response
            and isinstance(result, dict)
            and (request["capability"] != "summarize" or isinstance(result.get("text"), str)))


def exchange(connection, replies, request):
    send_message(connection, request)
    for reply in replies:
        if valid_response(reply, request):
            return reply
        print("Unmatched or malformed reply ignored", file=sys.stderr)
    raise ValueError(f"Connection closed with request {request['requestId']} unresolved")


def run(connection):
    request_id = "q-01"
    replies = receive_messages(connection, scope=lambda: request_id)
    capabilities = exchange(connection, replies, {"type": "capabilities.request", "requestId": request_id})
    if "summarize" not in capabilities["capabilities"]:
        raise ValueError("Peer did not advertise summarize")
    yield capabilities

    request_id = "t-01"
    summary = exchange(connection, replies, {
        "type": "task.request", "requestId": request_id,
        "capability": "summarize", "input": {"text": PASSAGE},
    })
    if summary["status"] == "rejected":
        raise ValueError(f"Summary rejected: {summary['error']['code']}")
    yield summary

    request_id = "t-02"
    translation = exchange(connection, replies, {
        "type": "task.request", "requestId": request_id,
        "capability": "translate", "input": {"text": PASSAGE, "targetLanguage": "en"},
    })
    if translation["status"] != "rejected":
        raise ValueError("Expected translation to be rejected")
    if translation["error"]["code"] != "unsupported_capability":
        raise ValueError(f"Unexpected translation rejection: {translation['error']['code']}")
    yield translation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True, help="executor's loopback TCP port")
    args = parser.parse_args()
    try:
        with socket.create_connection(("127.0.0.1", args.port), timeout=5) as connection:
            for outcome in run(connection):
                print(json.dumps(outcome, ensure_ascii=False), flush=True)
    except (OSError, ValueError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
