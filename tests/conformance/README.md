# Shared DORAN JSON profile cases

`fixtures/json-profile.json` is the shared corpus. Each `wire_json` is the
exact message text to send, before adding the LF delimiter. Do not parse or
reserialize it before sending: that would erase cases such as duplicate names.
An `expected_request_id` of `null` means the executor must skip the message;
otherwise it must echo the decoded string in a valid capabilities response.
The runner follows each case with a valid control request on the same TCP
connection and checks that the executor still responds.

From the repository root:

```sh
python3 tests/conformance/check_json_profile.py tests/conformance/fixtures/json-profile.json python3 implementations/python/executor.py
python3 tests/conformance/check_json_profile.py tests/conformance/fixtures/json-profile.json path/to/rust/executor
# Once a Node.js executor exists, use the same fixture file:
python3 tests/conformance/check_json_profile.py tests/conformance/fixtures/json-profile.json node path/to/executor.js
```

The manual suite checks executor behavior. Keep it out of default CI until
the implementations adopt the profile. Requester response validation is
covered separately in the implementation integration tests. Transport limits
are outside the scope of the manual suite.
