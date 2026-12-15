# RFC-0003 — Inline capability descriptions

**Status** — Draft for [DORAN #26](https://github.com/madang-io/doran/issues/26) · **Created** 2026-12-13

## 1. What a requester can learn

Requester A has a passage to summarize and wants a simulated PM2.5 reading from executor B. A recognizes the operations, but it does not know which keys B expects or where to read the answers. Can A build both requests from one discovery reply?

Keep `capabilities` as an array of names. Add an optional `capabilityDescriptions` object to `capabilities.response`. Each key is an advertised capability name and each value describes the input and successful result inline. This draft adds no message types, remote lookups or changes to the [JSON profile](https://github.com/madang-io/doran/blob/72200131df1a80592b941ca992163e99aecdc562/spec/messaging.md). The measurement terms below are examples for joint review. They have no meaning in the core envelope.

## 2. One discovery exchange

Apply [ADR-0003](https://github.com/madang-io/doran/blob/72200131df1a80592b941ca992163e99aecdc562/adr/0003-core-extension-compatibility.md) first. The examples use the startup proposal in [RFC-0002, PR #39](https://github.com/madang-io/doran/pull/39). For this walkthrough only, assume `capability-descriptions` revision `"1"` requires compatible stable `1.x` cores from `1.2.0` onward. These identifiers and versions are illustrative. A release still needs an agreed minimum core requirement.

A advertises support. B can include descriptions in the same reply when both sides support the revision. B may describe a subset of its capabilities. The indented object shows decoded JSON. On TCP, send each message as one compact UTF-8 line followed by LF.

```json
{"type":"capabilities.request","requestId":"q-1","coreVersion":"1.4.0","extensions":{"capability-descriptions":["1"]}}
```

```json
{
  "type": "capabilities.response",
  "requestId": "q-1",
  "capabilities": ["summarize","sample.air","sample.pipe"],
  "coreVersion": "1.2.3",
  "extensions": {"capability-descriptions":["1"]},
  "capabilityDescriptions": {
    "summarize": {
      "profile": "fields/1",
      "input": {"type":"object","properties":{"text":{"type":"string"}},"required":["text"]},
      "result": {"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}
    },
    "sample.air": {
      "profile": "fields/1",
      "input": {"type":"object","properties":{},"required":[]},
      "result": {
        "type": "object",
        "properties": {"v":{"type":"number"},"at":{"type":"string"},"q":{"type":"string"},"src":{"type":"string"}},
        "required": ["v","at","q"]
      },
      "measurements": {
        "v": {"quantity":"pm2.5-mass-concentration","unit":"ug/m3","timeField":"at","qualityField":"q","originField":"src","defaultOrigin":"sensor-verified"}
      }
    },
    "sample.pipe": {
      "profile": "fields/1",
      "input": {"type":"object","properties":{},"required":[]},
      "result": {
        "type": "object",
        "properties": {"p":{"type":"number"},"f":{"type":"number"},"at":{"type":"string"},"pq":{"type":"string"},"fq":{"type":"string"},"ps":{"type":"string"},"fs":{"type":"string"}},
        "required": ["p","f","at","pq","fq"]
      },
      "measurements": {
        "p": {"quantity":"pressure","unit":"bar","reference":"gauge","timeField":"at","qualityField":"pq","originField":"ps","defaultOrigin":"sensor-verified"},
        "f": {"quantity":"volume-flow","unit":"L/min","timeField":"at","qualityField":"fq","originField":"fs","defaultOrigin":"sensor-verified"}
      }
    }
  }
}
```

Compare all decoded names, profile identifiers and revision strings exactly. Use descriptions only on the connection where the revision was mutually advertised and its requirements were met. Discard them on disconnect. A plain query still gets a names-only reply. A known-compatible legacy peer can use its existing summary contract without descriptions. A names-only initial reply from an unfamiliar B does not make it eligible for tasks.

### Refreshing the list on one connection

Under the proposed refresh rule in [RFC-0002](https://github.com/madang-io/doran/pull/39), replace the list and descriptions together on each valid matching reply. For example, after the exchange above, A sends a second query without repeating its startup fields.

```json
{"type":"capabilities.request","requestId":"q-2"}
```

```json
{"type":"capabilities.response","requestId":"q-2","capabilities":["summarize","sample.pipe"]}
```

Both peers still support the same extension revision. A can use the independently known summary contract if permitted. A can no longer rely on the earlier pipe description, even though `sample.pipe` is still listed. It also drops `sample.air` from the advertised list. To obtain descriptions again under this proposal, A starts a fresh connection and repeats the initial exchange. This adds a connection and a discovery exchange but avoids using stale units or field mappings.

## 3. Reading a description

1. **Validate the whole message.** Apply the existing JSON profile even inside unknown fields. Duplicate member names or any other profile violation invalidate the entire message. A waits for a valid reply matching the outstanding request ID and response kind.
2. **Look up the exact advertised name.** A description cannot add a capability. Ignore entries outside `capabilities`. A missing or non-object map supplies no usable descriptions. An unknown profile or invalid entry affects only that capability after whole-message validation. Do not guess an unfamiliar contract. An independently known baseline remains available if compatible and permitted.
3. **Check the shapes.** Each description requires `profile`, `input` and `result`. In `fields/1`, both `input` and `result` have exactly three schema keys. `type` is `"object"`. `properties` maps nonempty field names to a single `type` of `"string"` or `"number"`. `required` lists distinct names declared in `properties`. Empty maps and lists are valid. Reject unsupported schema keywords. Never fetch a schema. This is a small, flat grammar.
4. **Bind values.** Use required fields and their declared types to place supplied values. If two fields could take the same input and A cannot tell which is intended, withhold the task. Send only declared fields. Validate every required field and the types of all present declared fields. Do not coerce `null`, booleans or numeric strings into numbers. Ignore extra result fields after JSON validation.
5. **Respect the task outcome.** B still checks the envelope, capability support and then the supported input. Match replies by ID and expected type. On rejection, read `error.code` without applying the success schema. A malformed success leaves the request pending. A valid success may still contain a reading that local policy disallows. Advertising support grants no permission to send input, execute work or disclose results.

## 4. Three worked examples

### 4.1. Text summarization

A has one approved passage. The only required input string determines the key to send. The only required result string determines the key to read. The existing `summarize` contract still requires `text` in both places. A conflicting description cannot change it.

```json
{"type":"task.request","requestId":"t-1","capability":"summarize","input":{"text":"We agreed to meet on Friday."}}
```

```json
{"type":"task.response","requestId":"t-1","status":"succeeded","result":{"text":"The meeting is on Friday."}}
```

### 4.2. Simulated PM2.5

A looks for the requested quantity and unit in `measurements`. The matching numeric field is `v`. No input fields are needed, so A sends an empty object. The metadata points to the observation time and quality fields.

```json
{"type":"task.request","requestId":"t-2","capability":"sample.air","input":{}}
```

```json
{"type":"task.response","requestId":"t-2","status":"succeeded","result":{"v":12.4,"at":"2026-12-13T08:00:00Z","q":"good"}}
```

A reads `12.4` in `ug/m3`. The absent `src` inherits the advertised origin. That claim alone cannot establish sensor identity.

### 4.3. Case 101 with two measurements

A requires gauge pressure in `bar` and volume flow in `L/min`. It checks each quantity, unit and required reference before polling. If the reference is missing, unknown or absolute, A withholds this request even when the pressure unit matches.

```json
{"type":"task.request","requestId":"t-3","capability":"sample.pipe","input":{}}
```

```json
{"type":"task.response","requestId":"t-3","status":"succeeded","result":{"p":2.41,"f":3.86,"at":"2026-12-13T08:00:00Z","pq":"good","fq":"good","fs":"derived"}}
```

[Case 101](https://github.com/madang-io/doran/issues/26#issuecomment-7667448695) motivates checking each value separately. The two values share an observation time. Only flow overrides its origin. With independent evidence for pressure, the policy below permits the `2.41 bar` gauge reading and excludes the derived `3.86 L/min` flow. A task requiring both verified values cannot use this pair.

## 5. Proposed measurement checks

For each measured number, `measurements` maps its result key to a quantity and unit, an optional reference, a default origin and three field names. `timeField` and `qualityField` must name required string properties. `originField` must name an optional string property for that measurement. Require an unambiguous mapping to declared properties. If A cannot verify the required meaning before polling, it must withhold the dependent task. When facts arrive only in the result, check them before use.

These synthetic cases use one example caller policy. At `2026-12-13T08:00:30Z`, accept an observation only if its age is between 0 and 60 seconds inclusive, its quality is `good`, its effective origin is `sensor-verified` and independent evidence covers that sensor and reading. A gateway's identity alone is insufficient under this policy. See [the trust discussion](https://github.com/madang-io/doran/issues/28). The time window and labels are local choices.

Each row starts from a fresh, good reading with a `sensor-verified` default and independent evidence, except where stated. For the flow rows, vary `fs` in section 4.3. Only an absent override inherits the default.

Check the negotiated result schema before completing the request. An explicit `"fs": null` leaves it pending for a valid reply. A string such as `"derived"` passes the type check. With all other fields valid, that success completes the request even if local policy excludes the flow reading. The caller can then send its next request under the [one-outstanding-request proposal](https://github.com/madang-io/doran/pull/42).

| Case | Expected decision |
| --- | --- |
| Flow `3.86`, `fs` absent | Use the verified measurement. |
| Same flow, `fs` is `gateway-reported`, only gateway evidence | Exclude from verified use. |
| Same flow, `fs` is `derived` | Exclude flow. Assess pressure independently. |
| Same flow, `fs` is `unknown` or an empty string | Do not inherit the default. Exclude flow. |
| Same flow, `fs` is `null` | Wrong type. The success is malformed and remains unresolved. |
| PM2.5 as in section 4.2, with independent evidence | Use the reading. |
| Same PM2.5, no independent evidence | Exclude despite the origin label. |
| Same PM2.5, `q` is `uncertain` or `bad` | Exclude despite freshness. |
| Same PM2.5, time is `2026-12-13T07:59:29Z`, unknown or in the future | Do not use as current. |
| Required numeric field missing | Malformed success. Never substitute zero. |
| Valid measured zero, all checks pass | Use zero. |

## 6. Cost and independent review

For [#31](https://github.com/madang-io/doran/issues/31), count UTF-8 bytes before LF, with no whitespace outside strings. These are example sizes, not proposed limits.

| Message | Bytes | Comparison |
| --- | ---: | --- |
| Discovery response with the three names and startup fields only | 175 | Omit `capabilityDescriptions`. |
| Same response describing only summary and air | 827 | Adds 652 bytes. |
| Full response in section 2 | 1,461 | Adds 1,286 bytes over names and startup fields. |
| Air task response | 122 | Adds 39 bytes over the same response with just `v`. |
| Pipe task response | 159 | Adds 67 bytes over the same response with just `p` and `f`. |

A review can begin with these checks.

- Give two independently written requesters the same inputs, policy and discovery reply. Rename `v` to `reading` in the schema, required list, metadata key and result. Both should still report the same quantity, unit and value. Neither should infer meaning from the field name.
- Compare the transmitted requests and all decisions in section 5. Repeat with a missing description, unsupported profile, incorrect unit and unadvertised capability. Withhold the affected unfamiliar task. A known baseline summary must still work.
- Check a names-only legacy requester against a compatible executor. Repeat discovery after reconnecting without extension support. No previous description may authorize a new dynamic call.

**Open for joint review.** Do these cases distinguish provenance, quality and freshness well enough? Which decisions require a shared measurement profile, and which also apply outside measurements? Consider origin and quality separately. Implementation, independent cross-tests, hardware and [event subscriptions](https://github.com/madang-io/doran/issues/12) remain separate work.
