# What survives a one-notification limit?

[The Case 101 discussion in #12](https://github.com/madang-io/doran/issues/12#issuecomment-7645379025)
suggests increasing IDs per subscription and an initial state update.
This experiment asks when to assign the ID. Both options use the same
rate limit and keep the last change. Neither adds a message to DORAN.

Run `python3 -B examples/test_event_gaps.py` with Python 3.12 from the
repository root. The tests use lists of fictional changes and no sockets.

## One slot for three changes

Assume a dedicated subscription for each stream, ordered delivery, an
initial state numbered 1 and consecutive integers without wraparound.
The test uses a local counter to model `eventId`. An opaque ID or a
merely increasing counter would not support this arithmetic.

| Changes in one window | Count notifications after limiting | Count observations before limiting |
| --- | --- | --- |
| State goes low → medium → high | 2, high, no visible gap | 4, high, two numbers skipped |
| Alarm goes warning → critical → clear | 2, clear, no visible gap | 4, clear, two numbers skipped |

If the consumer needs only the latest state, counting notifications makes
a quiet stream easy to interpret. For alarms, counting observations can
flag an incomplete history. Even then, replacing critical with elevated
produces the same two delivered notifications. The subscriber cannot
recover the missing values or tell suppression from delivery loss.

## Limits of the signal

A jump becomes visible only when a later notification arrives. Inferring
a leading gap also requires a known starting number. A duplicate or late
notification cannot restore the missed history in this example. After a
disconnect, a new subscription starts its own sequence and ignores the
old subscription. A fresh state leaves the disconnected interval unknown.

This comparison leaves one question for the proposal. Would an alarm
consumer be able to act on a gap alone, or would it need the missed
transition itself? Replay and acknowledgement remain open.
