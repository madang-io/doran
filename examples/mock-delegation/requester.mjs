/** One loopback request with a local deadline, not a protocol timeout. */
import { once } from "node:events";
import { createConnection } from "node:net";
import { parseArgs } from "node:util";
import { exchange } from "../../implementations/javascript/tcp-requester.js";
import { receiveFrames } from "../../implementations/javascript/framing.js";

async function requestTask(port, waitMs, request) {
  const deadline = performance.now() + waitMs;
  const timeout = { outcome: "unconfirmed", reason: "deadline", requestId: request.requestId };
  const disconnected = {
    outcome: "unconfirmed", reason: "connection_ended", requestId: request.requestId,
  };
  const connectWait = new AbortController();
  const socket = createConnection({ host: "127.0.0.1", port });
  const frames = receiveFrames(socket);
  let timer;
  const expires = new Promise((resolve) => {
    timer = setTimeout(() => resolve(timeout), Math.max(0, Math.ceil(deadline - performance.now())));
  });
  const exchangeOnce = (async () => {
    try {
      await once(socket, "connect", { signal: connectWait.signal });
      if (performance.now() >= deadline) return timeout;
      const reply = await exchange(socket, frames, request);
      if (performance.now() >= deadline) return timeout;
      return { outcome: reply.status, reply };
    } catch {
      return performance.now() >= deadline ? timeout : disconnected;
    }
  })();

  try {
    return await Promise.race([exchangeOnce, expires]);
  } finally {
    clearTimeout(timer);
    connectWait.abort();
    socket.destroy();
    await exchangeOnce;  // Settle the one read after closing; never retry it.
  }
}

function intOption(value, label, max) {
  if (!/^\d+$/.test(value ?? "") || Number(value) < 1 || Number(value) > max) {
    throw new Error(`--${label} must be an integer from 1 to ${max}`);
  }
  return Number(value);
}

try {
  const { values } = parseArgs({
    options: {
      port: { type: "string" },
      "wait-ms": { type: "string", default: "1000" },
      capability: { type: "string", default: "summarize" },
      text: { type: "string", default: "The meeting is on Friday." },
    },
  });
  const port = intOption(values.port, "port", 65535);
  const waitMs = intOption(values["wait-ms"], "wait-ms", 60000);
  const result = await requestTask(port, waitMs, {
    type: "task.request", requestId: "task-1", capability: values.capability,
    input: { text: values.text },
  });
  console.log(JSON.stringify(result));
  if (result.outcome === "unconfirmed") process.exitCode = 1;
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
