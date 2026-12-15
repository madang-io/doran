# Choose one of three mock peers

Run from the repository root with Python 3.12. Only the standard library and the
repository's Python requester and transport are used.

```sh
python3 -B examples/multi_node.py
python3 -B examples/test_multi_node.py
```

Each run of `experiment` pairs the requester with a fixed list of mock workers
in the same process. Each pair uses a fresh TCP connection on `127.0.0.1` and
an ephemeral port. The listener closes immediately after pairing. The requester
queries each worker with `q-01` on its own connection, then sends `t-01` to
the first worker in configuration order that both advertises the exact name
and has permission to receive the sample. Other workers see only the query.

| Requested capability | Selected peer | Expected outcome |
| --- | --- | --- |
| `summarize` | A | Fixed summary |
| `translate` | B | Fixed French translation |
| `analyze` | C | Word count of 5 |
| `archive` | None | `no_eligible_peer` without sending input |

The tests inspect the requests each peer received. They also exercise a denied
peer, an exact-case mismatch, two eligible peers, a lost reply and socket
cleanup. If a selected peer closes without a matching reply, execution may
already have happened. The requester reports `unconfirmed` and stops. A failure
during discovery aborts the experiment. The five-second socket timeout applies
per operation.

The only input is a fixed sentence about a library. No model or external API
is involved. The permission flag is a local assumption for this sample.
There is no device authentication, network scan or automatic retry. The mock
translation and analysis results, selection order and local output labels
do not change the DORAN message specification. These standalone tests run
separately from protocol conformance.
