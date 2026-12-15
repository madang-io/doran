# Which readings can a requester use?

[Case 101 in #26](https://github.com/madang-io/doran/issues/26#issuecomment-7667448695)
compares two identical flow values with different evidence. These fictional examples
apply one caller policy to that pair and to PM2.5 in [the RFC-0003 draft](https://github.com/madang-io/doran/pull/40).
They leave the core protocol and the choice of vocabulary open.

Run `python3 -B examples/test_measurement_cases.py -v` from the repository root
with Python 3.12. This example needs no device, model or network.

## Reading the shared cases

Each row of [measurement_cases.json](measurement_cases.json) stands alone.
Assume a permitted poll, a mutually supported profile and a matching success
envelope. Use the named profile to interpret the decoded `result`. The
`evidence` list identifies quantities with independent evidence for this reading.
It is local input to the example. Nothing the sender writes can add to it.

1. Before polling, compare the requested quantity, unit and any required
   reference in `needs` with the description. A pressure request for gauge bar
   cannot use absolute bar. The runner exercises these checks separately.
2. Check all required keys and types. A malformed success leaves the request
   pending, even if one value looks usable. Only an absent origin override
   inherits the default. An explicit null here violates the declared string type.
3. For a valid result, evaluate each quantity independently. Use the fixed UTC
   clock, inclusive age range from zero to 60 seconds, quality, origin and
   evidence in the fixture. Compare the resulting map, including any measured
   zero, with `expected.usable`. Missing entries stay unavailable.

For example, `derived-override` keeps the gauge pressure of 2.41 bar and
excludes the flow of 3.86 L/min. A caller needing **both** cannot use that
pair. Renaming the PM2.5 key leaves its meaning unchanged.

The Python example also checks a fresh names-only summary exchange with the
existing Python functions. It assumes valid descriptions and tests selected
decisions. Negotiation, evidence verification, a full schema validator and
interoperability between independent requesters remain open.
