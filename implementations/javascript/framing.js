/** Yield only complete LF-delimited frames, without decoding partial UTF-8. */
export async function* receiveFrames(chunks) {
  let pieces = [];
  for await (const chunk of chunks) {
    let start = 0;
    for (let end = chunk.indexOf(0x0a); end !== -1; end = chunk.indexOf(0x0a, start)) {
      const last = chunk.subarray(start, end);
      const frame = pieces.length ? Buffer.concat([...pieces, last]) : last;
      pieces = [];
      start = end + 1;
      yield frame;
    }
    if (start < chunk.length) pieces.push(chunk.subarray(start));
  }
}
