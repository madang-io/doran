"""Check the benchmark inputs and report format without imposing speed thresholds."""

import contextlib
import csv
import io
import json
import sys
import unittest
from unittest.mock import patch

import benchmark_messages as bench


def depth(value):
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return 1 + max(map(depth, value), default=0)
    return 0


class BenchmarkTests(unittest.TestCase):
    def test_matrix_and_receiver(self):
        rows = list(bench.cases())
        self.assertEqual(len(rows), 24)
        sizes = set()
        for name, levels, count, line in rows:
            with self.subTest(case=name, depth=levels, count=count, size=len(line)):
                message = json.loads(line)
                self.assertEqual(depth(message), levels)
                self.assertNotIn(b"\n", line)
                self.assertEqual(list(bench.receive_messages(bench.Chunks(line))), [message])
                if name == "query":
                    sizes.add((len(line), levels))
                else:
                    self.assertEqual(len(message["capabilities"]), count)
                    self.assertEqual("capabilityDescriptions" in message, name == "inline")
                    if name == "inline":
                        self.assertEqual(list(message["capabilityDescriptions"]), message["capabilities"])
        self.assertEqual(sizes, {(s, d) for s in (1024, 2048, 4096, 8192) for d in (1, 8, 16, 32)})

    def test_discovery_pairs(self):
        for count in (1, 5, 10, 20):
            plain = bench.discovery(count, False)
            inline = json.loads(bench.discovery(count, True))
            del inline["capabilityDescriptions"]
            self.assertEqual(json.loads(plain), inline)

    def test_csv(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["benchmark_messages", "--iterations", "1", "--repeats", "1"]):
            with contextlib.redirect_stdout(output):
                bench.main()
        rows = list(csv.DictReader(io.StringIO(output.getvalue())))
        self.assertEqual(len(rows), 24)
        for row in rows:
            self.assertGreater(int(row["receiver_peak_bytes"]), 0)
            self.assertGreater(float(row["decode_us"]), 0)
            self.assertGreater(int(row["messages_s"]), 0)


if __name__ == "__main__":
    unittest.main()
