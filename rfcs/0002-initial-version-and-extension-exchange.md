# RFC-0002 — Initial version and extension exchange

**Status** — Draft · **Created** 2026-12-13 · [DORAN #37](https://github.com/madang-io/doran/issues/37)

## 1. What peers need to know

Before sending a task to an unfamiliar executor B, requester A needs to answer two questions. Can these peers exchange baseline tasks? If the task requires an extension, can both peers use the required revision on this connection?

[ADR-0003](https://github.com/madang-io/doran/blob/051d79844b80af6706ab9ca4dfbc65c55d2bf4af/adr/0003-core-extension-compatibility.md) sets the compatibility rules. This draft proposes how to exchange the information needed to apply them. It reuses `capabilities.request` and `capabilities.response`. Discovery takes the same one round trip as before. Compared with sending a task directly, this adds one round trip for an unfamiliar peer.

## 2. First connection

A sends its own advertisement with the initial query.

```json
{"type":"capabilities.request","requestId":"q-1","coreVersion":"1.4.0","extensions":{"example.notes":["1","2"]}}
```

B echoes the request ID and advertises its own support. A fixed-function B can store the same version, extensions and capability names for every connection. The only response field it needs to vary is the echoed ID.

```json
{"type":"capabilities.response","requestId":"q-1","capabilities":["summarize"],"coreVersion":"1.2.3","extensions":{"example.notes":["1"]}}
```

Both peers can exchange a baseline summary. Suppose revision `"1"` of `example.notes` first shipped with core `1.3.0` but requires only `1.2.0`. B explicitly supports that backport, so both peers can use revision `"1"`. A must withhold any task requiring `"2"`. The example versions, name and requirements illustrate the rules. They assign no DORAN release or extension.

## 3. Wire format

For startup, use the [existing TCP binding](https://github.com/madang-io/doran/blob/72200131df1a80592b941ca992163e99aecdc562/adr/0002-tcp-local-test.md) and [JSON profile and matching rules](https://github.com/madang-io/doran/blob/72200131df1a80592b941ca992163e99aecdc562/spec/messaging.md). Each example is one UTF-8 JSON object followed by LF. Both peers must be able to parse this initial exchange before knowing the other's version. No extension may change its framing or be required to decode it.

Keep `type` and a nonempty string `requestId` on both messages. The response still requires `capabilities`, an array of strings. Capability names describe tasks such as `summarize`. The following two additional top-level fields describe protocol support in **both** directions.

| Field | Proposed encoding |
| --- | --- |
| `coreVersion` | One string `a.b.c`. Each component is one or more ASCII decimal digits, with no leading zero except `0`. Compare components numerically. Signs, suffixes and whitespace are invalid. |
| `extensions` | An object mapping each nonempty extension name to a nonempty array of distinct, nonempty revision strings. Use `{}` for no extensions. Order carries no preference. |

Compare decoded names and revisions exactly, without case folding or normalization. Revision `"2"` implies nothing about `"1"`. An unfamiliar but well-formed extension can be ignored. Validate the whole message first, including unknown fields. Duplicate object names, even after escape decoding, invalidate the message.

A valid advertisement includes both fields. Both absent indicate a plain exchange. One field alone, `null`, an empty revision list, a repeated revision or a wrong type makes the message malformed. A malformed message never selects the legacy path.

**Proposed startup rule.** If both peers are configured for a TCP binding with a line limit, that limit applies from the first byte of discovery. The version inside the reply cannot determine how large that same reply may be. When replying to a versioned query, B can omit optional descriptions to fit. It must keep the echoed ID, capability list and both advertisement fields. If the required reply still cannot fit, B closes the connection. A gains no compatibility evidence from that close. [The limits draft](https://github.com/madang-io/doran/pull/42) includes a worked example.

## 4. Decisions on one connection

1. **Start empty.** Except for the legacy path in section 5, A sends one initial query with a fresh ID and both fields. Until the exchange succeeds, A must withhold tasks from an unfamiliar B. B skips malformed requests. When the first valid query carries both fields, B records A's support and returns its own advertisement even when the cores differ, so A can detect the mismatch.
2. **Match the reply.** Accept only a valid `capabilities.response` for the outstanding query on this connection. Ignore unmatched or malformed replies and keep the query pending for a later valid match. Silence, timeout and EOF provide no compatibility evidence. A local timeout may end the attempt.
3. **Check the core first.** Different major versions block every task. Equal nonzero majors allow baseline exchange across minor and patch differences. For major zero, require equal minors for automatic compatibility. Withhold tasks across different `0.x` minors unless the specific pair is independently known to be compatible.
4. **Check each required revision.** For each required extension, both advertisements must list the exact name and revision. Both peers must meet the minimum core requirements defined by that revision's specification. If a requirement is unknown or unmet, withhold the dependent task. Never silently drop a required extension or substitute a different revision. An unrelated baseline task may still proceed.
5. **Apply local policy.** Compatibility alone grants no authority to send data, execute a task or return a result. B must enforce the same compatibility restrictions before execution. If A withholds a task, no `task.request` is sent and no rejection from B is expected.

The first valid matching response completes the query, even if it is plain or advertises an incompatible core. Neither peer needs to poll for individual extensions. On the versioned path, each side advertises once. Later capability queries and replies must omit both fields and leave the initial decision intact. Ignore any later advertisement, duplicate or unsolicited reply. To change the advertised core version or extension support, reconnect.

**Proposed rule for later queries.** Each valid matching discovery reply replaces the previous list of capabilities and their descriptions. Keep the initial compatibility decision. If a description is absent from the new reply, withhold tasks that need it. An ignored or malformed reply cannot replace the list. [The capability description draft](https://github.com/madang-io/doran/pull/40) illustrates a second query on the same connection.

## 5. Legacy peers

A plain reply to the first query could look like this.

```json
{"type":"capabilities.response","requestId":"q-1","capabilities":["summarize"]}
```

For an unfamiliar B, A sends no tasks. A may use a legacy baseline only when compatibility was established independently, for example by explicit configuration for that peer and binding. A known-compatible legacy pair can still exchange a direct baseline task without discovery. B answers a plain initial query with a plain capability list and assumes no extension support. B must also restrict unversioned direct requests to an independently known baseline. Neither an address alone nor a failed negotiation establishes this exception. An explicitly incompatible core always blocks tasks.

## 6. Reconnect

Closing the connection clears both advertisements, the compatibility decision and outstanding queries. To use extensions again, A starts a new exchange even if the address is unchanged.

```json
{"type":"capabilities.request","requestId":"q-2","coreVersion":"1.4.0","extensions":{"example.notes":["1","2"]}}
```

```json
{"type":"capabilities.response","requestId":"q-2","capabilities":["summarize"],"coreVersion":"1.2.3","extensions":{}}
```

A can again request a baseline summary. It must withhold a task requiring `example.notes` revision `"1"` even though the previous connection allowed it. If no reply arrives, the old advertisement cannot fill the gap.

## 7. Review cases

Assume permissions are granted. Each row is independent. “Baseline” means an ordinary summary, and “extended” means a task that requires `example.notes` revision `"1"`. For the examples, that revision requires a stable `1.x` core of at least `1.2.0` on both sides.

| Situation | Baseline | Extended |
| --- | --- | --- |
| First exchange in section 2, including the backport | Send | Send |
| B advertises only revision `"2"`, or no extensions | Send | Withhold |
| B advertises revision `"1"` on `1.1.9` | Send | Withhold |
| A uses `1.4.0` and B uses `2.0.0` | Withhold | Withhold |
| `0.3.1` and `0.3.9` | Send | Withhold |
| `0.3.1` and `0.4.0` with no independent compatibility evidence | Withhold | Withhold |
| Plain response from a known-compatible legacy B | Send | Withhold |
| Plain response from an unfamiliar B | Withhold | Withhold |
| Wrong ID, wrong type, malformed reply or no reply from an unfamiliar B | Withhold while unresolved | Withhold while unresolved |
| New connection in section 6 with an empty extension set | Send | Withhold |

For a recovery check, replace `["1"]` in B's first response with `[]` and then send the original valid response with the same ID. A sends no task between those replies. After the valid reply, apply the first row. A later duplicate cannot revise that result. For a fixed-function B, send two baseline tasks on one connection and check that a single startup advertisement suffices.

## 8. Scope of this review

Review the paired fields, exact revision matching and connection lifetime here. The existing local test stays unchanged. Implementations and independent interoperability tests belong in separate follow-up issues. Extension-specific task syntax, credential choices and numerical resource limits are outside this draft. The next design question is how a particular extension identifies its selected revision when several revisions are shared.
