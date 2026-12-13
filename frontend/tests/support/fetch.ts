import type { TestContext } from "node:test";

export type RecordedCall = { url: string; init: RequestInit; headers: Record<string, string> };

type Responder = (call: RecordedCall) => Response | Promise<Response>;

function replaceFetch(t: TestContext, implementation: typeof fetch) {
  const original = globalThis.fetch;
  globalThis.fetch = implementation;
  t.after(() => {
    globalThis.fetch = original;
  });
}

export function mockFetch(t: TestContext, respond: Responder): RecordedCall[] {
  const calls: RecordedCall[] = [];
  replaceFetch(t, async (input, init = {}) => {
    const call = { url: String(input), init, headers: { ...(init.headers as Record<string, string>) } };
    calls.push(call);
    return respond(call);
  });
  return calls;
}

export function failFetch(t: TestContext, error: unknown) {
  replaceFetch(t, async () => {
    throw error;
  });
}

export function jsonResponse(status: number, body: unknown, statusText = ""): Response {
  return new Response(JSON.stringify(body), {
    status,
    statusText,
    headers: { "Content-Type": "application/json" },
  });
}
