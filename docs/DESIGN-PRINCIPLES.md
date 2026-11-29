# Design principles

**Status** — Proposed for the first design review

| Principle | Review question |
| --- | --- |
| Model and platform independence | If an executing node changes its model or is rewritten in another language, does the requesting node have to change the messages it sends? |
| Interoperability | Can independently implemented nodes agree on which request a response belongs to, whether a task succeeded, and why a request was rejected? |
| Common rules for centralized and decentralized use | Once a peer is selected, does the same exchange work when an edge node takes the central node's role as requester? |
| Cost to edge devices | For each proposed mandatory field or extra round trip, what behavior needs it, and what will it cost a small device? |
| Message semantics across transports | If the transport changes, can the same examples still explain capability queries, task identification, results, and rejections? |
| Data and execution permissions | Can the requesting node decide whether it may send the input to its peer, and can the executing node decide whether it may run a task for that requester? |

Consider the response to a request for translation into English. If the requesting node can identify the reason for rejection from the error code regardless of the language of the explanation, implementations in different language environments can take the same action. [Draft messaging specification](../spec/messaging.md)
