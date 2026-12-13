"""Deterministic requester checks using a scripted connection, without a listener."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "implementations" / "python"))
from requester import run


def packet(request_id, **fields):
    kind = "capabilities.response" if request_id.startswith("q") else "task.response"
    reply = dict(type=kind, requestId=request_id, **fields)
    return json.dumps(reply, ensure_ascii=False).encode() + b"\n"


CAPS = packet("q-01", capabilities=["summarize"])
EARLY = packet("t-01", status="succeeded", result={"text": "early"})
ACTUAL = packet("t-01", status="succeeded", result={"text": "actual"})
REJECT = packet("t-02", status="rejected", error={"code": "unsupported_capability"})


class RequestTimingTests(unittest.TestCase):
    def session(self, *chunks):
        conn = Mock()
        reads = iter(chunks)
        def read(_):
            expected_sent, data = next(reads)
            self.assertEqual(conn.sendall.call_count, expected_sent)
            return data
        conn.recv.side_effect = read
        return list(run(conn))

    def test_no_later_reply(self):
        with self.assertRaisesRegex(ValueError, "t-01 unresolved"):
            self.session((1, CAPS + EARLY), (2, b""), (3, b""))

    def test_later_reply(self):
        replies = self.session((1, CAPS + EARLY), (2, ACTUAL), (3, REJECT))
        self.assertEqual(replies[1]["result"]["text"], "actual")

    def test_split_early_line(self):
        replies = self.session((1, CAPS + EARLY[:-1]), (2, b"\n" + ACTUAL), (3, REJECT))
        self.assertEqual(replies[1]["result"]["text"], "actual")

    def test_keep_matching_reply_in_same_read(self):
        replies = self.session((1, EARLY + CAPS), (2, CAPS + ACTUAL[:7]), (2, ACTUAL[7:]), (3, REJECT))
        self.assertEqual(replies[1]["result"]["text"], "actual")


if __name__ == "__main__":
    unittest.main()
