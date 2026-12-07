import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import type { Reason, Subject } from "../generated/contract";
import { type Answer, type Reply, isCallError } from "./api";

const POLL_MS = 1500;

export interface AnswerOptions<E> {
  load: () => Promise<Reply>;
  parse: (reply: Reply) => Answer<E>;
  refreshKey: number;
  enabled?: boolean;
  onActivity?: (text: string | null) => void;
  onLost?: () => void;
}

export function useAnswer<E>({
  load,
  parse,
  refreshKey,
  enabled = true,
  onActivity,
  onLost,
}: AnswerOptions<E>): [Answer<E> | null, () => void] {
  const [answer, setAnswer] = useState<Answer<E> | null>(null);
  const [tick, setTick] = useState(0);
  const callbacks = useRef({ onActivity, onLost });
  callbacks.current = { onActivity, onLost };

  useEffect(() => {
    if (!enabled) return;
    let live = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const pull = async () => {
      try {
        const next = parse(await load());
        if (!live) return;
        setAnswer(next);
        const job = next.kind === "stale" || next.kind === "computing" ? next.job : null;
        callbacks.current.onActivity?.(job ? job.say.text : null);
        if (job) timer = setTimeout(pull, POLL_MS);
      } catch (error) {
        if (!live) return;
        callbacks.current.onActivity?.(null);
        if (isCallError(error)) callbacks.current.onLost?.();
      }
    };
    void pull();
    return () => {
      live = false;
      if (timer) clearTimeout(timer);
      callbacks.current.onActivity?.(null);
    };
  }, [enabled, refreshKey, tick, load, parse]);

  return [answer, useCallback(() => setTick((t) => t + 1), [])];
}

export function Loading() {
  return (
    <p className="page-sub" role="status">
      Loading
    </p>
  );
}

export function Welcome({ reason }: { reason: Reason }) {
  const choose = useContext(ChooseExport);
  const reading = useContext(Reading);
  if (reading) {
    return (
      <div className="welcome" role="status" data-testid="reading">
        <p>Reading your export...</p>
      </div>
    );
  }
  return (
    <div className="welcome" data-testid="welcome">
      <p>{reason.say.text}</p>
      <button className="btn primary" onClick={choose}>
        {reason.next_steps[0]?.label ?? "Choose an export"}
      </button>
    </div>
  );
}

export function NotAnswered<E>({
  answer,
}: {
  answer: Extract<Answer<E>, { kind: "computing" | "failed" | "empty" | "refused" }>;
}) {
  const choose = useContext(ChooseExport);
  if (answer.kind === "computing") {
    return (
      <div className="card" role="status" data-testid="computing">
        <div className="eyebrow">Working on it</div>
        <p>{answer.job.say.text}</p>
      </div>
    );
  }
  if (answer.kind === "empty") return <Welcome reason={answer.reason} />;
  if (answer.kind === "failed") {
    return (
      <div className="card" role="alert" data-testid="failed">
        <div className="eyebrow">This answer could not be computed</div>
        <p>{answer.say.text}</p>
        <p className="muted">Upload again, or restart adperf.</p>
        <button className="btn primary" onClick={choose}>
          Choose an export
        </button>
      </div>
    );
  }
  return (
    <div className="card" role="alert" data-testid="refused">
      <div className="eyebrow">The engine refused the request ({answer.status})</div>
      {answer.say ? <p>{answer.say.text}</p> : null}
    </div>
  );
}

export function Body<E>({
  answer,
  children,
}: {
  answer: Answer<E> | null;
  children: (env: E, stale: boolean) => React.ReactNode;
}) {
  if (answer === null) return <Loading />;
  if (answer.kind === "fresh") return children(answer.env, false);
  if (answer.kind === "stale") return children(answer.env, true);
  return <NotAnswered answer={answer} />;
}

const UPLOAD_COMMAND = /^adperf ingest upload( |$)/;

const ChooseExport = createContext<() => void>(() => {});

const Reading = createContext(false);

export const ReadingProvider = Reading.Provider;

export const ChooseExportProvider = ChooseExport.Provider;

export function ReasonList({ reasons }: { reasons: Reason[] }) {
  const choose = useContext(ChooseExport);
  if (reasons.length === 0) return null;
  return (
    <ul className="reasons">
      {reasons.map((reason) => (
        <li key={reason.say.text}>
          <span>{reason.say.text}</span>
          {reason.next_steps.map((step) =>
            UPLOAD_COMMAND.test(step.command) ? (
              <button className="linkbtn next" key={step.label} onClick={choose}>
                {step.label}
              </button>
            ) : (
              <span className="muted next" key={step.label}>
                {step.label}
              </span>
            ),
          )}
        </li>
      ))}
    </ul>
  );
}

export type OpenInspector = (estimateId: string, opener: HTMLElement) => void;

const Inspect = createContext<OpenInspector>(() => {});

export const InspectProvider = Inspect.Provider;

export function WhyButton({
  id,
  hint,
  children,
}: {
  id: string;
  hint?: string;
  children: React.ReactNode;
}) {
  const open = useContext(Inspect);
  return (
    <button className="figbtn" title={hint ?? "Why this number"} onClick={(event) => open(id, event.currentTarget)}>
      {children}
    </button>
  );
}

export function CampaignLink({
  subject,
  onOpen,
}: {
  subject: Subject;
  onOpen?: (key: string) => void;
}) {
  if (!onOpen) return <span className="cname">{subject.name}</span>;
  return (
    <button className="cname linkbtn" onClick={() => onOpen(subject.key)}>
      {subject.name}
    </button>
  );
}
