# RFC-0005 — Task outcomes and retries

**Status** — Draft for [#55](https://github.com/madang-io/doran/issues/55) and [#56](https://github.com/madang-io/doran/issues/56) · **Created** 2026-12-13

## 1. Decision requested

A requester (A) asks an executor (B) to append one entry to a fictional notebook. B appends the entry, then loses the connection before A sees the reply. From A's perspective this looks exactly like a disconnect before B started. Trying another executor could add a second entry.

This draft proposes two defaults for review.

1. When A stops waiting without a valid matching outcome, record **unconfirmed** locally. Keep a known backend failure local to B under the current exchange.
2. Once any part of a task may have been sent, do not automatically repeat it, including on a new connection or through another peer.

These are proposals for the questions in [RFC-0001 §7.2](../rfcs/0001-protocol-foundation.md#72-questions-for-later-reviews). This draft adds no wire fields, statuses, error codes or required storage. The notebook is a thought experiment. The baseline executor still supports only `summarize`.

## 2. What each peer knows

The [messaging specification §§1–3](../spec/messaging.md) defines matching and the two valid task statuses. A checks the connection, outstanding ID, response kind, JSON profile and response fields. An invalid or unrelated response leaves the request pending. A later valid response can still complete it. A local deadline ends waiting only when the requester abandons the attempt.

| Event | B's observation | Wire behavior | A's observation or test expectation |
| --- | --- | --- | --- |
| Missing required input object | No execution | Skip the malformed request | Pending until a valid match or abandonment |
| Well-formed request for unsupported work | No execution | Reject with `unsupported_capability` | Rejected if the reply arrives and matches |
| Backend stops before an effect | B knows the call failed before it changed anything | Proposed local example closes without a reply | Unconfirmed at EOF |
| Backend fails after an effect | B knows work started and may know what changed | Same close without a reply | Also unconfirmed at EOF |
| Permission to return a result is revoked after execution | Work may already have changed state | B withholds the result under [the trust proposal](https://github.com/madang-io/doran/pull/38) | Unconfirmed if A stops waiting without a valid outcome |
| Work succeeds and the reply arrives | Completed | Valid matching `succeeded` and result | Succeeded |
| Work succeeds but the reply is lost | Completed | No valid reply reaches A | Unconfirmed when A stops waiting |
| An older A receives an unfamiliar status | Cannot be inferred from that status | A skips the malformed response | Remains pending until a valid match or abandonment |

Neither a timeout nor a disconnect establishes cancellation. A failure report by itself would also leave the extent of any side effects uncertain. Keep diagnostic details such as input, stack traces, credentials and backend output local. Avoid retaining them unless necessary.

### Example traces

These direct requests assume a known-compatible baseline and permission for the exchange. With an unfamiliar peer, complete [the proposed startup exchange](https://github.com/madang-io/doran/pull/39) first. Each JSON line below is a separate message. The first two are a request and its matching reply on one connection.

```jsonl
{"type":"task.request","requestId":"t-11","capability":"summarize","input":{"text":"The library opens on Friday."}}
{"type":"task.response","requestId":"t-11","status":"succeeded","result":{"text":"Friday opening"}}
```

Repeat the trace in a fresh test with only the request. Close B's connection either before the backend starts or after the backend completes. A should produce the same local outcome in both tests. Inspect a mock execution counter on B to distinguish zero starts from one. A sends no second task.

For an explicit refusal, send the following pair on a fresh connection.

```jsonl
{"type":"task.request","requestId":"t-12","capability":"translate","input":{}}
{"type":"task.response","requestId":"t-12","status":"rejected","error":{"code":"unsupported_capability"}}
```

A recognizes the rejection without an explanatory message. Preserve any unfamiliar code in a valid rejection. Only draw conclusions about execution from codes whose semantics are defined. As a negative test, replace the status with `failed` and send the original rejection afterwards. A must ignore the first line of response and accept the second.

## 3. Decide whether another attempt is safe

A `requestId` correlates one request and its response. Use a fresh ID for each request on the connection. An ID alone provides no durable evidence of execution across attempts. Ignoring a duplicate response ([#41](https://github.com/madang-io/doran/issues/41)) cannot prevent duplicate work.

Under [the TCP limits proposal](https://github.com/madang-io/doran/pull/42), a request stays pending while A waits for a valid match. If A abandons it, close that connection before another attempt. A task withheld before submission is unsent. Once any bytes may have been submitted, an abandoned attempt is unconfirmed. These are local observations. No extra status travels on the wire.

Count starts of the task backend, including a start that later fails. The bounds below assume one original attempt, one dispatch per received task and no hidden retries by the transport, executor or backend. They exclude other callers.

| Situation | Proposed action by A | Maximum starts under those assumptions |
| --- | --- | --- |
| A can prove that zero task bytes were submitted | May make one authorized attempt within the original budget | 1 across both attempts |
| Partial write, ambiguous write error, timeout or lost reply | Stop and expose uncertainty. Do not fail over automatically | 1 if A stops |
| Matching unsupported rejection | Stop. Do not repeat unchanged work on that peer | 0 |
| Matching success | Return the result and ignore late duplicates | 1 |
| Repeatable summary with explicit permission for one additional attempt after uncertainty | Recheck permission and budget, use a fresh ID and accept possible duplicate cost | 2 |
| Unconfirmed notebook append | Reconcile the notebook first. Stop if reconciliation is unavailable | 1 if A stops, up to 2 if an operator repeats it blindly |

An absent acknowledgement does not prove that zero bytes were submitted. Even a repeatable summary can cost money or return different text. Any exception needs an explicit application policy specifying permitted peers, repeatability, a finite attempt count, backoff and a total deadline covering all attempts. Count time spent writing and reconnecting against that total, including a stalled partial write. Reconnecting does not reset the budget. For example, with two attempts allowed and 100 ms of backoff, stop if only 80 ms remain. Recheck permission to transfer the input to each destination. B checks permission to execute and return the result.

## 4. Options for later negotiation

**Reporting failure.** Keeping failure local works with current peers but gives A little information. A new rejection code would be readable by current peers yet could be mistaken for a refusal before work began. A negotiated terminal status could distinguish execution failure but would need explicit semantics for partial effects. Older peers ignore an unknown status. Any future report should use a minimal machine-readable reason and optional safe text. See [#37](https://github.com/madang-io/doran/issues/37) for negotiation.

**Preventing duplicate effects.** Start with application reconciliation for irreversible work. An optional durable operation key would require explicit agreement from both peers. Sending an unknown field to a baseline executor gives no protection because it can ignore that field. The following cases describe an alternative for discussion only.

| Test for a future key mechanism | Required behavior to claim protection | Execution bound |
| --- | --- | --- |
| Two simultaneous attempts with the same scope, key and input | Atomically reserve before execution. The other attempt waits or observes the existing operation | At most 1 start during the reservation |
| Same key with different input | Detect the conflict and refuse the changed input | 0 additional starts |
| Reply lost after an append | Recover the recorded result after rechecking permission, correlated to the new request | 0 additional starts if the effect and outcome were committed together |
| Crash between effect and recording, expiry, eviction, restart without records or switch to an independent peer | Treat prior execution as unknown. Reconcile or stop | No cross-attempt bound from the key alone |

Scope a key to an authenticated caller, executor authority and capability. Define input equivalence, authorization changes, retention limits and how to recognize lost history before relying on a key. A result cache alone cannot make an external effect atomic with the record. Avoid promising exactly-once execution.

## 5. Questions for reviewers

- For [#55](https://github.com/madang-io/doran/issues/55), is local failure plus an unconfirmed outcome sufficient for the next experiment? Which facts could an executor safely report after a partial effect?
- For [#56](https://github.com/madang-io/doran/issues/56), should the application alone authorize repeats? Which capability would justify a negotiated operation key and a durable record?
- Can the [mock delegation example](../examples/mock-delegation/README.md) and the [multi-peer experiment](https://github.com/madang-io/doran/pull/58) reproduce the two lost-reply traces with a counter and no automatic failover? Keep any timeout values separate from the [limits discussion](https://github.com/madang-io/doran/issues/31).

Record decisions after review. The current RFC-0001 discovery, successful summary and unsupported translation remain unchanged.
