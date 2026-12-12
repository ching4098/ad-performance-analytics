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
  EnvelopeUploadsPayload,
  EnvelopeUploadPreview,
  Empty,
  Failed,
  Job,
  Reason,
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
  | { route: "job"; id: string }
  | { route: "uploads" };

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
  | { kind: "empty"; reason: Reason }
  | { kind: "refused"; status: number; say: Say | null };

export type HomeAnswer = Answer<EnvelopeHomePayload>;
export type BriefAnswer = Answer<EnvelopeBriefPayload>;
export type ChangesAnswer = Answer<EnvelopeChangesPayload>;
export type CampaignAnswer = Answer<EnvelopeCampaignPayload>;
export type SegmentsAnswer = Answer<EnvelopeSegmentsPayload>;
export type TrackRecordAnswer = Answer<EnvelopeTrackRecordPayload>;
export type ReadinessAnswer = Answer<EnvelopeCapabilitiesPayload>;
export type UploadsAnswer = Answer<EnvelopeUploadsPayload>;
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
  if (reply.status === 200 && data?.state === "empty") {
    return { kind: "empty", reason: (data as unknown as Empty).reason };
  }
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

export const parseUploads = (reply: Reply): UploadsAnswer =>
  parseAnswer(reply, (data) => Array.isArray(data.uploads));

export const parseExplain = (reply: Reply): ExplainAnswer =>
  parseAnswer(reply, (data) => typeof data.headline === "object" && Array.isArray(data.because));

export type Verdict = "approved" | "rejected";

export type DecisionVerdict = Verdict | "pending";

export type DecisionOutcome = "recorded" | "already_recorded";

export const ALREADY_RECORDED = "decision.already_recorded";

export interface DecisionInput {
  id: string;
  verdict: DecisionVerdict;
  note?: string;
}

export type Decided =
  | { kind: "recorded"; verdict: DecisionVerdict; outcome: DecisionOutcome }
  | { kind: "queued"; job: Job }
  | { kind: "refused"; status: number; say: Say | null };

export function parseDecision(reply: Reply): Decided {
  const data = dataOf(reply.body);
  if (
    reply.status === 200 &&
    (data?.verdict === "approved" || data?.verdict === "rejected" || data?.verdict === "pending")
  ) {
    return {
      kind: "recorded",
      verdict: data.verdict,
      outcome: data.outcome === "already_recorded" ? "already_recorded" : "recorded",
    };
  }
  if (reply.status === 202 && data && typeof data.id === "string") {
    return { kind: "queued", job: data as unknown as Job };
  }
  return { kind: "refused", status: reply.status, say: sayOf(reply.body) };
}

export type Settled =
  | { kind: "pending"; say: Say | null }
  | { kind: "done"; say: Say | null }
  | { kind: "failed"; say: Say }
  | { kind: "refused"; status: number; say: Say | null };

export function parseJob(reply: Reply): Settled {
  const data = dataOf(reply.body);
  if (reply.status === 200 && data) {
    if (data.state === "done") return { kind: "done", say: sayOf({ data: data.say }) };
    if (data.state === "queued" || data.state === "running") return { kind: "pending", say: sayOf({ data: data.say }) };
    const say = data.state === "failed" ? sayOf({ data: data.say }) : null;
    if (say) return { kind: "failed", say };
  }
  return { kind: "refused", status: reply.status, say: sayOf(reply.body) };
}

export const loadJob = (id: string) => call({ route: "job", id });

export const decide = (decision: DecisionInput) => invoke<Reply>("decide", { decision });

export interface Chosen {
  handle: string;
  name: string;
}

export type Rejection =
  | "missing"
  | "not_a_file"
  | "symlink"
  | "parent_segment"
  | "wrong_extension"
  | "too_large"
  | "unreadable"
  | "several";

export type UploadError =
  | { kind: "rejected"; reason: Rejection }
  | { kind: "unknown_handle" }
  | { kind: "not_previewed" }
  | { kind: "not_running" }
  | { kind: "unreachable"; detail: string; refused: boolean }
  | { kind: "unreadable"; detail: string };

export type Dropped = ({ kind: "chosen" } & Chosen) | { kind: "rejected"; reason: Rejection };

export type Overrides = Record<string, string>;

export const chooseExport = () => invoke<Chosen | null>("choose_export");
export type UploadPlatform = "auto" | "google_ads" | "meta" | "tiktok" | "amazon" | "generic";

export const previewUpload = (handle: string, overrides: Overrides, platform: UploadPlatform) =>
  invoke<Reply>("preview_upload", { handle, overrides, platform });
export const commitUpload = (handle: string) => invoke<Reply>("commit_upload", { handle });
export const discardUpload = (handle: string) => invoke<void>("discard_upload", { handle });
export const onUploadDropped = (handler: (dropped: Dropped) => void) =>
  listen<Dropped>("upload_dropped", (event) => handler(event.payload));
export const onUploadDrag = (handler: (over: boolean) => void) =>
  listen<boolean>("upload_drag", (event) => handler(event.payload));

export type Previewed =
  | { kind: "preview"; env: EnvelopeUploadPreview }
  | { kind: "refused"; status: number; say: Say | null };

export function parsePreview(reply: Reply): Previewed {
  const data = dataOf(reply.body);
  if (reply.status === 200 && data && typeof data.upload_id === "string" && Array.isArray(data.matched)) {
    return { kind: "preview", env: reply.body as EnvelopeUploadPreview };
  }
  return { kind: "refused", status: reply.status, say: sayOf(reply.body) };
}

export type Queued =
  | { kind: "queued"; job: Job }
  | { kind: "refused"; status: number; say: Say | null };

export function parseCommit(reply: Reply): Queued {
  const data = dataOf(reply.body);
  if (reply.status === 202 && data && typeof data.id === "string") {
    return { kind: "queued", job: data as unknown as Job };
  }
  return { kind: "refused", status: reply.status, say: sayOf(reply.body) };
}

const REJECTIONS: Record<Rejection, string> = {
  missing: "That file is not there any more.",
  not_a_file: "That is a folder or another kind of item, not a file.",
  symlink: "That is a shortcut or link. Choose the file itself.",
  parent_segment: "That path goes up through a parent folder. Choose the file from its own folder.",
  wrong_extension: "Only CSV exports can be read. Export from the platform as CSV.",
  too_large: "That file is over 256 MB, more than the engine reads.",
  unreadable: "That file could not be read.",
  several: "Drop one file at a time.",
};

export const rejectionText = (reason: Rejection): string => REJECTIONS[reason];

export function uploadErrorText(error: unknown): string {
  if (typeof error === "object" && error !== null && "kind" in error) {
    const known = error as UploadError;
    if (known.kind === "rejected") return rejectionText(known.reason);
    if (known.kind === "unknown_handle" || known.kind === "not_previewed") {
      return "The app no longer holds that file. Choose it again.";
    }
    return "The engine is not answering. Try again in a moment.";
  }
  return "Something went wrong reading that file.";
}
