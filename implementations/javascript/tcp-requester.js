import { once } from "node:events";
import { createConnection } from "node:net";
import { pathToFileURL } from "node:url";

import { receiveFrames } from "./framing.js";
import { decodeFrame } from "./json-profile.js";

const PASSAGE = "회의는 금요일이다. 안건은 도란의 첫 통신 규칙이다.";
const object = (value) => value !== null && typeof value === "object" && !Array.isArray(value);

function matches(reply, request) {
  if (reply.requestId !== request.requestId) return false;
  if (request.type === "capabilities.request") {
    return reply.type === "capabilities.response" && Array.isArray(reply.capabilities)
      && reply.capabilities.every((entry) => typeof entry === "string");
  }
  if (reply.type !== "task.response") return false;
  if (reply.status === "rejected") {
    return !Object.hasOwn(reply, "result") && object(reply.error)
      && typeof reply.error.code === "string"
      && (!Object.hasOwn(reply.error, "message") || typeof reply.error.message === "string");
  }
  return reply.status === "succeeded" && !Object.hasOwn(reply, "error") && object(reply.result)
    && (request.capability !== "summarize" || typeof reply.result.text === "string");
}

export async function exchange(connection, frames, request) {
  await new Promise((resolve, reject) => {
    connection.write(JSON.stringify(request) + "\n", (error) => error ? reject(error) : resolve());
  });
  // A single iterator serves the whole connection. Calling return() when one
  // request completes would discard any remaining frames in the same chunk.
  for (;;) {
    const { done, value } = await frames.next();
    if (done) throw new Error(`Connection closed with request ${request.requestId} unresolved`);
    const reply = decodeFrame(value);
    if (reply && matches(reply, request)) return reply;
  }
}

export async function* run(connection) {
  const frames = receiveFrames(connection);
  try {
    const capabilities = await exchange(connection, frames, {
      type: "capabilities.request", requestId: "q-01",
    });
    if (!capabilities.capabilities.includes("summarize")) {
      throw new Error("Peer did not advertise summarize");
    }
    yield capabilities;

    const summary = await exchange(connection, frames, {
      type: "task.request", requestId: "t-01", capability: "summarize", input: { text: PASSAGE },
    });
    if (summary.status !== "succeeded") throw new Error(`Summary rejected: ${summary.error.code}`);
    yield summary;

    const translation = await exchange(connection, frames, {
      type: "task.request", requestId: "t-02",
      capability: "translate", input: { text: PASSAGE, targetLanguage: "en" },
    });
    if (translation.status !== "rejected" || translation.error.code !== "unsupported_capability") {
      throw new Error("Expected translation to be rejected with unsupported_capability");
    }
    yield translation;
  } finally {
    await frames.return();
  }
}

async function main(args) {
  if (args.length !== 2 || args[0] !== "--port" || !/^\d+$/.test(args[1])
      || Number(args[1]) < 1 || Number(args[1]) > 65535) {
    throw new Error("Usage: node tcp-requester.js --port PORT (1-65535)");
  }
  const socket = createConnection({ host: "127.0.0.1", port: Number(args[1]) });
  socket.setTimeout(5000, () => socket.destroy(new Error("Loopback connection timed out")));
  try {
    await once(socket, "connect");
    for await (const reply of run(socket)) console.log(JSON.stringify(reply));
  } finally {
    socket.destroy();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main(process.argv.slice(2)).catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
