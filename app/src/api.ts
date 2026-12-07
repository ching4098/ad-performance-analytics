import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import type {
  Computing,
  EnvelopeHomePayload,
  Failed,
  Job,
  Say,
  StaleAnswer,
} from "../generated/contract";
import type { Material, Startup } from "./startup";

export type Day = string;

export type Route =
  | { route: "hello" }
  | { route: "home"; as_of?: Day; limit?: number; offset?: number }
  | { route: "campaign"; id: string; as_of?: Day }
  | { route: "segments"; campaign: string; as_of?: Day }
  | { route: "readiness"; as_of?: Day }
  | { route: "recommendations"; as_of?: Day; limit?: number }
  | { route: "changes"; as_of?: Day; since?: Day }
  | { route: "track_record"; as_of?: Day }
  | { route: "why"; estimate_id: string }
  | { route: "jobs" }
  | { route: "job"; id: string };

export interface Reply {
  status: number;
  body: unknown;
}

export type CallError =
  | { kind: "not_running" }
  | { kind: "unreachable"; detail: string; refused: boolean }
  | { kind: "unreadable"; detail: string };

export function isCallError(value: unknown): value is CallError {
  return typeof value === "object" && value !== null && "kind" in value;
}

export async function call(route: Route): Promise<Reply> {
  return invoke<Reply>("call", { route });
}

export const startupState = () => invoke<Startup>("startup_state");
export const beginStartup = (retry: boolean) => invoke<void>("begin_startup", { retry });
export const windowMaterial = () => invoke<Material>("material");
export const onStartup = (handler: (next: Startup) => void) =>
  listen<Startup>("startup", (event) => handler(event.payload));

export type HomeAnswer =
  | { kind: "fresh"; env: EnvelopeHomePayload }
  | { kind: "stale"; env: EnvelopeHomePayload; job: Job }
  | { kind: "computing"; job: Job }
  | { kind: "failed"; say: Say; job: Job }
  | { kind: "refused"; status: number; say: Say | null };

function dataOf(body: unknown): Record<string, unknown> | null {
  if (typeof body !== "object" || body === null) return null;
  const data = (body as { data?: unknown }).data;
  return typeof data === "object" && data !== null ? (data as Record<string, unknown>) : null;
}

function sayOf(body: unknown): Say | null {
  const data = dataOf(body);
  return data && typeof data.text === "string" && typeof data.code === "string"
    ? (data as unknown as Say)
    : null;
}

export function parseHome(reply: Reply): HomeAnswer {
  const data = dataOf(reply.body);
  if (reply.status === 200 && data && Array.isArray(data.campaigns)) {
    return { kind: "fresh", env: reply.body as EnvelopeHomePayload };
  }
  if (reply.status === 202 && data?.state === "stale") {
    const stale = data as unknown as StaleAnswer;
    return { kind: "stale", env: stale.answer as EnvelopeHomePayload, job: stale.job };
  }
  if (reply.status === 202 && data?.state === "computing") {
    return { kind: "computing", job: (data as unknown as Computing).job };
  }
  if (reply.status === 500 && data?.state === "failed") {
    const failed = data as unknown as Failed;
    return { kind: "failed", say: failed.say, job: failed.job };
  }
  return { kind: "refused", status: reply.status, say: sayOf(reply.body) };
}
