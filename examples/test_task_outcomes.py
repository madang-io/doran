"""Synthetic failures and duplicate effects for the discussion in #55 and #56."""

from contextlib import redirect_stderr
from dataclasses import dataclass, field
import io
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "implementations/python"))
from executor import respond
from requester import exchange
from transport import receive_messages


TEXT = "The library opens on Friday."


@dataclass
class Notebook:
    entries: list[str] = field(default_factory=list)
    starts: int = 0
    requests: list[str] = field(default_factory=list)

    def handle(self, request, fault):
        self.requests.append(request["requestId"])
        if fault == "before-start":
            return None
        if request["capability"] != "example.append":
            reply = respond(request)
            if reply and reply["status"] == "succeeded":
                self.starts += 1
            return reply

        self.starts += 1
        if fault == "before-effect":
            return None
        self.entries.append(request["input"]["text"])
        if fault == "after-effect":
            return None
        return {"type": "task.response", "requestId": request["requestId"],
                "status": "succeeded", "result": {"position": len(self.entries)}}


class OneAttempt:
    """An in-memory connection. A completed reply can disappear before recv."""

    def __init__(self, book, fault):
        self.book = book
        self.fault = fault
        self.wire = io.BytesIO()
        self.completed = False
        self.at_eof = False

    def sendall(self, line):
        reply = self.book.handle(json.loads(line), self.fault)
        if reply is None:
            return
        self.completed = reply["status"] == "succeeded"
        if self.fault == "lost-reply":
            return
        if self.fault == "unknown-status":
            self.wire.write(json.dumps({**reply, "status": "failed"}).encode() + b"\n")
        self.wire.write(json.dumps(reply).encode() + b"\n")
        self.wire.seek(0)

    def recv(self, size):
        chunk = self.wire.read(size)
        self.at_eof = not chunk
        return chunk


def attempt(book, rid, fault=None, capability="example.append"):
    request = {"type": "task.request", "requestId": rid, "capability": capability,
               "input": {"text": TEXT}}
    if fault == "missing-input":
        del request["input"]
    connection = OneAttempt(book, fault)
    try:
        reply = exchange(connection, receive_messages(connection), request)
    except ValueError:
        # The current requester raises ValueError at EOF without a matching reply.
        if not connection.at_eof:
            raise
        return "unconfirmed", connection.completed
    return reply["status"], connection.completed


class OutcomeTests(unittest.TestCase):
    def test_one_dispatch_and_four_indistinguishable_disconnects(self):
        for fault, starts, effects, completed in (
            ("before-start", 0, 0, False),
            ("before-effect", 1, 0, False),
            ("after-effect", 1, 1, False),
            ("lost-reply", 1, 1, True),
        ):
            with self.subTest(fault=fault):
                book = Notebook()
                self.assertEqual(attempt(book, "t1", fault), ("unconfirmed", completed))
                self.assertEqual(book.requests, ["t1"])
                self.assertEqual((book.starts, len(book.entries)), (starts, effects))

    def test_success(self):
        book = Notebook()
        self.assertEqual(attempt(book, "t1"), ("succeeded", True))
        self.assertEqual((book.starts, len(book.entries)), (1, 1))

    def test_skipped_request_and_explicit_refusal(self):
        book = Notebook()
        self.assertEqual(attempt(book, "t1", "missing-input", "summarize"), ("unconfirmed", False))
        self.assertEqual(attempt(book, "t2", capability="translate"), ("rejected", False))
        self.assertEqual(book.starts, 0)

    def test_old_requester_waits_for_the_valid_rejection(self):
        book = Notebook()
        with redirect_stderr(io.StringIO()):
            self.assertEqual(attempt(book, "t1", "unknown-status", "translate"), ("rejected", False))
        self.assertEqual(book.starts, 0)

    def test_deliberate_second_append_with_fresh_id(self):
        book = Notebook()
        self.assertEqual(attempt(book, "t1", "lost-reply"), ("unconfirmed", True))
        self.assertEqual(len(book.entries), 1)
        # An explicit counterexample to blindly repeating unconfirmed work.
        self.assertEqual(attempt(book, "t2"), ("succeeded", True))
        self.assertEqual(book.requests, ["t1", "t2"])
        self.assertEqual(book.starts, 2)
        self.assertEqual(len(book.entries), 2)
        self.assertEqual(book.entries[0], book.entries[1])

    def test_explicit_repeat_of_a_summary_still_costs_two_starts(self):
        book = Notebook()
        self.assertEqual(attempt(book, "t1", "lost-reply", "summarize"), ("unconfirmed", True))
        self.assertEqual(attempt(book, "t2", capability="summarize"), ("succeeded", True))
        self.assertEqual((book.starts, book.entries), (2, []))


def reserve(records, key, text):
    """Model one indivisible local step for a single caller, peer and operation."""
    if key in records:
        return "already-seen" if records[key] == text else "conflict"
    records[key] = text
    return "reserved"


class ReservationExamples(unittest.TestCase):
    def test_second_arrival_before_first_finishes(self):
        records = {}
        book = Notebook()
        text = TEXT
        self.assertEqual(reserve(records, "op1", text), "reserved")
        # The second arrival sees the first reservation before its effect.
        self.assertEqual(reserve(records, "op1", text), "already-seen")
        self.assertEqual(reserve(records, "op1", "Different entry"), "conflict")
        self.assertEqual(book.starts, 0)
        self.assertEqual(attempt(book, "t1", "lost-reply"), ("unconfirmed", True))
        self.assertEqual(reserve(records, "op1", text), "already-seen")
        self.assertEqual((book.starts, book.entries), (1, [text]))

    def test_restart_can_lose_the_reservation_but_keep_the_effect(self):
        book = Notebook()
        text = TEXT
        records = {}
        self.assertEqual(reserve(records, "op1", text), "reserved")
        attempt(book, "t1", "lost-reply")
        records.clear()  # Model a restart that loses the in-memory record.
        self.assertEqual(reserve(records, "op1", text), "reserved")
        attempt(book, "t2")
        self.assertEqual(book.entries, [text, text])


if __name__ == "__main__":
    unittest.main(verbosity=2)
