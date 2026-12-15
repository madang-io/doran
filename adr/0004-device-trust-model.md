# ADR-0004 — Trust between devices

**Status** — Proposed · [DORAN #28](https://github.com/madang-io/doran/issues/28)

## Context

A requester (A) wants to delegate a task to an executor (B) on the same local network. A needs to know who will receive the input. B needs to decide whether that peer may run the task and receive the result. Discovering a capability says what B can do. It grants no permission.

The [RFC-0001 local test](../rfcs/0001-protocol-foundation.md#5-trust-and-data-boundaries) assumes permission for a sample passage on loopback. This proposal covers the first exchange between devices. It leaves that test unchanged.

## Proposed decision

1. **Verify both peers and protect the exchange.** Each device verifies the expected peer and associates that identity with the protected connection. Require confidentiality and integrity for task inputs and results. If either check fails, stop before sending the input or starting work. A known address or a shared LAN is insufficient evidence of identity.
2. **Check permission at each decision point.** Before sending input, A checks whether it may share that input with B. Before starting work, B checks whether the verified A currently has permission to invoke the requested capability. Before returning the result, B checks whether it may disclose that result to A. If a required permission is missing, unknown or revoked, the corresponding action must not proceed. A new connection requires fresh peer verification.
3. **Keep gateway identity and sensor provenance separate.** When a verified gateway relays a reading from an unauthenticated sensor, the requester treats it as gateway-reported. A task requiring independent sensor verification cannot use that reading without separate evidence tied to the sensor and the reading. A field in a capability description or result cannot establish that evidence on its own.

## Proposed acceptance checks

Use two LAN devices, a synthetic passage and an executor that counts task starts. For each case, check the action directly. A missing reply alone cannot show whether work began.

| Case | Expected observation |
| --- | --- |
| Both peers verified, exchange protected, all three permissions granted | A sends the sample, B starts once and A receives the result. |
| A cannot verify B, lacks permission to share the input, or cannot establish protection | A sends no task input. |
| B receives a request from an unknown peer, a peer without access to that capability, or a peer whose access was revoked before the request | B starts no work in each case. Repeat the revocation case on an existing connection. |
| B may run the task but loses permission to return the result | B withholds the result. Check the start counter and the absence of result data separately. |

If A stops waiting without a valid outcome, it cannot infer whether B started. [The task outcome draft](https://github.com/madang-io/doran/pull/59) calls this local observation *unconfirmed*. A new attempt still needs a separate decision about repeatability. Recheck current permission before disclosing a stored result, even to the same verified peer.

For a separate provenance check, compare two equally fresh, valid readings with the same value. Under a policy requiring verified sensor origin, only the reading with independent evidence qualifies. This check can use synthetic readings.

## Consequences and open questions

A constrained node can participate through a gateway if the requester accepts gateway-reported data. A deployment must be able to withdraw trust in a fixed-function peer even when its firmware cannot be updated.

Credential provisioning, revocation delivery, transport selection, evidence formats and peer-facing failure messages remain open. [Capability descriptions](https://github.com/madang-io/doran/issues/26) can describe a reading's origin and quality. The requester still decides whether the available evidence satisfies its policy.
