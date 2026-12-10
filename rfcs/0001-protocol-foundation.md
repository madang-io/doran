# RFC-0001 — DORAN's goals and first message exchange

**Status** — Design accepted for the first local interoperability test · **Created** 2026-11-28 · **Decision date** 2026-12-06

## 1. Purpose of the first exchange

DORAN aims to be an open-source communication protocol for exchanging tasks between cloud and edge nodes that may use different AI models. A central node can delegate work to edge nodes, and two nodes can also cooperate directly without a central coordinator.

This RFC defines the first task exchange common to both arrangements. In the first scenario, **one node asks a peer to summarize a passage and receives the result**. Section 6 defines what an implementation must demonstrate. Section 7.3 records the design decisions.

## 2. Terms and roles

| Term | Meaning in this RFC |
| --- | --- |
| Node | A program that exchanges DORAN messages. A node using a model turns a task request into a model call and returns the result. Its peer can use it without knowing the model's calling convention. |
| Capability | A kind of work a node advertises that it can perform. The example in this draft is text summarization. |
| Task | One request to apply a capability to a given input. The request and its response carry the same task identifier. |
| Requesting node and executing node | The sender and the handler of a task request. A node can take the opposite role in another task. |

In a centrally coordinated system, the central node selects the edge node that will produce a summary. In direct communication, one edge node selects another. Once a peer has been selected, both arrangements use the same capability query, task request, and responses.

## 3. First scenario — text summarization between two nodes

A and B know each other's addresses and use the sample text under the permissions in section 5. B advertises one capability, text summarization. The JSON examples below illustrate the agreed message types and fields.

| Step | Direction | Exchange |
| --- | --- | --- |
| 1 | A → B | A asks which tasks B can perform. |
| 2 | B → A | B replies that it supports text summarization. |
| 3 | A → B | A sends task identifier `t-01`, capability `summarize`, and a Korean input meaning “The meeting is on Friday. The agenda is DORAN's first communication rules.” |
| 4 | B → A | B returns `t-01`, a success status, and a Korean summary meaning “Friday's meeting will cover DORAN's first communication rules.” |

The review also covers rejection. When A requests translation as a separate task, `t-02`, B returns `t-02` and an error identifying an **unsupported capability**. A must be able to identify that reason from a machine-readable value. The same rejection rule applies whether or not A queried B's capabilities first.

### 3.1. Capability query

Each JSON block is one message. A chooses a fresh string `requestId` for every request on the connection, including after earlier requests complete. B echoes the ID in its response. For a task request, it also serves as the task identifier.

The example prefixes stand for *query* (`q` in `q-01`) and *task* (`t` in `t-01` and `t-02`). Nodes use the `type` field to identify the message kind.

**A → B · Query capabilities**

```json
{
  "type": "capabilities.request",
  "requestId": "q-01"
}
```

**B → A · Return the supported capabilities**

```json
{
  "type": "capabilities.response",
  "requestId": "q-01",
  "capabilities": ["summarize"]
}
```

### 3.2. Successful summarization

**A → B · Request the advertised `summarize` capability**

```json
{
  "type": "task.request",
  "requestId": "t-01",
  "capability": "summarize",
  "input": {
    "text": "회의는 금요일이다. 안건은 도란의 첫 통신 규칙이다."
  }
}
```

**B → A · Return the summary**

```json
{
  "type": "task.response",
  "requestId": "t-01",
  "status": "succeeded",
  "result": {
    "text": "금요일 회의에서 도란의 첫 통신 규칙을 논의한다."
  }
}
```

A matches the response to its outstanding request on this connection by checking both `requestId` and the expected `type`, here `task.response`. For a valid `succeeded` response, A reads the summary from `result.text`.

### 3.3. Translation rejected

**A → B · Request translation of the same passage into English as a separate task**

```json
{
  "type": "task.request",
  "requestId": "t-02",
  "capability": "translate",
  "input": {
    "text": "회의는 금요일이다. 안건은 도란의 첫 통신 규칙이다.",
    "targetLanguage": "en"
  }
}
```

**B → A · Reject the unsupported task**

```json
{
  "type": "task.response",
  "requestId": "t-02",
  "status": "rejected",
  "error": {
    "code": "unsupported_capability",
    "message": "이 노드는 번역을 지원하지 않습니다."
  }
}
```

When the status for `t-02` is `rejected`, A reads `error.code`. The value `unsupported_capability` means that B does not support the requested kind of work. The human-readable `error.message` in the example means “This node does not support translation.” Changing its wording or language leaves A's interpretation unchanged.

## 4. Scope of the first implementation

Section 6 gives the three acceptance criteria for this local test. The proposed two-system AI prototype reuses the exchange with authenticated peers and a model-generated result. [Architecture](../docs/ARCHITECTURE.md) · [Prototype workflow](../docs/VISION.md)

| Validate in the first test | Topics for later design |
| --- | --- |
| Capability queries between two nodes with known addresses | Node identity and authentication, automatic discovery, node registration, and selection from multiple candidate nodes |
| A final result or explicit rejection for one text input | Task acceptance, reporting a failure after acceptance, progress streaming, task cancellation, retries, and duplicate execution |
| Meanings of task kinds, inputs, identifiers, results, and errors | Task allocation based on battery, memory, or load, and model-specific optimization |

The first PoC uses two independently implemented Python processes on one loopback TCP connection. Each message is one UTF-8 JSON object on a single line terminated by LF. Section 6 defines the three task exchange outcomes. [Messaging specification](../spec/messaging.md) · [ADR-0002](../adr/0002-tcp-local-test.md)

## 5. Trust and data boundaries

A checks whether it may send the input to B. B checks whether A may have it execute the task and whether it may send the result back to A. Advertising a capability grants none of these permissions.

The local test assumes those permissions for the two processes and the example passage. Authentication and transport protection between devices are decisions for the later AI prototype.

## 6. Interoperability acceptance criteria

Implement the requesting and executing sides separately from the agreed examples and rules. The local test passes when the connected processes demonstrate all three outcomes.

1. The requester reads the executor's capability response and selects text summarization.
2. After requesting a summary, the requester reads the result text from a successful response with the same identifier. A fixed summary is sufficient for this test. Model quality is evaluated separately.
3. After requesting translation, the requester receives an error response with the matching identifier and recognizes the reason as an unsupported capability.

## 7. First design review checklist

### 7.1. Walk through the examples

The review compared the response B would send for each request in section 3 with A's interpretation under the field tables in the [messaging specification](../spec/messaging.md).

- [x] **Message kind and correlation** — Across all three pairs, B echoed the ID and A checked both the ID and the expected response `type`. Replacing both IDs with the string `"42"` in each pair separately preserved the outcome.
- [x] **Capability query (`q-01`)** — For `capabilities.request`, B returned `capabilities.response` with `["summarize"]`. A found the advertised capability in that array and selected it.
- [x] **Summary succeeds (`t-01`)** — B read `input.text` and returned `task.response` with `succeeded` and a string in `result.text`. A matched the response to the summary request and read that string.
- [x] **Translation rejected (`t-02`)** — Given the translation request alone, B could return `task.response` with `rejected` and `error.code` set to `unsupported_capability`. A recognized the reason both when the display message changed language and when B omitted it.
- [x] **Malformed or mismatched response** — A left the summary request outstanding when given `capabilities.response` with ID `t-01`. A could identify a format error if `result.text` was missing, if the response contained both `result` and `error`, or if the status was unknown. In each case the task outcome remained unresolved.

These findings come from a local walkthrough of the six JSON examples and variations on their fields. The Python requester and executor subsequently passed the three outcomes in section 6 over loopback TCP. [Reproduce the local test](../implementations/python/README.md)

### 7.2. Questions for later reviews

- When invalid-input responses are specified, should an empty source string be accepted? Which errors should peers exchange for malformed requests or execution failures?
- When translation is supported, must the requester supply a target language, and which language codes are valid?
- How should peers negotiate versions, retry a request, and handle duplicate execution?
- For the AI prototype, how will peers authenticate each other, protect the exchange, and verify that B executed the task with its model?

### 7.3. Review decision log

The maintainer accepted the six decisions below on 2026-12-06 for the first local interoperability test. [Messaging specification](../spec/messaging.md) · [ADR-0001](../adr/0001-local-message-exchange.md)

| Topic | Outcome | Decision |
| --- | --- | --- |
| Roles and permissions | Accepted | A checks input transfer. B checks execution and return of the result. The test assumes permission for the sample passage. |
| Message kinds and IDs | Accepted | Use the four message kinds and a fresh string ID per request on the connection. Match both the echoed ID and expected response kind. |
| Input validation order | Accepted | Check the task request's common fields, then capability support, then the supported capability's input fields. Use nonempty sample text. |
| Success and rejection | Accepted | A successful summary carries `result.text`. A rejection carries `error.code` and optionally `error.message`. The two outcome payloads are mutually exclusive. |
| Unexpected messages | Accepted | Ignore extra fields on valid messages. Preserve unfamiliar rejection codes. Ignore unmatched replies, leave malformed replies unresolved, and skip malformed requests without execution. Keep diagnostics local. |
| First implementation and acceptance | Accepted on 2026-12-06, transport revised on 2026-12-07 | The original review selected WebSocket. The first PoC now carries the same JSON messages over loopback TCP with LF delimiters. The two independently implemented processes use the fixed summary and demonstrate the three outcomes in section 6. [ADR-0002](../adr/0002-tcp-local-test.md) |

On 2026-12-10, an independent rerun verified all three outcomes in Section 6 over loopback TCP using the Python requester and Rust executor: capability discovery, successful summarization, and rejection with `unsupported_capability`. This Python-to-Rust run at `74f544e` is separate from the Python-only run. [Verification in PR #11](https://github.com/madang-io/doran/pull/11#issuecomment-7578689555).
