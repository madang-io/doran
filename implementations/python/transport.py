"""LF-delimited UTF-8 JSON over a connected TCP socket."""

import json
import sys


def send_message(connection, message):
    line = json.dumps(message, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    connection.sendall(line.encode("utf-8") + b"\n")


def _invalid_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def receive_messages(connection):
    pending = bytearray()
    while True:
        chunk = connection.recv(8192)
        if not chunk:
            if pending:
                print("Incomplete final line ignored", file=sys.stderr)
            return

        *lines, tail = chunk.split(b"\n")
        for line in lines:
            pending.extend(line)
            try:
                message = json.loads(pending.decode("utf-8"), parse_constant=_invalid_constant)
            except (ValueError, RecursionError):
                message = None
            pending.clear()
            if isinstance(message, dict):
                yield message
            else:
                print("Invalid JSON message ignored", file=sys.stderr)
        pending.extend(tail)
