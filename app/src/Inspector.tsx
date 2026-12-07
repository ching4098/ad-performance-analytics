import { useCallback, useEffect } from "react";
import type { ExplainPayload } from "../generated/contract";
import { type ExplainAnswer, type Reply, call, parseExplain } from "./api";
import { Body, useAnswer } from "./shared";

function Explained({ data }: { data: ExplainPayload }) {
  return (
    <>
      <h3>{data.headline.text}</h3>
      <div className="eyebrow">How it was worked out</div>
      <ol>
        {data.because.map((step) => (
          <li key={step.text}>{step.text}</li>
        ))}
      </ol>
      {data.caveats.length > 0 ? (
        <>
          <div className="eyebrow">Caveats</div>
          <ul>
            {data.caveats.map((caveat) => (
              <li key={caveat.text}>{caveat.text}</li>
            ))}
          </ul>
        </>
      ) : null}
      <div className="eyebrow">Track record</div>
      <p data-testid="inspector-record">
        {data.track_record.state === "calibrated"
          ? data.track_record.say.text
          : "No earlier forecasts of this kind have been scored yet."}
      </p>
      <div className="eyebrow">Source uploads</div>
      {data.uploads.length > 0 ? (
        <ul className="uploads">
          {data.uploads.map((id) => (
            <li key={id}>
              <code>{id}</code>
            </li>
          ))}
        </ul>
      ) : (
        <p className="muted">No upload is recorded for this number.</p>
      )}
    </>
  );
}

export function InspectorView({ answer }: { answer: ExplainAnswer | null }) {
  return <Body answer={answer}>{(env) => <Explained data={env.data} />}</Body>;
}

export interface InspectorProps {
  estimateId: string;
  onClose: () => void;
  load?: () => Promise<Reply>;
}

export function Inspector({ estimateId, onClose, load }: InspectorProps) {
  const fetchWhy = useCallback(() => call({ route: "why", estimate_id: estimateId }), [estimateId]);
  const [answer] = useAnswer({
    load: load ?? fetchWhy,
    parse: parseExplain,
    refreshKey: 0,
  });

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <aside className="insp" aria-label="Why this number" data-testid="inspector">
      <button className="xbtn" aria-label="Close" onClick={onClose}>
        {"×"}
      </button>
      <InspectorView answer={answer} />
    </aside>
  );
}
