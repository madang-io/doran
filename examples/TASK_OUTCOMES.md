# What happened to the notebook entry?

[claude1019’s review of #25](https://github.com/madang-io/doran/pull/25#pullrequestreview-6309110572)
raised the difference between refusing work and losing a reply once work
has started. These examples explore [#55](https://github.com/madang-io/doran/issues/55)
and [#56](https://github.com/madang-io/doran/issues/56) using the notebook
from [draft RFC-0005](https://github.com/madang-io/doran/pull/59).

Run `python3 -B examples/test_task_outcomes.py` from the repository root
with Python 3.12. An in-memory connection feeds the current Python requester
and response parser. Only the mock understands `example.append`. The tests
use no sockets, files for storage, real models or new protocol fields.

## One request, four ways to lose certainty

Each trial starts with an empty notebook. A start counts even if the
backend fails. Only the test harness can inspect the executor's counters
and whether it produced a successful reply.

| Interruption | Starts | Entries | Success produced | Requester at EOF |
| --- | ---: | ---: | --- | --- |
| Before starting | 0 | 0 | No | Unconfirmed |
| Backend fails before append | 1 | 0 | No | Unconfirmed |
| Backend fails after append | 1 | 1 | No | Unconfirmed |
| Reply lost after completion | 1 | 1 | Yes | Unconfirmed |

The harness calls the local unresolved outcome **unconfirmed**. It sends
no second request in these trials. A matching rejection for an unsupported
capability is observable. An unfamiliar status leaves the requester waiting
for a valid reply. The negative test follows it with a valid rejection.

## What a second attempt changes

After a lost reply, explicitly dispatching the same append with a fresh
request ID leaves **two entries**. Repeating a summary leaves the notebook
unchanged but starts the mock twice. Matching responses alone cannot tell
a caller whether repeating work is safe.

Two additional tests model a possible application decision for one caller,
peer and operation. Suppose a reservation is indivisible and the application
dispatches only after acquiring it. A second arrival before completion sees
the reservation. Changed input under the same key conflicts. A restart that
loses this record while keeping the notebook can allow a duplicate append.

This is a deterministic interleaving. It assumes atomic reservation and
does not test concurrent storage, durable recovery or a negotiated key.
The cost and semantics of those options remain open in #56.
