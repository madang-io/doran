# RFC-0004 — Interoperability limits for the TCP exchange

**Status** — Draft for [DORAN #31](https://github.com/madang-io/doran/issues/31) · **Created** 2026-12-13

## 1. Decisions for review

A requester (A) and an executor (B) need to agree on which messages fit, when they can send the next request and what a local timeout means. This proposal covers the existing [LF-delimited TCP binding](https://github.com/madang-io/doran/blob/72200131df1a80592b941ca992163e99aecdc562/adr/0002-tcp-local-test.md) in both directions.

| Question | Rule | Status |
| --- | --- | --- |
| How deep can a message be? | At most 32 nested objects or arrays, counting the root as 1. | Adopted in [#33](https://github.com/madang-io/doran/pull/33). |
| How large can one message be? | Up to 4,096 bytes before LF. Skip a longer line through its LF. | Proposed |
| How many requests can A have outstanding on this connection? | One, including discovery. | Proposed |
| How long must A wait? | A chooses a local deadline. Abandoning an unresolved request ends the connection. | Proposed |

A message within both limits must still pass all [JSON and message checks](https://github.com/madang-io/doran/blob/72200131df1a80592b941ca992163e99aecdc562/spec/messaging.md). A receiver must not reject an otherwise valid in-budget message for its size or depth. Brackets inside strings add no depth. A violation in an unknown field still counts.

## 2. Count the bytes on the wire

Count every byte from the start of the line up to but excluding the terminating LF (`0x0A`). Count UTF-8 bytes before decoding, including whitespace, any CR before LF and all bytes of an escape. For example, the two ASCII bytes of `\n` inside a string count as two. Never normalize or reserialize before counting.

**Sender.** Check the encoded size before writing. Do not truncate or split a message into several lines. If a request cannot fit, report that locally and send nothing. If B cannot produce a valid in-budget reply, even after omitting optional data, close the connection. A must leave the outcome unresolved. This can happen even for a valid request if echoing a long ID leaves too little space for the result. This draft adds no error code.

**Receiver.** Keep at most 4,096 bytes of unfinished line data. The next byte may be LF. If it is another byte, discard the accumulated line and ignore bytes through the next LF without accumulating the rest. Resume immediately after that LF, even in the same read. EOF before LF never completes a message. A local resource or time limit may instead terminate the connection.

B must not execute or reply to an oversized request. An oversized response cannot complete A's request. A may still receive a valid matching response before its deadline.

### First exchange under a preconfigured limit

This draft proposes applying the line budget from the first discovery message when both peers already use the same bounded TCP binding. [RFC-0002](https://github.com/madang-io/doran/pull/39) proposes returning both startup fields in response to a versioned query. B may omit optional capability descriptions to fit. It must never strip the version and extension fields to produce a plain reply.

For example, use 4,000 ASCII `q` characters as the ID, core versions `1.4.0` and `1.2.3`, empty extension maps and a single advertised capability, `summarize`. In compact UTF-8 the query takes 4,084 bytes and the reply takes 4,114 bytes before LF. With the proposed 4,096-byte budget, B closes the connection. A plain reply would take 4,076 bytes but would misrepresent the exchange. A has no basis to send a task to this unfamiliar peer.

### Boundary example

Start with this 56-byte line before LF.

```json
{"type":"capabilities.request","requestId":"q","pad":""}
```

With 4,040 ASCII `x` characters inside `pad`, B processes the 4,096-byte request normally. For an executor offering only summarization the expected reply is below.

```json
{"type":"capabilities.response","requestId":"q","capabilities":["summarize"]}
```

With 4,041 such characters, B skips the entire 4,097-byte line. Follow it with the original short query using a fresh ID `r`. B replies only to `r`. Run the two boundary cases on separate connections. The second case deliberately injects invalid traffic to check recovery.

## 3. One outstanding request

A sends the next query or task only after the previous one has a valid matching response. A valid rejection completes a task. A malformed, oversized or unmatched response leaves it pending. A uses a fresh ID for each request and matches both ID and response kind. A does not pipeline a task behind discovery.

For [#41](https://github.com/madang-io/doran/issues/41), assess a response against the request outstanding when its first bytes were read by the requester. A line already buffered, even in part, cannot satisfy a request sent later. If a read contains an unmatched line followed by a valid reply to the current request, keep the valid reply. This rule concerns observed reads. It makes no assumption about bytes still in the network or socket.

The one-request rule constrains A. B continues to process complete inbound lines in order. A TCP read boundary cannot establish whether the sender waited for a previous reply.

## 4. Local deadlines and incomplete work

A chooses its waiting policy locally. No timeout value travels on the wire. A response deadline starts once the request has been written. Partial, invalid or unrelated traffic does not extend it. Bound the write itself separately or include it in an overall deadline. If an application permits another attempt, the overall deadline also covers reconnecting and backoff. B may apply a separate idle or incomplete-line timeout.

The request stays pending while A waits for a valid match. When A abandons an outstanding request, close the connection before issuing another one. If any task bytes may have been sent and waiting ends without a valid outcome, record the attempt as unconfirmed locally. A task blocked before any bytes were submitted remains unsent. [RFC-0005](https://github.com/madang-io/doran/pull/59) compares these cases. Closing the connection implies neither cancellation nor permission to retry. A new connection starts without pending requests or cached extension support, as described in [ADR-0003](https://github.com/madang-io/doran/blob/72200131df1a80592b941ca992163e99aecdc562/adr/0003-core-extension-compatibility.md).

## 5. Evidence and trade-offs

At [7220013](https://github.com/madang-io/doran/blob/72200131df1a80592b941ca992163e99aecdc562/tests/conformance/fixtures), the longest of 28 executor input lines in the two JSON profile fixture files is 264 bytes. The longest of 31 complete `wire_replies` lines in 17 requester cases is 165 bytes. These fixtures include invalid examples. They do not establish real workload sizes.

The full discovery reply in [RFC-0003, PR #40](https://github.com/madang-io/doran/pull/40) takes 1,461 bytes in compact UTF-8. A 2,048-byte limit would leave 587 bytes. A 4,096-byte limit leaves 2,635 bytes for additional descriptions or larger inputs in comparable messages. A single outstanding request avoids a queue of pending calls but serializes work. Neither rule establishes total RAM usage or limits the cost of parsing a complete message.

**Compatibility impact.** Adopting this proposal would exclude some previously valid large messages and restrict pipelining. Existing peers cannot assume these limits from an address or a capability name. Peers must agree on the bounded binding before using it for discovery. Existing connections keep their current rules. The subsequent version check determines which tasks the peers may exchange. The version assignment and any future larger-message or concurrency extension remain open.

## 6. Checks before adoption

| Check | Expected observation |
| --- | --- |
| 4,095, 4,096 and 4,097 bytes, including a multibyte character split between reads | Only the last line exceeds the size limit. |
| 4,096 bytes followed by LF in the next read, or EOF instead | LF completes the message. EOF does not. |
| Oversized line, its LF and a valid next line in one read | Skip the first line and process the second exactly once. |
| Oversized response followed by a valid response for the same outstanding ID | Only the valid response completes the request. |
| Depth 32 and 33 under the byte limit | Apply the existing depth rule independently. |
| Discovery reply followed by a future task reply in one read, including the split-line variant | Wait for a reply that starts after the task is sent. |
| Unrelated traffic until a local deadline expires | No second request on that connection and no automatic retry. |

Before adoption, run shared boundary cases against independent implementations. For [#32](https://github.com/madang-io/doran/issues/32), measure static RAM and peak stack use on a constrained target. Can the smallest intended peer handle 4,096 bytes, or should the baseline be 2,048? Does any current use case require multiple outstanding requests?
