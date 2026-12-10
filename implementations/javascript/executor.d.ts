export interface CapabilitiesResponse {
  type: "capabilities.response";
  requestId: string;
  capabilities: string[];
}

export type TaskResponse =
  | { type: "task.response"; requestId: string; status: "succeeded"; result: { text: string } }
  | { type: "task.response"; requestId: string; status: "rejected"; error: { code: "unsupported_capability" } };

export type DoranResponse = CapabilitiesResponse | TaskResponse;

export declare function handleRequest(request: unknown): DoranResponse | undefined;
