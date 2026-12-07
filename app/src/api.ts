import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import type {
  Computing,
  EnvelopeBriefPayload,
  EnvelopeCampaignPayload,
  EnvelopeCapabilitiesPayload,
  EnvelopeChangesPayload,
  EnvelopeExplainPayload,
  EnvelopeHomePayload,
  EnvelopeSegmentsPayload,
  EnvelopeTrackRecordPayload,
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

export type Answer<E> =
  | { kind: "fresh"; env: E }
  | { kind: "stale"; env: E; job: Job }
  | { kind: "computing"; job: Job }
  | { kind: "failed"; say: Say; job: Job }
  | { kind: "refused"; status: number; say: Say | null };

export type HomeAnswer = Answer<EnvelopeHomePayload>;
export type BriefAnswer = Answer<EnvelopeBriefPayload>;
export type ChangesAnswer = Answer<EnvelopeChangesPayload>;
export type CampaignAnswer = Answer<EnvelopeCampaignPayload>;
export type SegmentsAnswer = Answer<EnvelopeSegmentsPayload>;
export type TrackRecordAnswer = Answer<EnvelopeTrackRecordPayload>;
export type ReadinessAnswer = Answer<EnvelopeCapabilitiesPayload>;
export type ExplainAnswer = Answer<EnvelopeExplainPayload>;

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

function parseAnswer<E>(reply: Reply, holds: (data: Record<string, unknown>) => boolean): Answer<E> {
  const data = dataOf(reply.body);
  if (reply.status === 200 && data && holds(data)) {
    return { kind: "fresh", env: reply.body as E };
  }
  if (reply.status === 202 && data?.state === "stale") {
    const stale = data as unknown as StaleAnswer;
    return { kind: "stale", env: stale.answer as E, job: stale.job };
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

export const parseHome = (reply: Reply): HomeAnswer =>
  parseAnswer(reply, (data) => Array.isArray(data.campaigns));

export const parseBrief = (reply: Reply): BriefAnswer =>
  parseAnswer(reply, (data) => Array.isArray(data.items) && Array.isArray(data.follow_ups));

export const parseChanges = (reply: Reply): ChangesAnswer =>
  parseAnswer(
    reply,
    (data) => Array.isArray(data.campaigns) && Array.isArray(data.drivers) && Array.isArray(data.summary),
  );

export const parseCampaign = (reply: Reply): CampaignAnswer =>
  parseAnswer(reply, (data) => Array.isArray(data.horizons) && Array.isArray(data.figures));

export const parseSegments = (reply: Reply): SegmentsAnswer =>
  parseAnswer(reply, (data) => Array.isArray(data.cuts));

export const parseTrackRecord = (reply: Reply): TrackRecordAnswer =>
  parseAnswer(reply, (data) => "by_made_at" in data && "by_size" in data);

export const parseReadiness = (reply: Reply): ReadinessAnswer =>
  parseAnswer(reply, (data) => Array.isArray(data.capabilities));

export const parseExplain = (reply: Reply): ExplainAnswer =>
  parseAnswer(reply, (data) => typeof data.headline === "object" && Array.isArray(data.because));

export type Verdict = "approved" | "rejected";

export interface DecisionInput {
  id: string;
  verdict: Verdict;
  note?: string;
}

export type Decided =
  | { kind: "recorded"; verdict: Verdict }
  | { kind: "queued"; job: Job }
  | { kind: "refused"; status: number; say: Say | null };

export function parseDecision(reply: Reply): Decided {
  const data = dataOf(reply.body);
  if (reply.status === 200 && (data?.verdict === "approved" || data?.verdict === "rejected")) {
    return { kind: "recorded", verdict: data.verdict };
  }
  if (reply.status === 202 && data && typeof data.id === "string") {
    return { kind: "queued", job: data as unknown as Job };
  }
  return { kind: "refused", status: reply.status, say: sayOf(reply.body) };
}

export type Settled =
  | { kind: "pending" }
  | { kind: "done" }
  | { kind: "failed"; say: Say }
  | { kind: "refused"; status: number; say: Say | null };

export function parseJob(reply: Reply): Settled {
  const data = dataOf(reply.body);
  if (reply.status === 200 && data) {
    if (data.state === "done") return { kind: "done" };
    if (data.state === "queued" || data.state === "running") return { kind: "pending" };
    const say = data.state === "failed" ? sayOf({ data: data.say }) : null;
    if (say) return { kind: "failed", say };
  }
  return { kind: "refused", status: reply.status, say: sayOf(reply.body) };
}

export const loadJob = (id: string) => call({ route: "job", id });

export const decide = (decision: DecisionInput) => invoke<Reply>("decide", { decision });
