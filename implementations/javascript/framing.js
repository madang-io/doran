/** Yield only complete LF-delimited frames, without decoding partial UTF-8. */
export async function* receiveFrames(chunks, scope = () => undefined) {
  let pieces = [];
  let lineScope;
  for await (const chunk of chunks) {
    // A yield may pause this read while the caller starts its next request.
    const readScope = scope();
    if (!pieces.length) lineScope = readScope;
    let start = 0;
    for (let end = chunk.indexOf(0x0a); end !== -1; end = chunk.indexOf(0x0a, start)) {
      const startedIn = lineScope;
      lineScope = readScope;
      const last = chunk.subarray(start, end);
      start = end + 1;
      if (startedIn !== scope()) {
        pieces = [];
        continue;
      }
      const frame = pieces.length ? Buffer.concat([...pieces, last]) : last;
      pieces = [];
      yield frame;
    }
    if (start < chunk.length) pieces.push(chunk.subarray(start));
  }
}
