# Rust requester and executor

This is DORAN's second implementation. It provides the requester (A) and executor (B) for the RFC-0001 local exchange and was written from [`spec/messaging.md`](../../spec/messaging.md) and [RFC-0001](../../rfcs/0001-protocol-foundation.md), separately from the Python reference implementation. Running the Python requester against it is the interoperability check in RFC-0001 section 6.

## Run the exchange

Build and start the executor from the repository root with Rust 1.75 or later. It prints its assigned port once it is listening on IPv4 loopback, serves one connection, and exits when the requester closes it.

```sh
cargo run --manifest-path implementations/rust/Cargo.toml --bin executor
```

In a second terminal, replace PORT with that number.

```sh
python3 implementations/python/requester.py --port PORT
```

The requester prints the three outcomes in order: `summarize` in the capability list, the fixed Korean summary for `t-01`, and a rejection of `t-02` with code `unsupported_capability`. It exits with status 0 when all three are present.

To run the Rust requester instead, start a fresh executor (Rust, Python or Node.js) and use its printed port.

```sh
cargo run --locked --manifest-path implementations/rust/Cargo.toml --bin requester -- --port PORT
```

The requester uses IPv4 loopback and a five-second timeout for each connect, read or write. This is a local example with one outstanding request. It has no automatic retries or overall deadline. A closed stream with a pending request is an error.

## Run the tests

The integration tests need Python 3 and Node.js on PATH. CI uses Python 3.12 and Node.js 24. Use `cargo test --lib` with the same manifest for Rust-only unit tests.

```sh
cargo test --manifest-path implementations/rust/Cargo.toml
```

| Test | What it checks |
| --- | --- |
| `requester` unit tests | Shared requester fixtures, byte splits and replies read before their request |
| `tests/requester.rs` | Runs the Rust requester against Rust, Python and Node.js executors |
| `framing` unit tests | Two messages in one read, a line split inside a UTF-8 character, one byte at a time, and bytes without a final LF |
| `executor` unit tests | The three RFC examples, rejection before inspecting `input`, skipped malformed requests (missing or `null` fields, wrong types, non-object lines, invalid UTF-8), unknown extra fields and exact `requestId` echo |
| `python_requester_reaches_all_three_outcomes` | Runs `implementations/python/requester.py` against the Rust executor over loopback TCP. Needs `python3` on the path |
| `answers_split_and_coalesced_lines_and_skips_malformed_ones` | Sends malformed, coalesced and split lines over a real socket and checks which requests get replies |

## Layout

| Path | Contents |
| --- | --- |
| `src/requester.rs` | The three exchanges over a readable and writable stream |
| `src/bin/requester.rs` | The TCP requester process |
| `src/framing.rs` | LF-delimited framing on bytes, without I/O |
| `src/executor.rs` | Request validation in the order of `spec/messaging.md` section 2, and the RFC-0001 `summarize` capability with the fixed summary |
| `src/bin/executor.rs` | The TCP executor process |
| `tests/interop.rs` | End-to-end tests over loopback TCP |

Framing and message handling do no I/O, so the same code can later run behind other transports, such as a serial link on a microcontroller. Follow the [microcontroller Rust core proposal (#32)](https://github.com/madang-io/doran/issues/32) and the [interoperability limits proposal (#31)](https://github.com/madang-io/doran/issues/31) for this work.
