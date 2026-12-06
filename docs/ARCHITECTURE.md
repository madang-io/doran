# DORAN architecture

**Architecture document version** — 0.1.0-draft · **Status** — Initial design proposal

## Five protocol layers

The layers describe the responsibilities of a DORAN node. In RFC-0001, requesting node A sends a task to executing node B at a known address. In the proposed first AI prototype, two different AI systems take those roles. Their nodes authenticate each other and use the same exchange to delegate work to B's model.

| Layer | RFC-0001 local interoperability test | First heterogeneous AI prototype |
| --- | --- | --- |
| Identity — how each participant identifies itself and recognizes peers. This layer covers unique node identifiers, participant metadata, and the issuance, update, and retirement of identity information. | The test setup assigns the requester (A) and executor (B). Known addresses tell each process where to send messages. Exchanging node identifiers and verifying peer identity are outside this test. | Each node presents its identity. The security layer verifies that the peer is the expected participant. Identifier format and scope of uniqueness, metadata fields, and lifecycle procedures remain open. |
| Discovery — find peers and learn what they can do | A asks B which capabilities it supports. | After authenticating B, A selects a capability from B's advertised list. The peers can use configured addresses. Finding available nodes and choosing among candidates are later goals. |
| Communication — give messages a common meaning | A matches each response by both `requestId` and the expected `type`. | Both systems use the same request and response formats across their model integrations. How nodes establish protocol version compatibility is open. |
| Task Management — delegate work and track its outcome | B can return a fixed summary or reject an unsupported translation request. | B runs the requested task using its model. A reads the result and completes the matching task. Explicit acceptance, progress updates, cancellation, and reporting a failure after acceptance need further design. |
| Security — protect exchanges across all layers | The example assumes local peers and permission to send the sample text. | Both nodes authenticate each other. A checks permission to send the input, and B checks permission to execute the task and return the result. Authentication and protection of message integrity and confidentiality need an agreed mechanism. |

## Transport bindings

A binding describes how DORAN messages travel over a particular transport. For example, A should be able to recognize an unsupported capability from the same error code over WebSocket or local IPC. WebSocket with JSON is a candidate for the local test. HTTP(S), QUIC, and local IPC are other possible transports. The first review will consider the transport and encoding to use.

## Which programs communicate?

In a centrally coordinated system, a central node chooses the edge node to perform a task. In direct communication, one edge node selects another. The first scenario starts after both nodes know each other's addresses. A and B below describe the participants in either arrangement.

| Component | Responsibility in a text summarization request |
| --- | --- |
| Requesting node A | Decides whether it may send the input to B and queries B's capabilities. After sending the task, A matches the response identifier and message kind before reading the result. |
| Executing node B | Advertises the tasks it supports and checks whether the requester is authorized to run the task. For summarization, B can call a model or return a fixed response during testing. |
| Model integration code | Converts B's input into a model call and extracts the summary from the return value. The messaging specification defines the result format that A reads. |
| Transport code | Carries the capability query, task requests, and responses between A and B using the chosen binding. |

For example, a phone might use a small language model to summarize short notes. When a document exceeds what it can process locally, the phone can take the role of A. It checks whether it may send the document to the user's PC and asks the PC to summarize it if the transfer is permitted and the PC supports the task. The PC plays B for that request and returns the result to the phone. This illustrates how an edge node could ask for help using the same task exchange.

The protocol specification defines what a request and its response mean. Each node's runtime implements those rules. An SDK could let developers reuse code for constructing and interpreting the messages. The choice of languages and packages for the runtime and SDK is open.

## Message sequence for the first scenario

B supports summarization. The summary and translation requests below are separate tasks with different identifiers. B can reject the translation request for the same reason even if A skips the capability query.

```mermaid
sequenceDiagram
    participant A as Requesting node A
    participant B as Executing node B
    A->>B: capabilities.request (q-01)
    B-->>A: capabilities.response (q-01, summarize)
    A->>B: task.request (t-01, summarize)
    B-->>A: task.response (t-01, succeeded)
    A->>B: task.request (t-02, translate)
    B-->>A: task.response (t-02, rejected, unsupported_capability)
```

The values in parentheses are shorthand for following the exchange. For the JSON messages, see [RFC-0001](../rfcs/0001-protocol-foundation.md). For field types and the rules for interpreting success and rejection, see the [draft messaging specification](../spec/messaging.md).

## Scope of the first test

Two independently implemented processes on one machine can exercise all three request–response pairs above. The next milestone adds peer authentication and model execution to the task exchange. [Local acceptance criteria](../rfcs/0001-protocol-foundation.md#6-interoperability-acceptance-criteria) · [Prototype workflow](VISION.md#first-prototype-with-two-different-ai-systems)
