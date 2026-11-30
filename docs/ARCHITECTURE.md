# DORAN architecture

**Status** — Architecture draft for the first review of RFC-0001

## Which programs communicate?

In a centrally coordinated system, a central node chooses the edge node to perform a task. In direct communication, one edge node selects another. The first scenario starts after both nodes know each other's addresses. A and B below describe the participants in either arrangement.

| Component | Responsibility in a text summarization request |
| --- | --- |
| Requesting node A | Decides whether it may send the input to B and queries B's capabilities. After sending the task, A matches the response identifier and message kind before reading the result. |
| Executing node B | Advertises the tasks it supports and checks whether the requester is authorized to run the task. For summarization, B can call a model or return a fixed response during testing. |
| Model integration code | Converts B's input into a model call and extracts the summary from the return value. The messaging specification defines the result format that A reads. |
| Transport code | Carries messages between A and B. WebSocket is a candidate for the first test. The first review will consider both transport and message encoding. |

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

Two processes on one machine exchange the three request–response pairs using the example text. The test checks whether the two sides can be implemented independently. Communication between devices will require a separate agreement on authentication, encryption, and when nodes may transmit inputs and results.
