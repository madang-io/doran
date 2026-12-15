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
python3 tests/conformance/check_json_profile.py tests/conformance/fixtures/json-profile.json node implementations/javascript/tcp-executor.js
```

This suite checks executor behavior. Requester response validation is checked
separately. Transport limits are outside the scope of these cases.

## JSON profile follow-up cases

`fixtures/json-profile-followup.json` adds executor cases for a leading
UTF-8 BOM, exact decoded protocol strings and binary64 underflow. The same
executor cases can run against any single-session TCP executor. The Python
requester checks include an unmatched decomposed ID followed by an escaped
spelling of the exact ID. They do not establish requester coverage in other
languages.

```sh
python3 tests/conformance/check_json_profile_followup.py --executor python3 implementations/python/executor.py
python3 tests/conformance/check_json_profile_followup.py --executor path/to/rust/executor
python3 tests/conformance/check_json_profile_followup.py --executor node implementations/javascript/tcp-executor.js
python3 tests/conformance/check_json_profile_followup.py --python-requester-dir implementations/python
```

The Protocol conformance workflow runs both executor suites, the Python
requester checks and the baseline exchanges on a Linux runner.

## Desktop measurements

[Run the message benchmark](BENCHMARKS.md) to compare encoded sizes,
Python decode times and traced receiver allocations. These are exploratory
measurements. The conformance tests enforce no performance target.
