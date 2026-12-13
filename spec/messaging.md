# DORAN messaging specification

**Status** — Accepted for the RFC-0001 local interoperability test · **Decision date** 2026-12-06

Requesting node A queries executing node B's capabilities and receives a summary or a rejection. The requirements below apply to the first local test. [RFC-0001 examples](../rfcs/0001-protocol-foundation.md#3-first-scenario--text-summarization-between-two-nodes) · [Decision rationale](../adr/0001-local-message-exchange.md)

Two independently implemented processes use one TCP connection over loopback. In either direction, the sender serializes each DORAN JSON object on a single line, encodes it in UTF-8, and appends one LF byte (`0x0A`). A newline inside a JSON string uses a JSON escape such as `\n`. The indented RFC examples show the decoded objects.

The receiver buffers bytes up to each LF, then decodes and parses that complete line as one message. It processes all complete lines in order and retains any trailing bytes for the next read, including a partial UTF-8 character. If the connection closes before the LF, the trailing bytes do not form a message. [TCP binding decision](../adr/0002-tcp-local-test.md)

A checks permission to send the input to B before sending it. B checks permission to execute for A before running the task and permission to send the result to A before returning it. The test assumes these permissions for the RFC sample passage and its summary.

### JSON message profile

This profile applies to the initial JSON encoding of DORAN messages. It does not constrain their abstract data model or future encodings. A message in this encoding is a UTF-8 object conforming to [I-JSON (RFC 7493)](https://www.rfc-editor.org/rfc/rfc7493). Validate the entire object before interpreting any DORAN fields or dispatching a request. The profile applies recursively, including objects and strings inside unknown fields.

- Senders must not add a UTF-8 byte order mark (BOM) before the JSON object. Receivers must treat a line beginning with the UTF-8 BOM bytes (`EF BB BF`) as malformed, rather than stripping the BOM. U+FEFF inside a JSON string is not a leading BOM.
- Member names within the same object must be unique after decoding JSON escapes. Do not use first-wins or last-wins parsing.
- Decoded member names and string values must not contain surrogate code points or Unicode noncharacters. A valid escaped surrogate pair represents one scalar value; it is allowed if that scalar is not a noncharacter.
- Objects and arrays must not nest deeper than 32 levels. The message object is at depth 1, and an object or array inside a value at depth n is at depth n + 1; strings, numbers and literals add no depth, and brackets inside strings are text. Senders must not send a deeper message. Receivers must treat a deeper message as malformed; a message within the limit is not accepted for its depth alone and must still pass every other rule in this profile and the message definitions below. The limit keeps implementations from inheriting their JSON library's own limit, and lets a constrained node check depth with a small counter.
- A number that overflows the finite IEEE 754 binary64 range on conversion is malformed. Ordinary binary64 rounding is allowed, including underflow to zero (for example, `1e-400`). Underflow by itself does not make a JSON message malformed; capability schemas may still restrict the resulting value. A field that requires exact values beyond binary64 precision should define a string representation in its schema.

A profile violation makes the entire message malformed, even in an unknown field. In this test B skips a malformed request, and A leaves the outcome of a malformed response unresolved. No capability rejection is sent for a malformed request. Valid unknown fields are ignored when interpreting the message.

## 1. Message kinds and request–response matching

Both fields below are required in every message.

| Field | JSON type | Meaning |
| --- | --- | --- |
| `type` | String | The message kind. Use one of the four values in the following table. |
| `requestId` | Non-empty string | An opaque identifier chosen by A to distinguish its requests. B echoes the same decoded string in the corresponding response. For a task request, it also identifies the task. |

| A → B request `type` | B → A response `type` | What A checks |
| --- | --- | --- |
| `capabilities.request` | `capabilities.response` | Which kinds of work B advertises |
| `task.request` | `task.response` | The final task status and the corresponding result or reason for rejection |

In the RFC examples, `q` in `q-01` stands for *query*, and `t` in `t-01` and `t-02` stands for *task*. These prefixes are reading aids. The receiver identifies the message kind from the `type` field.

Compare decoded protocol strings exactly, without Unicode normalization or case folding. This applies to `requestId`, `type`, capability names (both `capability` and members of `capabilities`), `status`, and `error.code`. Equivalent JSON escape spellings represent the same decoded string. An unfamiliar error code in a valid rejection is preserved unchanged (section 3).

A uses a fresh string ID for every request on the connection, including after a request completes. A matches a response only to an outstanding request on that connection with **both the same identifier and the expected response kind**. A ignores unmatched responses. A late duplicate for a completed request has no match. A `capabilities.response` carrying the ID of an outstanding `task.request` leaves that task pending.

## 2. Capability queries and task request fields

The two common fields suffice for `capabilities.request`. A dotted name in the table refers to a nested field. For example, `input.text` means the `text` field inside the `input` object. A required field must be present. Each field listed for a message must have the specified JSON type when present. A value of `null` does not satisfy a string or object requirement. After validating the whole message against the JSON profile, both nodes ignore unknown extra fields when interpreting it.

| Message | Field | JSON type | Requirement | Meaning |
| --- | --- | --- | --- | --- |
| `capabilities.response` | `capabilities` | Array of strings | Required | The kinds of work B supports. The RFC example uses `["summarize"]`. |
| `task.request` | `capability` | String | Required | The single kind of work A requests. B uses it to determine whether the task is supported. |
| `task.request` | `input` | Object | Required | Input for this task. The fields inside depend on the capability. |
| `task.request` for `summarize` | `input.text` | String | Required | The text to summarize. The test uses the nonempty RFC passage. |

A can send a task request without first querying B's capabilities. B validates the entire JSON message against the JSON profile first, including all values inside `input`. If it passes, B processes the task request in this order.

1. Validate `type` and `requestId` as specified in section 1. Check that `capability` is a string and `input` is an object.
2. Check whether B supports the named capability. If it is unsupported, return `task.response` with the same ID, `status` set to `rejected`, and `error.code` set to `unsupported_capability`. This ends processing without checking the capability-specific schema of `input`.
3. For a supported capability, validate its input fields before execution. For `summarize`, B reads the string in `input.text`.

For example, an otherwise valid `translate` request with `input` set to `{}` receives the same rejection as the RFC example containing `targetLanguage`. A request missing the `input` object fails step 1. B skips malformed requests without executing them. Diagnostics for malformed messages stay local in this test.

## 3. Task responses and how to interpret them

Every task response has `type` set to `task.response` and includes a `status`. A reads the status and then checks the conditions in the corresponding row.

| `status` | Required fields | Prohibited field | Outcome for A |
| --- | --- | --- | --- |
| `succeeded` | `result` and the result fields for the task | `error` | The task succeeded. For a summary, read `result.text`. |
| `rejected` | `error` and `error.code` | `result` | The task was rejected. Read `error.code` to identify the reason. |

| Field | JSON type | Requirement | Meaning |
| --- | --- | --- | --- |
| `status` | String | Required | The final states for this exchange are `succeeded` and `rejected`. |
| `result` | Object | Required on success | Holds the result of the completed task. |
| `result.text` | String | Required for a successful summary | The summary B returns. |
| `error` | Object | Required on rejection | Gives the reason B rejected the request. |
| `error.code` | String | Required on rejection | Machine-readable reason. B uses `unsupported_capability` when it does not support the requested kind of work. |
| `error.message` | String | Optional on rejection | Human-readable explanation. Omitting it or changing its language preserves the meaning of `error.code`. |

If a valid rejection carries an unfamiliar `error.code`, A records the task as rejected and preserves the code as received. A malformed response leaves the task outcome unresolved. A successful summary missing its text, a response containing both `result` and `error`, and a response with a missing or unknown `status` are all malformed. A leaves the request outstanding and can still process a later valid matching response.

## 4. Expected outcomes for the RFC examples

The local test passes when the two connected processes demonstrate all three outcomes below. B uses the fixed summary from the RFC example.

| Request identifier | A's request | A's action on a valid response |
| --- | --- | --- |
| `q-01` | Capability query | Locate `summarize` in the `capabilities` array of `capabilities.response`. |
| `t-01` | Text summarization | Check that `task.response` has status `succeeded` and read `result.text`. |
| `t-02` | Translation into English | If the `task.response` status is `rejected` and `error.code` is `unsupported_capability`, treat translation as unsupported. |

## 5. Deferred decisions

Handling empty source text, defining translation inputs and language codes, and sending peer-facing errors for invalid input, malformed messages, or execution failures require later decisions. Version negotiation and retries are also deferred. Message size, timeout and outstanding-request limits are deferred to the limits RFC. Peer authentication, protection between devices, and model execution belong to the subsequent AI prototype. [RFC follow-up questions](../rfcs/0001-protocol-foundation.md#72-questions-for-later-reviews)
