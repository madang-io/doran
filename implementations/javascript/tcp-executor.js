import { createServer } from "node:net";
import { handleRequest } from "./executor.js";
import { receiveFrames } from "./framing.js";

const utf8 = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });

// This is the initial RFC-0001 parser. The strict JSON profile can replace
// this one function without changing framing or capability dispatch.
function decodeFrame(frame) {
  try {
    return JSON.parse(utf8.decode(frame));
  } catch (error) {
    if (error instanceof SyntaxError || error instanceof TypeError) return undefined;
    throw error;
  }
}

async function serve(socket) {
  for await (const frame of receiveFrames(socket)) {
    const response = handleRequest(decodeFrame(frame));
    if (response === undefined) continue;
    const wire = JSON.stringify(response) + "\n";
    await new Promise((resolve, reject) => {
      socket.write(wire, (error) => error ? reject(error) : resolve());
    });
  }
  socket.end();
}

const server = createServer({ allowHalfOpen: true }, (socket) => {
  server.close();
  serve(socket).catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
    socket.destroy();
  });
});
server.maxConnections = 1;
server.on("error", (error) => {
  console.error(error.message);
  process.exitCode = 1;
});
server.listen(0, "127.0.0.1", () => console.log(server.address().port));
