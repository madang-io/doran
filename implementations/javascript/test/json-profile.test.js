import assert from "node:assert/strict";
import test from "node:test";
import { decodeFrame } from "../json-profile.js";

const decode = (text) => decodeFrame(Buffer.from(text, "utf8"));

test("names are scoped per object and decoded without normalization", () => {
  const parsed = decode(String.raw`{"a":[{"x":1},{"\u0078":2}],"\u00e9":1,"e\u0301":2}`);
  assert.deepEqual(parsed.a, [{ x: 1 }, { x: 2 }]);
  assert.equal(parsed["é"], 1);
  assert.equal(parsed["e\u0301"], 2);
  assert.equal(decode(String.raw`{"a":{"x":1,"\u0078" :2}}`), undefined);
});

test("quoted syntax and finite binary64 values retain their meaning", () => {
  const value = { text: 'quote " bracket } colon : 1e999', n: 3 };
  assert.deepEqual(decode(JSON.stringify(value)), value);
  assert.equal(decode('{"n":[1e999]}'), undefined);
  assert.equal(decode('{"n":1e-400}').n, 0);
  assert.equal(decodeFrame(Buffer.from([0xff])), undefined);
});
