import { useEffect, useRef, useState } from "react";
import type { BriefPayload, FollowUp, Pick, SegmentRef, Say } from "../../generated/contract";
import {
  type BriefAnswer,
  type Decided,
  type DecisionInput,
  type Reply,
  type Settled,
  type Verdict,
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

interface PickCardProps {
  pick: Pick;
  recorded: Verdict | null;
  busy: boolean;
  problem: string | null;
  onDecide: (verdict: Verdict) => void;
}

function PickCard({ pick, recorded, busy, problem, onDecide }: PickCardProps) {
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
            Recording…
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
          <span className="chip" role="status">
            Recorded: {recorded === "approved" ? "approved" : "rejected"}
          </span>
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

async function outcome(
  decided: Decided,
  watch: Watch,
  pollMs: number,
  alive: () => boolean,
): Promise<string | null> {
  if (decided.kind === "refused") return refusal(decided.status, decided.say);
  if (decided.kind === "recorded") return null;
  for (;;) {
    await pause(pollMs);
    if (!alive()) return null;
    let settled: Settled;
    try {
      settled = parseJob(await watch(decided.job.id));
    } catch {
      return UNSURE;
    }
    if (settled.kind === "done") return null;
    if (settled.kind === "failed") return settled.say.text;
    if (settled.kind === "refused") return refusal(settled.status, settled.say);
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
  busy,
  problems,
  onDecide,
}: {
  data: BriefPayload;
  stale: boolean;
  taken: Taken[];
  busy: Set<string>;
  problems: Map<string, string>;
  onDecide: (pick: Pick, verdict: Verdict) => void;
}) {
  const recorded = new Set(taken.map((t) => t.pick.recommendation_id));
  const waiting = data.items;
  const open = unrecorded(waiting, recorded).length;
  const kept = taken.filter((t) => !data.items.some((p) => p.recommendation_id === t.pick.recommendation_id));
  return (
    <>
      <p className="page-sub">
        A short list a day, each with what the move would have brought. Approving records your
        decision and checks it a week later. It does not change anything in your ad accounts.
        {stale ? " This list is being updated." : ""}
      </p>
      <FollowUps items={data.follow_ups} />
      {kept.length > 0 ? (
        <>
          <div className="sec">Recorded this session</div>
          {kept.map(({ pick, verdict }) => (
            <PickCard
              key={pick.recommendation_id}
              pick={pick}
              recorded={verdict}
              busy={false}
              problem={null}
              onDecide={() => undefined}
            />
          ))}
          <p className="pending-note">
            These leave the brief when you refresh. A decision cannot be undone yet.
          </p>
        </>
      ) : null}
      <div className="sec">Today ({open} waiting)</div>
      {waiting.map((pick) => (
        <PickCard
          key={pick.recommendation_id}
          pick={pick}
          recorded={taken.find((t) => t.pick.recommendation_id === pick.recommendation_id)?.verdict ?? null}
          busy={busy.has(pick.recommendation_id)}
          problem={problems.get(pick.recommendation_id) ?? null}
          onDecide={(verdict) => onDecide(pick, verdict)}
        />
      ))}
      {waiting.length === 0 && kept.length === 0 ? (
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
  const [busy, setBusy] = useState<Set<string>>(new Set());
  const [problems, setProblems] = useState<Map<string, string>>(new Map());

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
    onRecorded?.(new Set(taken.map((t) => t.pick.recommendation_id)));
  }, [taken, onRecorded]);

  const onDecide = async (pick: Pick, verdict: Verdict) => {
    const id = pick.recommendation_id;
    setBusy((b) => new Set(b).add(id));
    setProblems((p) => {
      const next = new Map(p);
      next.delete(id);
      return next;
    });
    try {
      const decided = parseDecision(await send({ id, verdict }));
      const problem = await outcome(decided, watch, pollMs, () => mounted.current);
      if (problem) {
        setProblems((p) => new Map(p).set(id, problem));
      } else {
        setTaken((t) => [...t, { pick, verdict }]);
        reload();
      }
    } catch {
      setProblems((p) => new Map(p).set(id, "The engine could not be reached. Nothing was recorded."));
    } finally {
      setBusy((b) => {
        const next = new Set(b);
        next.delete(id);
        return next;
      });
    }
  };

  return (
    <>
      <h2 className="page-q">What should I change, and how did the last advice go?</h2>
      <Body answer={answer}>
        {(env, stale) => (
          <Loaded
            data={env.data}
            stale={stale}
            taken={taken}
            busy={busy}
            problems={problems}
            onDecide={(pick, verdict) => void onDecide(pick, verdict)}
          />
        )}
      </Body>
    </>
  );
}
