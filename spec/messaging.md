# DORAN messaging specification

**Status** — Draft for review

This draft describes how requesting node A queries executing node B's capabilities and receives either a successful result or a rejection for a task. The requirements marked *required* and *optional* are proposals for the first interoperability test. The complete example messages appear in section 3 of [RFC-0001](../rfcs/0001-protocol-foundation.md).

## 1. Message kinds and request–response matching

One JSON object represents one message. Both fields below are required in every message.

| Field | JSON type | Meaning |
| --- | --- | --- |
| `type` | String | The message kind. Use one of the four values in the following table. |
| `requestId` | String | A value chosen by A to distinguish its requests. B echoes the same string in the corresponding response. For a task request, it also identifies the task. |

| A → B request `type` | B → A response `type` | What A checks |
| --- | --- | --- |
| `capabilities.request` | `capabilities.response` | Which kinds of work B advertises |
| `task.request` | `task.response` | The final task status and the corresponding result or reason for rejection |

In the RFC examples, `q` in `q-01` stands for *query*, and `t` in `t-01` and `t-02` stands for *task*. These prefixes are reading aids. The receiver identifies the message kind from the `type` field.

A uses distinct identifiers for its outstanding requests to the same B. A matches a response to a request when **both the identifier and the expected response kind match**. For example, a capability response carrying `t-01` cannot complete a task request with that identifier.

## 2. Capability queries and task request fields

The two common fields suffice for `capabilities.request`. A dotted name in the table refers to a nested field. For example, `input.text` means the `text` field inside the `input` object. A required field must have a value of the specified JSON type. A value of `null` does not satisfy that requirement.

| Message | Field | JSON type | Requirement | Meaning |
| --- | --- | --- | --- | --- |
| `capabilities.response` | `capabilities` | Array of strings | Required | The kinds of work B supports. The RFC example uses `["summarize"]`. |
| `task.request` | `capability` | String | Required | The single kind of work A requests. B uses it to determine whether the task is supported. |
| `task.request` | `input` | Object | Required | Input for this task. The fields inside depend on the capability. |
| `task.request` | `input.text` | String | Required in the summary and translation examples | The source text to summarize or translate. |
| `task.request` | `input.targetLanguage` | String | Proposed as required only for the translation example | The target language. The RFC uses `"en"` for English. The summary request omits this field. |

A can send a task request without first querying B's capabilities. If B does not support `translate`, the capability name alone is sufficient to reject the task, without interpreting the translation input. The translation example exercises that rejection path.

## 3. Task responses and how to interpret them

Every task response has `type` set to `task.response` and includes a `status`. A reads the status and then checks the conditions in the corresponding row.

| `status` | Required fields | Prohibited field | Outcome for A |
| --- | --- | --- | --- |
| `succeeded` | `result` and the result fields for the task | `error` | The task succeeded. For a summary, read `result.text`. |
| `rejected` | `error` and `error.code` | `result` | The task was rejected. Read `error.code` to identify the reason. |

| Field | JSON type | Requirement | Meaning |
| --- | --- | --- | --- |
| `status` | String | Required | The final states defined in this draft are `succeeded` and `rejected`. |
| `result` | Object | Required on success | Holds the result of the completed task. |
| `result.text` | String | Required for a successful summary | The summary B returns. |
| `error` | Object | Required on rejection | Gives the reason B rejected the request. |
| `error.code` | String | Required on rejection | Machine-readable reason. This draft uses `unsupported_capability` when B does not support the requested kind of work. |
| `error.message` | String | Proposed as optional on rejection | Human-readable explanation. Omitting it or writing it in a different language leaves the meaning of `error.code` unchanged. |

**A malformed response leaves the task outcome unresolved.** A summary response marked `succeeded` but missing its summary text is malformed, as is a response containing both `result` and `error`. Neither establishes success or rejection. If `status` is missing or unknown, A cannot infer the state from the presence of a result field alone.

## 4. Expected outcomes for the RFC examples

| Request identifier | A's request | A's action on a valid response |
| --- | --- | --- |
| `q-01` | Capability query | Locate `summarize` in the `capabilities` array of `capabilities.response`. |
| `t-01` | Text summarization | Check that `task.response` has status `succeeded` and read `result.text`. |
| `t-02` | Translation into English | If the `task.response` status is `rejected` and `error.code` is `unsupported_capability`, treat translation as unsupported. |

## 5. Open decisions

- **Protocol version compatibility** — How can nodes using different protocol versions determine whether they can exchange a request and interpret the response? The architecture document has its own revision number. How peers communicate a protocol version remains open.
- **Identifiers and message names** — Decide whether to adopt the current `type` values and field names, and when the `requestId` of a completed request may be reused.
- **Capability-specific input** — Decide whether summarization and translation allow empty source text. When translation support is defined, decide whether `targetLanguage` is required and what format language codes should use.
- **Rejection responses** — Confirm whether `result` and `error` are mutually exclusive and whether `error.message` is optional. Statuses and codes for invalid input and execution failures are topics for later review.
- **Unexpected messages** — Decide what a node ignores and what it reports to its peer when it encounters unknown fields or error codes, an unmatched response, or a malformed message.
