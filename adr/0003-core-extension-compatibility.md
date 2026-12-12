# Doran core and extension compatibility

Status: Proposed · Doran #27

## Core version

Use `a.b.c`. For stable versions, `a` changes when peers can no longer exchange and interpret baseline messages under the same core rules. Within a stable major version, `b` is for backward-compatible additions and `c` is for fixes or clarifications that do not change the wire contract. Core compatibility means peers using a common transport binding can exchange baseline messages and interpret framing, validation, request/response matching, and outcomes consistently.

For an unknown peer, check the core version before sending tasks. If the major versions differ, do not send tasks. Within the same stable major version, a minor version difference alone must not prevent baseline exchange.

For `0.x`, do not infer compatibility across minor versions; within the same `0.x` minor line, patch changes still preserve the wire contract. For an unversioned legacy peer, use only a baseline already known to be compatible; do not infer extension support.

## Extensions

Make version and extension support available in the initial exchange so peers do not need to query each extension separately. Use an extension only when the peer advertises the required revision on the current connection and the exchange meets that revision’s minimum core requirements. The version that introduced an extension is not necessarily its minimum required version. An older peer may support a backported extension if both conditions are met. If support is absent or unknown, do not send a task that requires it. Check again after reconnecting.

## Acceptance examples

- Compatible old and new peers can exchange a baseline summary; a known-compatible legacy peer that advertises only capability names can still do so.
- A peer on an incompatible core does not receive tasks, even if it advertises the requested extension.
- A missing extension, an unsupported revision, or an unmet core requirement prevents the dependent task from being sent. A backport with explicit support and satisfied requirements is allowed.
- Reconnecting to a peer that does not advertise an extension does not carry over support from the previous connection.

The negotiation message format, implementation, and independent interoperability tests are separate follow-up work.
