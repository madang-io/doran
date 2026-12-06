# Python TCP PoC

Run the executor from the repository root with Python 3.9 or later. It prints its assigned port once it is listening on IPv4 loopback.

```sh
python3 implementations/python/executor.py
```

In a second terminal, replace PORT with that number.

```sh
python3 implementations/python/requester.py --port PORT
```

The requester prints three validated JSON replies in order: the advertised summarization capability, the fixed Korean summary, and a rejection with code `unsupported_capability`. It exits with status 1 if an expected outcome is missing. The executor serves one connection and exits at EOF. The sample assumes permission for the RFC passage, local execution and return of the fixed summary. [RFC-0001](../../rfcs/0001-protocol-foundation.md)

Run the standard-library tests from the repository root. They start single-session processes on ephemeral loopback ports and check framing with controlled read sizes.

```sh
python3 -B -m unittest discover -s tests/conformance -v
```
