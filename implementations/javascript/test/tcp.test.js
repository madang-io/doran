import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createConnection } from "node:net";
import { createInterface } from "node:readline";
import test from "node:test";
import { fileURLToPath } from "node:url";

test("the loopback CLI replies after a half-close and exits", { timeout: 5000 }, async () => {
  const executor = fileURLToPath(new URL("../tcp-executor.js", import.meta.url));
  const child = spawn(process.execPath, [executor], { stdio: ["ignore", "pipe", "inherit"] });
  const closed = once(child, "close");
  let conn;
  try {
    const lines = createInterface({ input: child.stdout });
    const [line] = await Promise.race([
      once(lines, "line"),
      closed.then(([code]) => { throw new Error("executor exited before port announcement: " + code); }),
    ]);
    lines.close();
    const port = Number(line);
    assert.ok(Number.isInteger(port) && port > 0 && port <= 65535);
    conn = createConnection({ host: "127.0.0.1", port });
    const chunks = [];
    conn.on("data", (bytes) => chunks.push(bytes));
    await once(conn, "connect");
    const eof = once(conn, "end");
    // Malformed input and an unterminated trailing object produce no reply.
    conn.end('not json\n{"type":"capabilities.request","requestId":"q"}\n'
              + '{"type":"task.request","requestId":"t","capability":"translate","input":{}}\n'
              + '{"type":"capabilities.request","requestId":"unframed"}');
    await eof;
    const replies = Buffer.concat(chunks).toString("utf8").trimEnd().split("\n").map(JSON.parse);
    assert.deepEqual(replies, [
      { type: "capabilities.response", requestId: "q", capabilities: ["summarize"] },
      { type: "task.response", requestId: "t", status: "rejected",
        error: { code: "unsupported_capability" } },
    ]);
    assert.deepEqual(await closed, [0, null]);
  } finally {
    conn?.destroy();
    if (child.exitCode === null) child.kill();
  }
});
