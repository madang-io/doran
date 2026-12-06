# ADR-0001 — Message rules and transport for the first local test

**Status** — Accepted · **Date** 2026-12-06

On 2026-12-07, [ADR-0002](0002-tcp-local-test.md) superseded the WebSocket binding in decision 6. Decisions 1–5, the fixed summary, and the three acceptance outcomes still apply.

## Context

Two implementers need to agree on which request a response completes, where to read a summary, and how to recognize an unsupported task. RFC-0001 exercises these questions on one machine with one requester (A), one executor (B), and a Korean sample passage. [RFC decision log](../rfcs/0001-protocol-foundation.md#73-review-decision-log) · [Messaging specification](../spec/messaging.md)

## Decisions and rationale

1. **Assign permissions to the node taking the action.** A knows which input it intends to send and to whom. B controls execution and the return of the result. A checks input transfer, and B checks execution and result transfer. Advertising summarization alone cannot grant access to a document. The local test assumes all three permissions for the sample, so the same exchange works if B changes its model or an edge node takes A's role.
2. **Match responses by ID and kind on one connection.** Two request kinds and their two response kinds distinguish capability queries from tasks. String IDs correlate individual exchanges without giving prefixes such as `t-` any protocol meaning. A uses each ID only once on the connection. Otherwise a late duplicate could match a newer request of the same kind. Checking the expected kind also prevents a capability response from completing a summary task with the same ID.
3. **Check the task envelope, then support, then the capability's input.** B needs a valid task request with a string ID, a capability name, and an input object before it can return a correlated rejection. Once those fields are valid, it can reject an unsupported capability immediately. This lets a summarization-only node reject translation consistently even if it has never heard of `targetLanguage`. The nonempty sample exercises summarization while leaving empty-input behavior and translation syntax for later design.
4. **Give each task outcome one payload.** A successful summary carries `result.text`. A rejection carries `error.code` and may include `error.message`. Mutually exclusive payloads keep a contradictory reply from being read as success by one implementation and rejection by another. A machine-readable code keeps the decision stable when the display language changes.
5. **Preserve what can be interpreted.** Ignoring extra fields on valid messages lets a peer add optional information. An unfamiliar code still conveys a rejection through its status, so A preserves the code. A ignores unmatched replies and leaves malformed replies unresolved because neither establishes an outcome for the request. B skips malformed requests without running them. Local diagnostics suffice for this test, including when a missing ID makes a peer-facing error difficult to correlate.
6. **Use JSON over WebSocket on loopback.** Use one UTF-8 JSON object per WebSocket text message on a single connection between independently implemented processes. WebSocket supplies message boundaries, and JSON lets each implementer work directly from the RFC examples, including the Korean text. A fixed summary makes all three acceptance outcomes repeatable without relying on model output.

## Consequences

The local test can demonstrate capability selection, receipt of a correlated summary, and recognition of an unsupported translation request. Its result applies to this binding and the sample's assumed permissions. A later transport can reuse the message meanings. The AI prototype will need evidence of peer authentication, protected data exchange, and model execution. Protocol version negotiation, retries, and peer-facing error handling remain open. [Acceptance criteria](../rfcs/0001-protocol-foundation.md#6-interoperability-acceptance-criteria) · [Deferred questions](../rfcs/0001-protocol-foundation.md#72-questions-for-later-reviews)
