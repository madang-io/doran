const SUMMARY = "금요일 회의에서 도란의 첫 통신 규칙을 논의한다.";

function isObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

/** Handle a decoded RFC-0001 request; return undefined for malformed requests. */
export function handleRequest(request) {
  if (!isObject(request) || typeof request.requestId !== "string" || request.requestId.length === 0) return undefined;
  const { type, requestId } = request;
  if (type === "capabilities.request") {
    return { type: "capabilities.response", requestId, capabilities: ["summarize"] };
  }
  if (type !== "task.request") return undefined;
  const { capability, input } = request;
  if (typeof capability !== "string" || !isObject(input)) return undefined;
  const response = { type: "task.response", requestId };
  if (capability !== "summarize") {
    return { ...response, status: "rejected", error: { code: "unsupported_capability" } };
  }
  if (typeof input.text !== "string") return undefined;
  return { ...response, status: "succeeded", result: { text: SUMMARY } };
}
