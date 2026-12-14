"""Exercise the synthetic measurement decisions in the RFC-0003 draft offline."""

import copy
from datetime import datetime
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "implementations/python"))
from executor import respond
from requester import valid_response


DATA = json.loads(Path(__file__).with_name("measurement_cases.json").read_text(encoding="utf-8"))


def can_poll(discovery, name, needs):
    """Check the quantities we need in an otherwise well-formed, negotiated profile."""
    desc = discovery.get("capabilityDescriptions", {}).get(name, {})
    if name not in discovery["capabilities"] or desc.get("profile") != "fields/1":
        return False
    for quantity, constraints in needs.items():
        matches = [m for m in desc["measurements"].values() if m["quantity"] == quantity]
        if len(matches) != 1 or any(matches[0].get(k) != v for k, v in constraints.items()):
            return False
    return True


def fresh(at, policy):
    try:
        observed = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ")
        now = datetime.strptime(policy["now"], "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return 0 <= (now - observed).total_seconds() <= policy["maxAgeSeconds"]


def assess(description, result, evidence, policy):
    schema = description["result"]
    types = {"number": (int, float), "string": (str,)}
    if any(key not in result for key in schema["required"]):
        return {"decision": "pending"}
    for key, field in schema["properties"].items():
        if key in result and type(result[key]) not in types[field["type"]]:
            return {"decision": "pending"}

    usable = {}
    for key, meta in description["measurements"].items():
        origin = result.get(meta["originField"], meta["defaultOrigin"])
        if (origin == policy["origin"] and meta["quantity"] in evidence
                and result[meta["qualityField"]] == policy["quality"]
                and fresh(result[meta["timeField"]], policy)):
            usable[meta["quantity"]] = result[key]
    return {"decision": "valid", "usable": usable}


class MeasurementExamples(unittest.TestCase):
    def test_decisions(self):
        for case in DATA["cases"]:
            with self.subTest(case=case["id"]):
                desc = DATA["profiles"][case["profile"]]
                needs = {m["quantity"]: DATA["needs"][m["quantity"]]
                         for m in desc["measurements"].values()}
                discovery = {"capabilities": ["sample"], "capabilityDescriptions": {"sample": desc}}
                self.assertTrue(can_poll(discovery, "sample", needs))
                actual = assess(desc, case["result"], case["evidence"], DATA["policy"])
                self.assertEqual(actual, case["expected"])

    def test_check_before_polling(self):
        name = "sample.pipe"
        needs = {key: DATA["needs"][key] for key in ("pressure", "volume-flow")}
        desc = copy.deepcopy(DATA["profiles"]["pipe"])
        reply = {"capabilities": [name], "capabilityDescriptions": {name: desc}}
        self.assertTrue(can_poll(reply, name, needs))
        self.assertFalse(can_poll({**reply, "capabilities": []}, name, needs))
        self.assertFalse(can_poll({"capabilities": [name]}, name, needs))
        for key, value in (("reference", None), ("reference", "absolute"),
                           ("reference", "unknown"), ("unit", "Pa"), ("unit", None)):
            with self.subTest(key=key, value=value):
                changed = copy.deepcopy(reply)
                pressure = changed["capabilityDescriptions"][name]["measurements"]["p"]
                if value is None:
                    del pressure[key]
                else:
                    pressure[key] = value
                self.assertFalse(can_poll(changed, name, needs))
        desc["profile"] = "unknown"
        self.assertFalse(can_poll(reply, name, needs))

    def test_fresh_session_with_names_only(self):
        query = {"type": "capabilities.request", "requestId": "q"}
        names = respond(query)
        self.assertTrue(valid_response(names, query))
        self.assertIn("summarize", names["capabilities"])
        self.assertNotIn("capabilityDescriptions", names)
        self.assertFalse(can_poll(names, "sample.pipe", DATA["needs"]))
        task = {"type": "task.request", "requestId": "t", "capability": "summarize",
                "input": {"text": "We agreed to meet on Friday."}}
        reply = respond(task)
        self.assertTrue(valid_response(reply, task))
        self.assertEqual(reply["status"], "succeeded")


if __name__ == "__main__":
    unittest.main()
