# Task delegation over loopback TCP

Use the existing JSON messages to try a successful task, a backend error, a late
reply, and an unsupported capability before connecting a real model. This
standalone experiment uses loopback only. The mock mode calls no model.

The [Mock delegation workflow](../../.github/workflows/mock-delegation.yml)
runs the command below on pull requests into and pushes to `develop` or
`main` that change this example, the Python implementation it imports, or
the workflow itself. It tests the adapter against a local HTTP stub and
needs no model, credentials or external API.
The protocol conformance workflow remains separate.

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

## Optional: replace the fake with a local model

Start a compatible local chat-completion server with a model already available
on your machine, bound to `127.0.0.1`. For example, with
[llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
and a local [Qwen2.5-0.5B-Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF):

```sh
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 8080 --alias doran-local
```

Start the Doran executor from the repository root:

```sh
python3 -B examples/mock-delegation/local_model_executor.py --model doran-local
```

Run the unchanged requester with the Doran port printed by the executor:

```sh
node examples/mock-delegation/requester.mjs --port PORT --wait-ms 12000 \
  --text "On Friday, the Cedar library donated 42 books to the local school. The books were delivered in the morning."
```

Restart the Doran executor and try a different passage, for example: “On Tuesday,
the Maple clinic received 17 new thermometers. Staff will use them during next
month's workshops.” Check that the replies carry the original request ID and
summaries grounded in their respective passages. A completed exchange does not
guarantee summary accuracy.

Stop the model server and repeat the Doran exchange to exercise backend failure.
The executor logs a model error and closes; the requester records an unconfirmed
outcome, not an unsupported-capability rejection. A requester deadline is
separate from the backend's local socket I/O timeout. The deadline does not
cancel inference or trigger a retry. The mock's gated late-reply test remains
the deterministic way to check that behavior without a model.

The model server interface is an example detail, not part of Doran. The tests
use only synthetic inputs and responses.
