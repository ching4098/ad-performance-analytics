import { useEffect, useState } from "react";
import type { Failure, Startup, Step } from "./startup";

const STEPS: { step: Step; text: string }[] = [
  { step: "looking", text: "Looking for the engine" },
  { step: "launching", text: "Starting it" },
  { step: "opening", text: "Opening your data" },
];

const SHOW_AFTER_MS = 300;

function Starting({ step }: { step: Step }) {
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setVisible(true), SHOW_AFTER_MS);
    return () => clearTimeout(timer);
  }, []);
  if (!visible) return null;
  const at = STEPS.findIndex((s) => s.step === step);
  return (
    <div className="card startup" role="status" data-testid="starting">
      <h2 className="page-q">Starting adperf</h2>
      <ol className="steps">
        {STEPS.map((s, i) => (
          <li key={s.step} aria-current={i === at ? "step" : undefined} data-done={i < at}>
            {s.text}
          </li>
        ))}
      </ol>
    </div>
  );
}

function details(failure: Failure): string {
  switch (failure.kind) {
    case "data_in_use":
      return failure.line;
    case "engine_missing":
      return `${failure.command}: ${failure.reason}`;
    case "engine_exited":
      return `${failure.code === null ? "no exit code" : `exit code ${failure.code}`}: ${failure.line}`;
    case "timed_out":
      return `no answer after ${failure.waited_secs} s${failure.line ? `: ${failure.line}` : ""}`;
    case "contract_mismatch":
      return `engine contract ${failure.engine_contract}, this app reads major ${failure.supported_major}`;
  }
}

function Heading({ failure }: { failure: Failure }) {
  switch (failure.kind) {
    case "data_in_use":
      return (
        <>
          <h2 className="page-q">Your data is in use</h2>
          <p>
            Another adperf holds the data folder
            {failure.pid === null ? "" : ` (process ${failure.pid})`} and is not answering.
          </p>
        </>
      );
    case "contract_mismatch":
      return (
        <>
          <h2 className="page-q">This version of adperf is out of date</h2>
          <p>The engine speaks a newer contract than this app was built for.</p>
        </>
      );
    default:
      return (
        <>
          <h2 className="page-q">The engine did not start</h2>
          <p>Your data is safe.</p>
        </>
      );
  }
}

export interface StartupViewProps {
  startup: Startup;
  onRetry: () => void;
}

export function StartupView({ startup, onRetry }: StartupViewProps) {
  if (startup.state === "starting") return <Starting step={startup.step} />;
  if (startup.state === "running") return null;
  const { failure } = startup;
  return (
    <div className="card startup" role="alert" data-testid={`failed-${failure.kind}`}>
      <Heading failure={failure} />
      <pre className="code">{details(failure)}</pre>
      <div className="acts">
        <button
          className="btn"
          onClick={() => void navigator.clipboard?.writeText(details(failure))}
        >
          Copy details
        </button>
        {failure.kind === "contract_mismatch" ? null : (
          <button className="btn primary" onClick={onRetry}>
            Try again
          </button>
        )}
      </div>
    </div>
  );
}
