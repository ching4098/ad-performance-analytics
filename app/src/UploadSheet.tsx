import { useEffect, useRef, useState } from "react";
import type { Issue, Job, UploadPreview } from "../generated/contract";
import { DIMENSION_NAME_MAX_LENGTH } from "../generated/limits";
import {
  type Chosen,
  type Overrides,
  type UploadPlatform,
  chooseExport,
  commitUpload,
  parseCommit,
  parsePreview,
  previewUpload,
  uploadErrorText,
} from "./api";
import { day } from "./format";

const FOCUSABLE = "button:not([disabled]), select:not([disabled]), [href], input:not([disabled]), [tabindex]:not([tabindex='-1'])";
const BREAKDOWNS = [
  "device",
  "os",
  "publisher_platform",
  "placement",
  "network",
  "site",
  "hour",
  "day_of_week",
  "age",
  "gender",
  "country",
  "region",
];
const CUSTOM = "custom";
const TOOLBAR_CHOOSE = "[data-choose-export]";

const words = (field: string) => {
  const text = field.replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
};

export const customName = (header: string) =>
  `x_${header.trim().toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "column"}`
    .slice(0, DIMENSION_NAME_MAX_LENGTH)
    .replace(/_+$/, "");

const SEVERITY_LABEL: Record<Issue["severity"], string> = {
  block: "Blocks the upload",
  warn: "Warning",
  info: "Note",
};

function useDialog(onClose: () => void, step: string) {
  const ref = useRef<HTMLDivElement>(null);
  const close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    return () => {
      const usable = opener && opener !== document.body && opener.isConnected;
      const target = usable ? opener : document.querySelector<HTMLElement>(TOOLBAR_CHOOSE);
      target?.focus();
    };
  }, []);
  useEffect(() => {
    const start = ref.current?.querySelector<HTMLElement>("[data-autofocus]:not([disabled])");
    (start ?? ref.current)?.focus();
  }, [step]);
  const onKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      close.current();
      return;
    }
    if (event.key !== "Tab" || !ref.current) return;
    const items = [...ref.current.querySelectorAll<HTMLElement>(FOCUSABLE)];
    const first = items[0];
    const last = items[items.length - 1];
    if (!first || !last) {
      event.preventDefault();
      return;
    }
    const active = document.activeElement;
    if (event.shiftKey && (active === first || active === ref.current)) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  };
  return { ref, onKeyDown };
}

function Mapping({
  data,
  onChange,
}: {
  data: UploadPreview;
  onChange: (name: string, header: string) => void;
}) {
  const free = BREAKDOWNS.filter((name) => !data.breakdown.includes(name));
  const [wantedHeader, setHeader] = useState("");
  const [wantedName, setName] = useState("");
  const header = data.ignored_headers.includes(wantedHeader) ? wantedHeader : (data.ignored_headers[0] ?? "");
  const name = free.includes(wantedName) || wantedName === CUSTOM ? wantedName : (free[0] ?? CUSTOM);
  const target = name === CUSTOM ? customName(header) : name;
  return (
    <>
      <div className="sec">How each column was read</div>
      <div className="map">
        {data.matched.map((row) => (
          <Field key={row.field} data={data} row={row} onChange={onChange} />
        ))}
      </div>
      <p className="muted small">
        Only breakdown columns can be changed here. The engine fixes the others by their header, so
        for those this is read-only.
      </p>
      {data.ignored_headers.length > 0 ? (
        <>
          <div className="sec">Columns not used</div>
          <p>{data.ignored_headers.join(", ")}</p>
          <div className="map" role="group" aria-label="Use an unused column as a breakdown">
            <select
              className="pop"
              aria-label="Unused column"
              value={header}
              onChange={(event) => setHeader(event.target.value)}
            >
              {data.ignored_headers.map((h) => (
                <option key={h}>{h}</option>
              ))}
            </select>
            <span className="addrow">
              <select
                className="pop"
                aria-label="Read it as"
                value={name}
                onChange={(event) => setName(event.target.value)}
              >
                {free.map((n) => (
                  <option key={n} value={n}>
                    {words(n)}
                  </option>
                ))}
                <option value={CUSTOM}>Another breakdown</option>
              </select>
              <button className="btn" disabled={!header} onClick={() => onChange(target, header)}>
                Use as breakdown
              </button>
            </span>
          </div>
        </>
      ) : null}
    </>
  );
}

const platformName = (data: UploadPreview) =>
  data.platform_choices.find((choice) => choice.key === data.platform)?.name ?? data.platform;

const PLATFORM_CHOICES: UploadPreview["platform_choices"] = [
  { key: "google_ads", name: "Google Ads" },
  { key: "meta", name: "Meta" },
  { key: "tiktok", name: "TikTok" },
  { key: "amazon", name: "Amazon Ads" },
  { key: "generic", name: "Generic" },
];

function PlatformPick({
  choices,
  detected,
  value,
  onChange,
}: {
  choices: UploadPreview["platform_choices"];
  detected: boolean;
  value: string;
  onChange: (platform: UploadPlatform) => void;
}) {
  return (
    <div className="map">
      <label htmlFor="platform-pick">{detected ? "Platform (detected)" : "Platform"}</label>
      <select
        id="platform-pick"
        className="pop"
        value={value}
        onChange={(event) => onChange(event.target.value as UploadPlatform)}
      >
        {value === "auto" ? <option value="auto">Detect</option> : null}
        {choices.map((choice) => (
          <option key={choice.key} value={choice.key}>
            {choice.name}
          </option>
        ))}
      </select>
    </div>
  );
}

function Field({
  data,
  row,
  onChange,
}: {
  data: UploadPreview;
  row: UploadPreview["matched"][number];
  onChange: (name: string, header: string) => void;
}) {
  const label = words(row.field);
  if (!data.breakdown.includes(row.field)) {
    return (
      <>
        <span>{label}</span>
        <span className="fixed" data-testid={`field-${row.field}`}>
          {row.header}
        </span>
      </>
    );
  }
  return (
    <>
      <label htmlFor={`field-${row.field}`}>{label}</label>
      <select
        id={`field-${row.field}`}
        className="pop"
        value={row.header}
        onChange={(event) => onChange(row.field, event.target.value)}
      >
        {[row.header, ...data.ignored_headers].map((header) => (
          <option key={header}>{header}</option>
        ))}
      </select>
    </>
  );
}

function Quality({ issues }: { issues: Issue[] }) {
  if (issues.length === 0) return <p>No problems found in this file.</p>;
  return (
    <ul className="issues">
      {issues.map((issue) => (
        <li key={issue.code + issue.detail} className="issue" data-severity={issue.severity}>
          <b>{SEVERITY_LABEL[issue.severity]}.</b> {issue.detail}
        </li>
      ))}
    </ul>
  );
}

interface ReadingProps {
  file: Chosen;
  onClose: () => void;
  onQueued: (job: Job) => void;
}

function Reading({ file, onClose, onQueued }: ReadingProps) {
  const [overrides, setOverrides] = useState<Overrides>({});
  const [platform, setPlatform] = useState<UploadPlatform>("auto");
  const [data, setData] = useState<UploadPreview | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [refusal, setRefusal] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    setLoading(true);
    previewUpload(file.handle, overrides, platform).then(
      (reply) => {
        if (!live) return;
        const parsed = parsePreview(reply);
        setLoading(false);
        if (parsed.kind === "preview") {
          setData(parsed.env.data);
          setProblem(null);
        } else {
          setProblem(parsed.say?.text ?? `The engine refused the file (${parsed.status}).`);
        }
      },
      (error) => {
        if (!live) return;
        setLoading(false);
        setProblem(uploadErrorText(error));
      },
    );
    return () => {
      live = false;
    };
  }, [file.handle, overrides, platform]);

  const upload = async () => {
    setSending(true);
    setRefusal(null);
    try {
      const queued = parseCommit(await commitUpload(file.handle));
      if (queued.kind === "queued") onQueued(queued.job);
      else setRefusal(queued.say?.text ?? `The engine refused the upload (${queued.status}).`);
    } catch (error) {
      setRefusal(uploadErrorText(error));
    } finally {
      setSending(false);
    }
  };

  const busy = loading || sending;
  return (
    <>
      <h2 id="sheet-title">Is this read the way you meant?</h2>
      {problem ? (
        <p role="alert" data-testid="problem">
          {problem}
        </p>
      ) : null}
      {loading ? (
        <p className="muted" role="status">
          Reading {file.name}
        </p>
      ) : null}
      <PlatformPick
        choices={data?.platform_choices ?? PLATFORM_CHOICES}
        detected={data?.platform_detected ?? false}
        value={platform === "auto" ? (data?.platform ?? "auto") : platform}
        onChange={setPlatform}
      />
      {data ? (
        <div aria-busy={busy}>
          <p className="muted" data-testid="summary">
            {data.file} · {platformName(data)} · known {day(data.known_at)} · {data.rows.toLocaleString("en-US")} rows ·{" "}
            {day(data.first_day)} to {day(data.last_day)}
            {data.breakdown.length > 0 ? ` · by ${data.breakdown.join(", ")}` : " · totals"}
          </p>
          {data.already_loaded ? (
            <p className="issue" data-severity="info" data-testid="already-loaded">
              <b>Already loaded.</b> {data.say.text} Uploading it again writes nothing new.
            </p>
          ) : null}
          <Mapping
            data={data}
            onChange={(name, header) => setOverrides((now) => ({ ...now, [name]: header }))}
          />
          <div className="sec">Quality</div>
          <Quality issues={data.quality} />
          {data.blocked ? (
            <p role="alert" data-testid="blocked">
              Nothing can be written until the blocking problem is fixed.
            </p>
          ) : null}
        </div>
      ) : null}
      {refusal ? (
        <p role="alert" data-testid="refusal">
          {refusal}
        </p>
      ) : null}
      <div className="row-end sticky">
        <button className="btn" onClick={onClose}>
          Cancel
        </button>
        <button
          className="btn primary"
          data-autofocus
          disabled={busy || data === null || data.blocked}
          onClick={() => void upload()}
        >
          Upload
        </button>
      </div>
    </>
  );
}

export interface UploadSheetProps {
  file: Chosen | null;
  notice: string | null;
  dragging: boolean;
  onFile: (file: Chosen) => void;
  onClose: () => void;
  onQueued: (job: Job) => void;
}

export function UploadSheet({ file, notice, dragging, onFile, onClose, onQueued }: UploadSheetProps) {
  const { ref, onKeyDown } = useDialog(onClose, file?.handle ?? "pick");
  const [error, setError] = useState<string | null>(null);

  const choose = async () => {
    setError(null);
    try {
      const chosen = await chooseExport();
      if (chosen) onFile(chosen);
    } catch (failure) {
      setError(uploadErrorText(failure));
    }
  };

  return (
    <div className="scrim">
      <div
        className="sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby="sheet-title"
        tabIndex={-1}
        ref={ref}
        onKeyDown={onKeyDown}
      >
        {file ? (
          <Reading key={file.handle} file={file} onClose={onClose} onQueued={onQueued} />
        ) : (
          <>
            <h2 id="sheet-title">Choose an export</h2>
            <p className="muted">Drop a CSV export from Meta, Google or another platform, or pick one.</p>
            <div className="drop" data-over={dragging}>
              <b>Drop a file here</b>
              <div className="muted">or</div>
              <button className="btn primary" data-autofocus onClick={() => void choose()}>
                Choose a file…
              </button>
            </div>
            {notice || error ? (
              <p role="alert" data-testid="pick-error">
                {error ?? notice}
              </p>
            ) : null}
            <div className="row-end">
              <button className="btn" onClick={onClose}>
                Cancel
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
