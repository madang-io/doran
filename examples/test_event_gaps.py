"""Offline comparison for #12. Counters are local to each synthetic subscription."""

from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Notice:
    subscription: str
    sequence: int
    value: str


@dataclass
class Publisher:
    subscription: str
    count_observations: bool
    sequence: int = 0

    def window(self, changes):
        """One send slot per window. Keep only the last observed value."""
        if not changes:
            return None
        self.sequence += len(changes) if self.count_observations else 1
        return Notice(self.subscription, self.sequence, changes[-1])


@dataclass
class Subscriber:
    subscription: str
    last: int = 0
    current: str | None = None

    def receive(self, notice):
        """Return skipped sequence numbers, or None for an ignored notification."""
        if notice.subscription != self.subscription or notice.sequence <= self.last:
            return None
        skipped = notice.sequence - self.last - 1
        self.last = notice.sequence
        self.current = notice.value
        return skipped


class RateLimitTests(unittest.TestCase):
    def test_one_slot_for_three_changes(self):
        for changes in (["low", "medium", "high"], ["warning", "critical", "clear"]):
            for observations, expected in ((False, (2, 0)), (True, (4, 2))):
                with self.subTest(changes=changes, count_observations=observations):
                    source = Publisher("s1", observations)
                    sink = Subscriber("s1")
                    self.assertEqual(sink.receive(source.window(["normal"])), 0)
                    notice = source.window(changes)
                    self.assertEqual((notice.sequence, sink.receive(notice)), expected)
                    self.assertEqual(sink.current, changes[-1])

    def test_a_gap_cannot_identify_a_missed_alarm(self):
        def observed(changes):
            source = Publisher("s1", True)
            return source.window(["normal"]), source.window(changes)

        self.assertEqual(observed(["warning", "critical", "clear"]),
                         observed(["warning", "elevated", "clear"]))

    def test_dropped_and_suppressed_can_look_identical(self):
        source = Publisher("s1", True)
        source.window(["warning", "critical"])
        after_loss = source.window(["clear"])
        after_limit = Publisher("s1", True).window(["warning", "critical", "clear"])
        self.assertEqual(after_loss, after_limit)
        # We can infer the leading gap only because the experiment starts at 1.
        self.assertEqual(Subscriber("s1").receive(after_loss), 2)

    def test_silence_cannot_reveal_the_last_loss(self):
        source = Publisher("s1", False)
        sink = Subscriber("s1")
        sink.receive(source.window(["normal"]))
        source.window(["critical"])  # Never delivered.
        self.assertIsNone(source.window([]))
        self.assertEqual((sink.last, sink.current), (1, "normal"))
        self.assertEqual(sink.receive(source.window(["clear"])), 1)

    def test_duplicate_or_late_notice_does_not_roll_back_state(self):
        source = Publisher("s1", True)
        sink = Subscriber("s1")
        older = source.window(["warning"])
        newer = source.window(["clear"])
        self.assertEqual(sink.receive(newer), 1)
        for notice in (older, newer):
            self.assertIsNone(sink.receive(notice))
        self.assertEqual((sink.last, sink.current), (2, "clear"))

    def test_new_subscription_has_its_own_sequence(self):
        old = Publisher("s1", True)
        late = old.window(["warning", "critical"])
        sink = Subscriber("s2")
        self.assertIsNone(sink.receive(late))
        self.assertIsNone(sink.current)
        state = Publisher("s2", True).window(["clear"])
        self.assertEqual(sink.receive(state), 0)
        self.assertEqual((sink.last, sink.current), (1, "clear"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
