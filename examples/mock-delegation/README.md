# Mock delegation over loopback TCP

Use the existing JSON messages to try a successful task, a backend error, a late
reply, and an unsupported capability before connecting a real model. This
standalone experiment does not change Doran's specification, existing examples,
or CI. It calls no model and does not leave the local machine.

Run the end-to-end checks from the repository root with Node.js 24 and Python 3.12:

```sh
python3 -B examples/mock-delegation/test_exchange.py
```

To try it manually, start the one-task executor in one terminal:

```sh
python3 -B examples/mock-delegation/fake_executor.py --mode success
```

In a second terminal, use the port it prints:

```sh
node examples/mock-delegation/requester.mjs --port PORT --wait-ms 1000
```

Restart the executor for each attempt. Use `--mode error` to fail immediately,
`--mode delay` (1,500 ms by default) to finish after the example deadline, or
`--capability translate` on the requester to receive an explicit rejection.

A matching result received in time is success. A known model failure is logged
only at the executor, which closes the connection in this one-task example. A
closed connection without a matching result and a local deadline both leave the
outcome unconfirmed; neither proves cancellation. The requester doesn't retry.
The wait budget is a local monotonic deadline for this one attempt, including
connection setup. Malformed or nonmatching replies do not renew it. A valid
unsupported-capability rejection is distinct from failure and does not call the
backend. The JSON outcome printed by the requester is local output, not a new
Doran wire message. The requester exits with status 1 when unconfirmed; an
explicit peer rejection is a completed exchange.
