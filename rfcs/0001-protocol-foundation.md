# RFC-0001 — DORAN's goals and first message exchange

**Status** — Draft for review · **Created** 2026-11-28

## 1. What this review should decide

DORAN aims to be an open-source communication protocol for exchanging tasks between cloud and edge nodes that may use different AI models. A central node can delegate work to edge nodes, and two nodes can also cooperate directly without a central coordinator.

This RFC proposes the smallest task exchange common to both arrangements. In the first scenario, **one node asks a peer to summarize a passage and receives the result**. The review should settle what each node is responsible for, what information the exchange requires, and what counts as a passing first implementation.

## 2. Terms and roles

| Term | Proposed meaning |
| --- | --- |
| Node | A program that exchanges DORAN messages. A node using a model turns a task request into a model call and returns the result. Its peer can use it without knowing the model's calling convention. |
| Capability | A kind of work a node advertises that it can perform. The example in this draft is text summarization. |
| Task | One request to apply a capability to a given input. The request and its response carry the same task identifier. |
| Requesting node and executing node | The sender and the handler of a task request. A node can take the opposite role in another task. |

In a centrally coordinated system, the central node selects the edge node that will produce a summary. In direct communication, one edge node selects another. The proposal is that **once a peer has been selected, both arrangements use the same capability query, task request, and responses**.

## 3. First scenario — text summarization between two nodes

A and B know each other's addresses, and A has permission to send the example text to B. B advertises one capability, text summarization. The names and values below illustrate the behavior. The choice of message names and encoding is open for review.

| Step | Direction | Exchange |
| --- | --- | --- |
| 1 | A → B | A asks which tasks B can perform. |
| 2 | B → A | B replies that it supports text summarization. |
| 3 | A → B | A sends task identifier `t-01`, capability `summarize`, and a Korean input meaning “The meeting is on Friday. The agenda is DORAN's first communication rules.” |
| 4 | B → A | B returns `t-01`, a success status, and a Korean summary meaning “Friday's meeting will cover DORAN's first communication rules.” |

The review also covers rejection. When A requests translation as a separate task, `t-02`, B returns `t-02` and an error identifying an **unsupported capability**. A must be able to identify that reason from a machine-readable value. The same rejection rule applies whether or not A queried B's capabilities first.

### 3.1. Capability query

Each JSON block is one message. A chooses a `requestId` for each request, and B echoes it in the response. For a task request, it also serves as the task identifier.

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

A locates the original task by `requestId`. When `status` is `succeeded`, A reads the summary from `result.text`.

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

WebSocket is a candidate transport and JSON a candidate message encoding. Before connecting two implementations, agree on one combination and document the field names, types, and error values. The meaning of the task and its outcome should carry over if the transport changes.

## 5. Trust and data boundaries

A node advertising summarization support has made a statement about its capabilities. Sending it a particular document requires permission. The proposal is for the requesting node to check whether it may send that input to the peer and for the executing node to check whether the requester may run the task.

The first interoperability test can use two local processes on one machine and the example passage above. Extending that trust assumption to communication between devices will require agreement on node authentication, transport encryption, and when inputs and results may be transmitted.

## 6. Interoperability acceptance criteria

Implement the requesting and executing sides separately from the agreed examples and rules. The proposal is that the connected nodes pass the first scenario when all three outcomes can be observed.

1. The requester reads the executor's capability response and selects text summarization.
2. After requesting a summary, the requester reads the result text from a successful response with the same identifier. A fixed summary is sufficient for this test. Model quality is evaluated separately.
3. After requesting translation, the requester receives an error response with the matching identifier and recognizes the reason as an unsupported capability.

## 7. First design review checklist

### 7.1. Walk through the examples

A solo reviewer can take A's and B's perspectives in turn. A group can divide the roles. Pause at each request in section 3, write down the response B would send and how A would interpret it, and compare both with the field tables in the [draft messaging specification](../spec/messaging.md).

- [ ] **Message kind and correlation** — For all three pairs, does B echo the `requestId`, and does A also check the expected response `type`? If both IDs in a pair are replaced with the string `"42"`, does A still identify the same message kind?
- [ ] **Capability query (`q-01`)** — Can A find `summarize` in the `capabilities` array of `capabilities.response` and select it for the next request?
- [ ] **Summary succeeds (`t-01`)** — Does B read `input.text`, and does A read a string from `result.text` when the response has status `succeeded`?
- [ ] **Translation rejected (`t-02`)** — If A skips the capability query and requests `translate`, does B reject it for the same reason? Does A reach the same conclusion from `rejected` and `unsupported_capability` when the wording of `error.message` changes?
- [ ] **Malformed or mismatched response** — If A receives `capabilities.response` for `t-01`, does it detect the mismatch? Does A identify a format error when a successful summary response lacks `result.text`, or when a response contains both `result` and `error`?

### 7.2. Decisions for the team

- [ ] **Responsibilities and permissions** — Should A check permission to send the input and B handle execution authorization and model calls? Can B's model change, or an edge node take the central node's role as A, while preserving the exchange?
- [ ] **Message names and identifiers** — Should we adopt the four `type` values and field names in section 1 of the specification? How should A distinguish outstanding requests to the same peer, and when may it reuse a completed request's identifier?
- [ ] **Input fields** — Review types and required fields in section 2 of the specification. Should empty `input.text` be allowed? Decide whether to settle the requirement for `input.targetLanguage` and its language-code format now or when translation support is defined.
- [ ] **Success and rejection formats** — Should success carry only `result` and rejection only `error` as their outcome payloads? Should `error.code` be required on rejection and the display text in `error.message` be optional?
- [ ] **Exceptions** — How should a node handle unknown fields or error codes, unmatched responses, and malformed messages? For invalid input or execution failures, identify which rules the first implementation needs and which can be deferred.
- [ ] **First implementation and acceptance criteria** — Should the first test use WebSocket and JSON? Is it sufficient for independently implemented nodes A and B on one machine to demonstrate the three outcomes in section 6?

When reviewers disagree, record the relevant section, the example that led to different interpretations, and a proposed revision. After the review, update the specification with the agreed message rules. Record the reasoning behind technical choices in `adr/` and leave a question for the next review for each deferred item.

### 7.3. Review decision log

The first review is pending. No protocol decisions have been recorded. During the review, add one row per topic. For an accepted proposal, record the rule to add to the specification. For a rejected proposal, record the reason. For a deferred one, record what information is still needed.

| Topic | Outcome (accepted, rejected, or deferred) | Rationale | Document to update or open question |
| --- | --- | --- | --- |
| Transport and encoding for the first test | Awaiting review | | Should the two nodes use WebSocket and JSON for the first test? |
