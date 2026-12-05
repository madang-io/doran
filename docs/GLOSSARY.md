# DORAN glossary

**Status** — Draft terminology for the first design review

| Term | Meaning in DORAN |
| --- | --- |
| Node (protocol participant) | A program that exchanges DORAN messages. For example, a program on a PC can receive a summarization request, call a local model, and return the result. |
| Node identifier | A unique identifier by which peers recognize the same participant across requests. Its format, scope of uniqueness, and lifecycle are open design questions. The local test assumes known peer addresses. |
| Model | A component a node can call to perform a task such as summarization. The first interoperability test can use a fixed summary. |
| Requesting node and executing node | The sender and the handler of a particular task request. A and B play these respective roles in the RFC. Their roles can switch for another task. |
| Capability | A kind of work a node advertises that it can perform. For example, `summarize` denotes text summarization. |
| Task | One request to apply a capability to a particular input. Two requests for summaries sent to the same node are two tasks. |
| Request identifier (`requestId`) | A value that pairs a request with its response. Both capability queries and task requests use it. For a task request, it also identifies the task. |
| Node runtime | The software that runs node operations such as receiving messages, invoking tasks, and sending responses. How this software should be packaged is open for review. |
| Agent | A program that uses a goal to decide what work to perform or delegate. An agent using DORAN can act as the requesting node for a task. |

The `type` field identifies the message kind. The prefixes in `q-01` and `t-01` are reading aids in the examples. [Draft messaging specification](../spec/messaging.md)
