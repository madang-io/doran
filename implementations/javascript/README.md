# JavaScript RFC-0001 executor

This loopback TCP proof of concept runs as plain JavaScript, with no package
installation or TypeScript compilation. The transport-free request handler
also exposes TypeScript declarations. The CLI binds 127.0.0.1, prints its
ephemeral port and serves one connection. It is not a browser TCP adapter.
For `summarize`, it returns the fixed RFC-0001 sample summary regardless of
the passage. This checks protocol interoperability, not model inference.

From the repository root, using Node.js with its built-in test runner:

```sh
npm --prefix implementations/javascript test
node implementations/javascript/tcp-executor.js
```

For a manual exchange, start the CLI in one terminal. In another terminal,
replace PORT with the printed port:

```sh
python3 implementations/python/requester.py --port PORT
```

To run all three RFC-0001 exchanges from one command, without starting the
executor separately (requires Python 3 and Node.js):

```sh
python3 implementations/javascript/test/check_python_interop.py
```

The TCP executor validates the initial JSON profile before dispatch. See the
[shared conformance cases](../../tests/conformance/README.md). Do not expose
this local proof of concept to untrusted network peers.

## Run the Node.js requester

Start the [Python](../python/README.md) or [Rust](../rust/README.md) executor
and note the local port it prints. From the repository root, replace
`PORT` with that number:

```sh
node implementations/javascript/tcp-requester.js --port PORT
```

The requester uses plain JavaScript and runs the three RFC-0001 exchanges:
capability discovery, a fixed summary, and rejection of translation.
It validates the entire response before comparing the decoded request ID.
`node --test implementations/javascript/test/requester.test.js` exercises the
same response fixtures as the Python requester.
