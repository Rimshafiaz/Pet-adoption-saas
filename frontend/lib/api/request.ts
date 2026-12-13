import { toQuery, type QueryParams } from "@/lib/api/query";
import { env } from "@/lib/env";

export type ValidationIssue = { loc: (string | number)[]; msg: string; type?: string };

type ErrorDetail = string | ValidationIssue[] | null;

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly detail: ErrorDetail,
    fallbackMessage = `Request failed with status ${status}`,
  ) {
    super(
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((issue) => issue.msg).join("; ")
          : fallbackMessage,
    );
    this.name = "ApiError";
  }
}

type RequestOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  query?: QueryParams;
  token?: string;
  cache?: RequestCache;
};

const NOT_JSON = Symbol("not JSON");

function parseJson(text: string): unknown {
  if (text === "") return NOT_JSON;
  try {
    return JSON.parse(text);
  } catch {
    return NOT_JSON;
  }
}

function isValidationIssue(value: unknown): value is ValidationIssue {
  return (
    typeof value === "object" &&
    value !== null &&
    "msg" in value &&
    typeof value.msg === "string" &&
    "loc" in value &&
    Array.isArray(value.loc)
  );
}

function errorDetail(payload: unknown): ErrorDetail {
  if (typeof payload !== "object" || payload === null || !("detail" in payload)) return null;
  const { detail } = payload;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0 && detail.every(isValidationIssue)) return detail;
  return null;
}

function statusLabel(response: Response): string {
  return response.statusText ? `${response.status} ${response.statusText}` : `${response.status}`;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {};
  let body: BodyInit | undefined;
  if (options.body instanceof FormData) {
    body = options.body;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }
  if (options.token) headers.Authorization = `Bearer ${options.token}`;

  let response: Response;
  try {
    response = await fetch(`${env.apiUrl}${path}${toQuery(options.query ?? {})}`, {
      method: options.method ?? "GET",
      headers,
      body,
      cache: options.cache,
    });
  } catch (error) {
    if (error instanceof TypeError) throw new ApiError(0, null, "Could not reach the server");
    throw error;
  }

  if (response.status === 204) return undefined as T;
  const text = await response.text();
  const payload = parseJson(text);

  if (!response.ok) {
    throw new ApiError(
      response.status,
      errorDetail(payload),
      `Request failed (${statusLabel(response)})`,
    );
  }
  if (text === "") return undefined as T;
  if (payload === NOT_JSON) {
    throw new ApiError(response.status, null, "Unexpected response from the server");
  }
  return payload as T;
}
