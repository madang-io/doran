# Desktop message benchmark

Run from the repository root with Python 3.12. The script uses the standard
library and DORAN's Python implementation. It opens no sockets.

```sh
python3 -B tests/conformance/benchmark_messages.py --iterations 100 --repeats 5 > /tmp/doran-messages.csv
python3 -B -m unittest discover -s tests/conformance -p test_benchmark_messages.py
```

## Cases

- Sixteen discovery queries combine 1,024, 2,048, 4,096 and 8,192 bytes with
  depths 1, 8, 16 and 32. The outer object counts as level 1. Ignored fields
  contain nested arrays and ASCII padding to hold the size fixed.
- Eight discovery responses pair 1, 5, 10 and 20 names with and without
  synthetic inline text input and result descriptions. Each pair uses the
  same names. This isolates the cost of repeating one shape inspired by
  [#40](https://github.com/madang-io/doran/pull/40). It omits negotiation
  fields and does not exercise the proposed extension's semantics.

## Reading the CSV

`line_bytes` counts compact UTF-8 bytes excluding LF. It is the space needed
for the encoded payload in a contiguous byte buffer, before any delimiter,
allocator slack or decoded objects.

`decode_us` is the median batch time per message after one warm-up. It covers
UTF-8 decoding, JSON parsing and the Python JSON profile checks. The reciprocal
is `messages_s`. Timing excludes generation, framing, network I/O and task
dispatch. Run on an idle machine and compare on the same interpreter.

`receiver_peak_bytes` is a separate single-pass tracemalloc peak for
`receive_messages` including framing, validation and the returned message.
The source supplies prebuilt chunks of up to 256 bytes with LF at the end
of the stream. Source storage is excluded. The script checks that the
framed message equals the directly decoded input. Run without external
tracemalloc instrumentation. This measures traced Python allocations only.
It cannot predict process RSS, firmware static RAM or peak stack usage.

## Example run

CPython 3.12.12, macOS arm64, 100 iterations per batch, five batches.
Times and peaks vary across runs. CI checks the generated inputs and report
format without enforcing performance targets.

| Case | Depth | Bytes before LF | Decode (µs) | Messages/s | Traced peak (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Query | 32 | 1,024 | 71.77 | 13,933 | 6,702 |
| Query | 32 | 2,048 | 134.16 | 7,454 | 9,774 |
| Query | 32 | 4,096 | 267.69 | 3,736 | 16,045 |
| Query | 32 | 8,192 | 534.70 | 1,870 | 28,557 |
| 10 names | 2 | 195 | 14.71 | 67,989 | 3,720 |
| 10 descriptions | 6 | 2,312 | 177.41 | 5,637 | 13,343 |
| 20 names | 2 | 325 | 23.08 | 43,333 | 4,559 |
| 20 descriptions | 6 | 4,532 | 335.64 | 2,979 | 34,717 |

For the discussion in [#31](https://github.com/madang-io/doran/issues/31),
the 10-description case exceeds 2,048 bytes and the 20-description case
exceeds 4,096. Both sizes are proposals. These examples neither impose a
limit nor establish typical workloads. Measure the target's static RAM
and peak stack use with both buffer sizes before deciding on an MCU budget.
