import { useCallback, useEffect, useRef, useState } from "react";
import type { ExplainPayload, UploadRow } from "../generated/contract";
import { type ExplainAnswer, type Reply, call, parseExplain } from "./api";
import { count, day } from "./format";
import { type OpenInspector, Body, useAnswer } from "./shared";

function Source({ id, upload }: { id: string; upload: UploadRow | undefined }) {
  if (!upload) {
    return (
      <li>
        <code>{id}</code>
      </li>
    );
  }
  return (
    <li title={id}>
      <span className="file">{upload.file}</span>
      <span className="muted">
        {" "}
        known {day(upload.known_at)}, {count(upload.rows)} rows
      </span>
    </li>
  );
}

function Explained({ data }: { data: ExplainPayload }) {
  const sources = new Map(data.sources.map((upload) => [upload.upload_id, upload]));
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
            <Source key={id} id={id} upload={sources.get(id)} />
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

export interface InspectorControl {
  inspecting: string | null;
  open: OpenInspector;
  close: () => void;
  dismiss: () => void;
}

export function useInspector(): InspectorControl {
  const [inspecting, setInspecting] = useState<string | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const open = useCallback<OpenInspector>((id, from) => {
    opener.current = from;
    setInspecting(id);
  }, []);
  const dismiss = useCallback(() => {
    opener.current = null;
    setInspecting(null);
  }, []);
  const close = useCallback(() => {
    if (opener.current?.isConnected) opener.current.focus();
    dismiss();
  }, [dismiss]);
  return { inspecting, open, close, dismiss };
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

  const closeButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    closeButton.current?.focus();
  }, []);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <aside className="insp" role="complementary" aria-label="Why this number" data-testid="inspector">
      <button ref={closeButton} className="xbtn" aria-label="Close" onClick={onClose}>
        {"×"}
      </button>
      <InspectorView answer={answer} />
    </aside>
  );
}
