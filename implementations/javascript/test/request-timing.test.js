import assert from "node:assert/strict";
import { test } from "node:test";
import { run } from "../tcp-requester.js";

const reply = (requestId, fields) => JSON.stringify({
  type: requestId.startsWith("q") ? "capabilities.response" : "task.response",
  requestId, ...fields,
}) + "\n";
const caps = reply("q-01", { capabilities: ["summarize"] });
const early = reply("t-01", { status: "succeeded", result: { text: "early" } });
const actual = reply("t-01", { status: "succeeded", result: { text: "actual" } });
const reject = reply("t-02", { status: "rejected", error: { code: "unsupported_capability" } });

async function session(...reads) {
  let sent = 0;
  const conn = {
    write(_line, done) { sent++; done(); },
    async *[Symbol.asyncIterator]() {
      for (const [expectedSent, chunk] of reads) {
        assert.equal(sent, expectedSent);
        yield Buffer.from(chunk);
      }
    },
  };
  const replies = [];
  for await (const item of run(conn)) replies.push(item);
  return replies;
}

test("a reply read before the request cannot resolve it at EOF", async () => {
  await assert.rejects(session([1, caps + early]), /t-01 unresolved/);
});

test("use the later matching reply", async () => {
  const replies = await session([1, caps + early], [2, actual], [3, reject]);
  assert.equal(replies[1].result.text, "actual");
});

test("a frame begun before the request stays ineligible", async () => {
  const replies = await session([1, caps + early.slice(0, -1)], [2, "\n" + actual], [3, reject]);
  assert.equal(replies[1].result.text, "actual");
});

test("keep a valid match after an unmatched reply in the same read", async () => {
  const replies = await session([1, early + caps], [2, caps + actual.slice(0, 7)],
    [2, actual.slice(7)], [3, reject]);
  assert.equal(replies[1].result.text, "actual");
});
