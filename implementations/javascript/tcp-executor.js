import { createServer } from "node:net";
import { handleRequest } from "./executor.js";
import { receiveFrames } from "./framing.js";

import { decodeFrame } from "./json-profile.js";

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
