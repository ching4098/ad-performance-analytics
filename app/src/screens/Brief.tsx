import { useEffect, useRef, useState } from "react";
import type { BriefPayload, FollowUp, Pick, SegmentRef, Say } from "../../generated/contract";
import {
  type BriefAnswer,
  type Decided,
  type DecisionInput,
  type DecisionVerdict,
  type Reply,
  type Settled,
  type Verdict,
  ALREADY_RECORDED,
  decide,
  loadJob,
  parseDecision,
  parseJob,
} from "../api";
import { Axis } from "../Axis";
import { count, day } from "../format";
import { Body } from "../shared";

const segment = (side: SegmentRef) => `${side.breakdown} ${side.values.join(", ")}`;

function FollowUps({ items }: { items: FollowUp[] }) {
  if (items.length === 0) return null;
  return (
    <>
      <div className="sec">How earlier advice went</div>
      {items.map((item) => (
        <div className="follow" key={item.recommendation_id}>
          <div>{item.say.text}</div>
          <div className="pending-note">
            {item.held
              ? "The favoured segment did better."
              : "The favoured segment did not do better."}{" "}
            Resolved {day(item.favoured.resolved_on)}. This assumes you made the change.
          </div>
        </div>
      ))}
    </>
  );
}

export type Send = (input: DecisionInput) => Promise<Reply>;
export type Watch = (id: string) => Promise<Reply>;

const POLL_MS = 1000;

type Work = "recording" | "undoing";

interface PickCardProps {
  pick: Pick;
  recorded: Verdict | null;
  work: Work | null;
  problem: string | null;
  already: string | null;
  onDecide: (verdict: Verdict) => void;
  onUndo: () => void;
}

function PickCard({ pick, recorded, work, problem, already, onDecide, onUndo }: PickCardProps) {
  const busy = work !== null;
  const { range } = pick.effect;
  const level = Math.round(range.level * 100);
  const name = segment(pick.favoured.segment);
  return (
    <div className={`card pick${recorded ? " decided" : ""}`} data-testid="pick">
      <div>
        <h3>{pick.say.text}</h3>
        <div className="muted">
          Moving volume of {count(pick.volume.amount)} {pick.volume.unit} from{" "}
          {segment(pick.other.segment)} to {segment(pick.favoured.segment)}.
        </div>
        <div className="effect">
          <span className="num">{pick.effect.say.text}</span>
          <Axis
            lo={range.lo}
            point={range.point}
            hi={range.hi}
            label={`Gain range for ${name}: ${count(range.lo)} to ${count(range.hi)} (${level}% range), best estimate ${count(range.point)}, zero marked`}
          />
        </div>
        <div className="muted" style={{ marginTop: 6 }}>
          {pick.confidence.say.text}
        </div>
        {busy ? (
          <p className="pending-note" role="status">
            {work === "undoing" ? "Undoing…" : "Recording…"}
          </p>
        ) : null}
        {already ? (
          <p className="pending-note" role="status">
            {already}
          </p>
        ) : null}
        {problem ? (
          <p className="problem" role="alert">
            {problem}
          </p>
        ) : null}
      </div>
      <div className="acts">
        {recorded ? (
          <>
            <span className="chip" role="status">
              Recorded: {recorded === "approved" ? "approved" : "rejected"}
            </span>
            <button className="btn" disabled={busy} onClick={onUndo}>
              Undo
            </button>
          </>
        ) : (
          <>
            <button className="btn" disabled={busy} onClick={() => onDecide("rejected")}>
              Reject
            </button>
            <button className="btn primary" disabled={busy} onClick={() => onDecide("approved")}>
              Approve
            </button>
          </>
        )}
      </div>
    </div>
  );
}

const refusal = (status: number, say: Say | null) =>
  say?.text ?? `The engine refused it (${status}).`;

const UNSURE = "The engine could not be reached, so it is not known whether this was recorded. Refresh to check.";

const pause = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

interface Outcome {
  problem: string | null;
  already: string | null;
}

const settled = (problem: string | null = null, already: string | null = null): Outcome => ({
  problem,
  already,
});

async function outcome(
  decided: Decided,
  watch: Watch,
  pollMs: number,
  alive: () => boolean,
): Promise<Outcome> {
  if (decided.kind === "refused") return settled(refusal(decided.status, decided.say));
  if (decided.kind === "recorded") {
    return settled(
      null,
      decided.outcome === "already_recorded" ? `Already ${decided.verdict}: nothing changed.` : null,
    );
  }
  for (;;) {
    await pause(pollMs);
    if (!alive()) return settled();
    let result: Settled;
    try {
      result = parseJob(await watch(decided.job.id));
    } catch {
      return settled(UNSURE);
    }
    if (result.kind === "done") {
      return settled(null, result.say?.code === ALREADY_RECORDED ? result.say.text : null);
    }
    if (result.kind === "failed") return settled(result.say.text);
    if (result.kind === "refused") return settled(refusal(result.status, result.say));
  }
}

const unrecorded = (items: Pick[], recorded: ReadonlySet<string>) =>
  items.filter((p) => !recorded.has(p.recommendation_id));

export function waitingCount(answer: BriefAnswer | null, recorded: ReadonlySet<string>): number | null {
  if (answer === null || (answer.kind !== "fresh" && answer.kind !== "stale")) return null;
  return unrecorded(answer.env.data.items, recorded).length;
}

interface Taken {
  pick: Pick;
  verdict: Verdict;
}

const decidedOf = (pick: Pick): Verdict | null =>
  pick.verdict === "approved" || pick.verdict === "rejected" ? pick.verdict : null;

export function undoTarget(data: BriefPayload, taken: Taken[]): Pick | null {
  return taken[taken.length - 1]?.pick ?? data.decided[0] ?? null;
}

const TYPING = new Set(["INPUT", "TEXTAREA", "SELECT"]);

const isUndo = (event: KeyboardEvent) =>
  !event.defaultPrevented &&
  (event.ctrlKey || event.metaKey) &&
  !event.shiftKey &&
  !event.altKey &&
  event.key.toLowerCase() === "z" &&
  !(event.target instanceof HTMLElement && (TYPING.has(event.target.tagName) || event.target.isContentEditable));

const reachesTheBrief = (event: KeyboardEvent, brief: Element | null) =>
  brief !== null &&
  brief.closest("[inert]") === null &&
  !(event.target instanceof Element && event.target.closest('[role="dialog"]') !== null);

export interface BriefViewProps {
  answer: BriefAnswer | null;
  refreshKey: number;
  reload: () => void;
  send?: Send;
  watch?: Watch;
  pollMs?: number;
  onRecorded?: (ids: ReadonlySet<string>) => void;
}

function Loaded({
  data,
  stale,
  taken,
  work,
  problems,
  already,
  onDecide,
  onUndo,
}: {
  data: BriefPayload;
  stale: boolean;
  taken: Taken[];
  work: ReadonlyMap<string, Work>;
  problems: Map<string, string>;
  already: Map<string, string>;
  onDecide: (pick: Pick, verdict: Verdict) => void;
  onUndo: (pick: Pick) => void;
}) {
  const recorded = new Set(taken.map((t) => t.pick.recommendation_id));
  const waiting = data.items;
  const open = unrecorded(waiting, recorded).length;
  const decided = data.decided;
  return (
    <>
      <p className="page-sub">
        A short list a day, each with what the move would have brought. Approving records your
        decision and checks it a week later. It does not change anything in your ad accounts.
        {stale ? " This list is being updated." : ""}
      </p>
      <FollowUps items={data.follow_ups} />
      {decided.length > 0 ? (
        <>
          <div className="sec">Decided today ({decided.length})</div>
          <div data-testid="decided">
            {decided.map((pick) => (
              <PickCard
                key={pick.recommendation_id}
                pick={pick}
                recorded={decidedOf(pick)}
                work={work.get(pick.recommendation_id) ?? null}
                problem={problems.get(pick.recommendation_id) ?? null}
                already={already.get(pick.recommendation_id) ?? null}
                onDecide={() => undefined}
                onUndo={() => onUndo(pick)}
              />
            ))}
          </div>
          <p className="pending-note">
            Undo puts a piece of advice back on the list as waiting. Ctrl+Z or Cmd+Z undoes the
            latest.
          </p>
        </>
      ) : null}
      <div className="sec">Today ({open} waiting)</div>
      {waiting.map((pick) => (
        <PickCard
          key={pick.recommendation_id}
          pick={pick}
          recorded={taken.find((t) => t.pick.recommendation_id === pick.recommendation_id)?.verdict ?? null}
          work={work.get(pick.recommendation_id) ?? null}
          problem={problems.get(pick.recommendation_id) ?? null}
          already={already.get(pick.recommendation_id) ?? null}
          onDecide={(verdict) => onDecide(pick, verdict)}
          onUndo={() => onUndo(pick)}
        />
      ))}
      {waiting.length === 0 && decided.length === 0 ? (
        <div className="empty card" data-testid="empty-brief">
          Nothing waiting. The next brief is ready after your next upload.
        </div>
      ) : null}
      {data.held_back > 0 ? (
        <p className="pending-note" data-testid="held-back">
          {data.held_back === 1
            ? "1 more piece of advice is held back below these."
            : `${count(data.held_back)} more pieces of advice are held back below these.`}
        </p>
      ) : null}
      {data.notes.map((note) => (
        <p className="pending-note" key={note.code + note.text}>
          {note.text}
        </p>
      ))}
    </>
  );
}

export function BriefView({
  answer,
  refreshKey,
  reload,
  send = decide,
  watch = loadJob,
  pollMs = POLL_MS,
  onRecorded,
}: BriefViewProps) {
  const [taken, setTaken] = useState<Taken[]>([]);
  const [inFlight, setInFlight] = useState<Map<string, Work>>(new Map());
  const [settling, setSettling] = useState<Set<string>>(new Set());
  const [problems, setProblems] = useState<Map<string, string>>(new Map());
  const [already, setAlready] = useState<Map<string, string>>(new Map());
  const work = new Map<string, Work>([...[...settling].map((id): [string, Work] => [id, "undoing"]), ...inFlight]);

  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  useEffect(() => {
    if (refreshKey > 0) setTaken([]);
  }, [refreshKey]);

  useEffect(() => {
    if (answer?.kind !== "fresh") return;
    const decided = new Set(answer.env.data.decided.map((pick) => pick.recommendation_id));
    setSettling((s) => (s.size === 0 ? s : new Set([...s].filter((id) => decided.has(id)))));
  }, [answer]);

  useEffect(() => {
    onRecorded?.(new Set(taken.map((t) => t.pick.recommendation_id)));
  }, [taken, onRecorded]);

  const record = async (pick: Pick, verdict: DecisionVerdict, done: () => void) => {
    const id = pick.recommendation_id;
    if (work.has(id)) return;
    setInFlight((w) => new Map(w).set(id, verdict === "pending" ? "undoing" : "recording"));
    setProblems((p) => {
      const next = new Map(p);
      next.delete(id);
      return next;
    });
    setAlready((a) => {
      const next = new Map(a);
      next.delete(id);
      return next;
    });
    try {
      const decided = parseDecision(await send({ id, verdict }));
      const { problem, already: noted } = await outcome(decided, watch, pollMs, () => mounted.current);
      if (problem) {
        setProblems((p) => new Map(p).set(id, problem));
      } else {
        if (noted) setAlready((a) => new Map(a).set(id, noted));
        done();
        if (verdict === "pending") setSettling((s) => new Set(s).add(id));
        reload();
      }
    } catch {
      setProblems((p) => new Map(p).set(id, "The engine could not be reached. Nothing was recorded."));
    } finally {
      setInFlight((w) => {
        const next = new Map(w);
        next.delete(id);
        return next;
      });
    }
  };

  const onDecide = (pick: Pick, verdict: Verdict) =>
    record(pick, verdict, () => setTaken((t) => [...t, { pick, verdict }]));

  const onUndo = (pick: Pick) =>
    record(pick, "pending", () =>
      setTaken((t) => t.filter((x) => x.pick.recommendation_id !== pick.recommendation_id)),
    );

  const latest = useRef<() => void>(() => undefined);
  latest.current = () => {
    if (work.size > 0) return;
    if (answer?.kind !== "fresh" && answer?.kind !== "stale") return;
    const target = undoTarget(answer.env.data, taken);
    if (target) void onUndo(target);
  };

  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (!isUndo(event) || !reachesTheBrief(event, heading.current)) return;
      event.preventDefault();
      latest.current();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <>
      <h2 className="page-q" ref={heading}>
        What should I change, and how did the last advice go?
      </h2>
      <Body answer={answer}>
        {(env, stale) => (
          <Loaded
            data={env.data}
            stale={stale}
            taken={taken}
            work={work}
            problems={problems}
            already={already}
            onDecide={(pick, verdict) => void onDecide(pick, verdict)}
            onUndo={(pick) => void onUndo(pick)}
          />
        )}
      </Body>
    </>
  );
}
