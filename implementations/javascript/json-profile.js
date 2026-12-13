// Objects and arrays may nest this deep, counting the message object as 1.
export const MAX_DEPTH = 32;

const utf8 = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });

function validString(value) {
  for (const character of value) {
    const code = character.codePointAt(0);
    if ((code >= 0xd800 && code <= 0xdfff)
      || (code >= 0xfdd0 && code <= 0xfdef)
      || (code & 0xffff) >= 0xfffe) return false;
  }
  return true;
}

/** Decode a whole wire message before inspecting protocol fields. */
export function decodeFrame(frame) {
  try {
    const text = utf8.decode(frame);
    // Native JSON.parse enforces the grammar and preserves binary64 rounding.
    // Scan the original tokens as well because parsing loses duplicate names.
    const message = JSON.parse(text);
    if (message === null || typeof message !== "object" || Array.isArray(message)) return undefined;
    const tokens = /"(?:[^"\\]|\\[^])*"|[{}\[\]]|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
    const colon = /[ \t\r\n]*:/y;
    const stack = [];
    for (const match of text.matchAll(tokens)) {
      const token = match[0];
      if (token === "{" || token === "[") {
        stack.push(token === "{" ? new Set() : null);
        if (stack.length > MAX_DEPTH) return undefined;
      }
      else if (token === "}" || token === "]") stack.pop();
      else if (token[0] === '"') {
        const value = JSON.parse(token);
        if (!validString(value)) return undefined;
        // The scanner only visits validated JSON, so an ensuing colon
        // unambiguously marks this token as a member name.
        const names = stack.at(-1);
        colon.lastIndex = match.index + token.length;
        if (names && colon.test(text)) {
          if (names.has(value)) return undefined;
          names.add(value);
        }
      } else if (!Number.isFinite(Number(token))) return undefined;
    }
    return message;
  } catch (error) {
    if (error instanceof SyntaxError || error instanceof TypeError) return undefined;
    throw error;
  }
}
