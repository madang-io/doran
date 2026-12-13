import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Readable } from "node:stream";
import { test } from "node:test";

import { receiveFrames } from "../framing.js";
import { exchange, run } from "../tcp-requester.js";

const fixtures = JSON.parse(readFileSync(new URL(
  "../../../tests/conformance/fixtures/requester-responses.json", import.meta.url,
), "utf8"));

for (const { name, request, wire_replies: replies, partial_tail: tail = "", expected } of fixtures) {
  test(name, async () => {
    const wire = Buffer.from(replies.map((line) => line + "\n").join("") + tail);
    // Split at every byte to exercise incremental UTF-8 framing as well.
    const conn = Readable.from(Array.from(wire, (byte) => Buffer.from([byte])));
    const sent = [];
    conn.write = (line, done) => { sent.push(line); done(); };
    const discovery = request.type === "capabilities.request";
    const responses = discovery ? run(conn) : receiveFrames(conn);
    try {
      const pending = discovery
        ? responses.next().then(({ value }) => value)
        : exchange(conn, responses, request);
      if (expected === null) {
        await assert.rejects(pending, discovery
          ? /Peer did not advertise summarize/
          : /Connection closed .* unresolved/);
      } else {
        const reply = await pending;
        assert.equal(reply.requestId, request.requestId);
        for (const [key, value] of Object.entries(expected)) assert.deepEqual(reply[key], value);
      }
    } finally {
      await responses.return();
    }
    assert.deepEqual(sent, [JSON.stringify(request) + "\n"]);
  });
}
