# ADR-0002 — Use TCP for the first local PoC

**Status** — Accepted · **Date** 2026-12-07

## Context

RFC-0001 tests whether two processes agree on capability discovery, a successful summary, and an unsupported task. The PoC can exercise all three on one machine using Python's standard library. The WebSocket binding in ADR-0001 provided message boundaries. TCP provides an ordered byte stream, so independent implementations need an explicit delimiter. [ADR-0001](0001-local-message-exchange.md)

## Decision

Use Python for the PoC requester and executor. Exchange the existing DORAN JSON messages on one loopback TCP connection. Each direction sends one single-line UTF-8 JSON object followed by LF (`0x0A`). Python is an implementation choice for this PoC. Other implementations can use the same binding. This decision supersedes the transport portion of ADR-0001 decision 6. [Messaging specification](../spec/messaging.md)

## Consequences

Test the receiver with one line split across reads, including inside a Korean UTF-8 character, and with two complete lines in one read. It must recover exactly one and two messages respectively. The fixed summary and the three RFC acceptance outcomes still apply. [RFC-0001 acceptance criteria](../rfcs/0001-protocol-foundation.md#6-interoperability-acceptance-criteria)
