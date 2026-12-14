"""LF-delimited UTF-8 JSON over a connected TCP socket."""

import json
import math
import sys

# Objects and arrays may nest this deep, counting the message object as 1.
MAX_DEPTH = 32


def send_message(connection, message):
    line = json.dumps(message, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    connection.sendall(line.encode("utf-8") + b"\n")


def _invalid_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def _finite_number(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("Number exceeds finite binary64 range")
    return value


def _finite_integer(text):
    _finite_number(text)
    return int(text)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON member name")
        result[key] = value
    return result


def _check_value(value, depth=0):
    """Reject invalid code points and nesting deeper than MAX_DEPTH."""
    if isinstance(value, str):
        for point in map(ord, value):
            if (0xD800 <= point <= 0xDFFF or 0xFDD0 <= point <= 0xFDEF
                    or (point & 0xFFFF) >= 0xFFFE):
                raise ValueError("Invalid I-JSON code point")
    elif isinstance(value, (dict, list)):
        depth += 1
        if depth > MAX_DEPTH:
            raise ValueError("JSON nesting exceeds the maximum depth")
        if isinstance(value, dict):
            for key, item in value.items():
                _check_value(key, depth)
                _check_value(item, depth)
        else:
            for item in value:
                _check_value(item, depth)


def _decode_message(line):
    value = json.loads(
        line.decode("utf-8"),
        parse_constant=_invalid_constant,
        parse_float=_finite_number,
        parse_int=_finite_integer,
        object_pairs_hook=_unique_object,
    )
    _check_value(value)
    return value


def receive_messages(connection, *, scope=lambda: None):
    """Keep each line in the scope that was active when its first bytes were read."""
    pending = bytearray()
    line_scope = None
    while True:
        chunk = connection.recv(8192)
        if not chunk:
            if pending:
                print("Incomplete final line ignored", file=sys.stderr)
            return

        # The caller can advance to another request while this generator is paused.
        read_scope = scope()
        if not pending:
            line_scope = read_scope
        *lines, tail = chunk.split(b"\n")
        for line in lines:
            started_in = line_scope
            line_scope = read_scope
            if started_in != scope():
                pending.clear()
                continue
            pending.extend(line)
            try:
                message = _decode_message(pending)
            except (ValueError, RecursionError):
                message = None
            pending.clear()
            if isinstance(message, dict):
                yield message
            else:
                print("Invalid JSON message ignored", file=sys.stderr)
        pending.extend(tail)
