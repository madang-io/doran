import assert from "node:assert/strict";
import test from "node:test";
import { handleRequest } from "../executor.js";
import { receiveFrames } from "../framing.js";

test("RFC capability query, summarize, and unsupported capability", () => {
  assert.deepEqual(handleRequest({ type: "capabilities.request", requestId: "q" }), {
    type: "capabilities.response", requestId: "q", capabilities: ["summarize"],
  });
  const request = { type: "task.request", requestId: "t", capability: "summarize", input: { text: "회의" } };
  assert.deepEqual(handleRequest(request), {
    type: "task.response", requestId: "t", status: "succeeded",
    result: { text: "금요일 회의에서 도란의 첫 통신 규칙을 논의한다." },
  });
  assert.deepEqual(handleRequest({ ...request, capability: "translate", input: {} }), {
    type: "task.response", requestId: "t", status: "rejected",
    error: { code: "unsupported_capability" },
  });
});

test("ignores invalid message shapes", () => {
  for (const request of [null, [], { type: "capabilities.request", requestId: 1 }, {
    type: "task.request", requestId: "t", capability: "summarize", input: [],
  }]) assert.equal(handleRequest(request), undefined);
});

test("rejects empty request IDs and preserves non-empty opaque IDs", () => {
  assert.equal(handleRequest({ type: "capabilities.request", requestId: "" }), undefined);
  assert.equal(handleRequest({
    type: "task.request", requestId: "", capability: "summarize", input: { text: "sample" },
  }), undefined);
  const requestId = " ";
  assert.equal(handleRequest({ type: "capabilities.request", requestId }).requestId, requestId);
});

test("frames split UTF-8 and coalesced lines; ignores incomplete tail", async () => {
  const wire = Buffer.from('{"text":"회의"}\n{}\nunfinished');
  const split = wire.indexOf(Buffer.from("회")) + 1;
  const lines = [];
  for await (const frame of receiveFrames([wire.subarray(0, split), wire.subarray(split)])) {
    lines.push(frame.toString("utf8"));
  }
  assert.deepEqual(lines, ['{"text":"회의"}', '{}']);
});
