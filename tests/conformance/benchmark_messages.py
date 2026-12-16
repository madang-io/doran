"""Measure the Python receiver on synthetic DORAN messages. See BENCHMARKS.md."""

import argparse
import csv
import json
from pathlib import Path
import statistics
import sys
import timeit
import tracemalloc

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "implementations" / "python"))
from transport import _decode_message, receive_messages


def encode(message):
    return json.dumps(message, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def query(size, depth):
    """Use ignored fields to vary depth without changing the request semantics."""
    value = 0
    for _ in range(depth - 1):
        value = [value]
    message = {"type": "capabilities.request", "requestId": "q", "extra": value, "pad": ""}
    remaining = size - len(encode(message))
    if remaining < 0 or depth < 1:
        raise ValueError("Invalid query size or depth")
    message["pad"] = "x" * remaining
    return encode(message)


def discovery(count, inline):
    names = [f"example.{n:02d}" for n in range(count)]
    message = {"type": "capabilities.response", "requestId": "q", "capabilities": names}
    if inline:
        fields = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}
        description = {"profile": "fields/1", "input": fields, "result": fields}
        message["capabilityDescriptions"] = {name: description for name in names}
    return encode(message)


def cases():
    for size in (1024, 2048, 4096, 8192):
        for depth in (1, 8, 16, 32):
            yield "query", depth, 0, query(size, depth)
    for count in (1, 5, 10, 20):
        for inline in (False, True):
            yield ("inline" if inline else "names"), (6 if inline else 2), count, discovery(count, inline)


class Chunks:
    """Feed the real framer without a network or a live model."""

    def __init__(self, line):
        wire = line + b"\n"
        self.parts = iter(wire[i:i + 256] for i in range(0, len(wire), 256))

    def recv(self, size):
        return next(self.parts, b"")


def receiver_peak(line):
    if tracemalloc.is_tracing():
        raise RuntimeError('Run without an external tracemalloc session')
    source = Chunks(line)
    tracemalloc.start()
    try:
        messages = list(receive_messages(source))
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    if messages != [_decode_message(line)]:
        raise ValueError("Framed and directly decoded messages differ")
    return peak


def measure(line, iterations, repeats):
    _decode_message(line)  # Reject invalid cases before timing and warm up the decoder.
    samples = timeit.repeat(lambda: _decode_message(line), number=iterations, repeat=repeats)
    seconds = statistics.median(samples) / iterations
    return round(seconds * 1e6, 2), round(1 / seconds), receiver_peak(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if min(args.iterations, args.repeats) < 1:
        parser.error("iterations and repeats must be positive")
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["case", "depth", "capabilities", "line_bytes", "decode_us", "messages_s", "receiver_peak_bytes"])
    for name, depth, count, line in cases():
        out.writerow([name, depth, count, len(line), *measure(line, args.iterations, args.repeats)])


if __name__ == "__main__":
    main()
