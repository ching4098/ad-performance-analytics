import { useState } from "react";
import type {
  ChangesPayload,
  Driver,
  TooEarlyChange,
} from "../../generated/contract";
import { type ChangesAnswer, type Reply, call, parseChanges } from "../api";
import { count, day } from "../format";
import { Body, CampaignLink, ReasonList, WhyButton, useAnswer } from "../shared";

type Row = ChangesPayload["campaigns"][number];

const WINDOW_CODE = "change.summary.window";

function Call({ row }: { row: Row }) {
  if (row.call === "shift") {
    const up = row.totals.cur >= row.totals.prev;
    return (
      <span className="call shift">
        <span aria-hidden="true">{up ? "\u25B2" : "\u25BC"}</span>
        {up ? "Real shift up" : "Real shift down"}
      </span>
    );
  }
  if (row.call === "steady") {
    return (
      <span className="call muted">
        <span aria-hidden="true">{"\u2248"}</span>Steady
      </span>
    );
  }
  return (
    <span className="call muted">
      <span aria-hidden="true">{"\u25F7"}</span>Too early
    </span>
  );
}

function ThisWeek({ row }: { row: Row }) {
  if (row.call === "too_early") {
    return (
      <>
        <span className="fig-main num">{count(row.totals.seen)} so far</span>
        <span className="fig-sub">Check on {day(row.check_on)}</span>
      </>
    );
  }
  return (
    <>
      <span className="fig-main num">{count(row.totals.cur)}</span>
      <span className="fig-sub num">was {count(row.totals.prev)}</span>
    </>
  );
}

const SHOWN_DRIVERS = 4;
const MIN_LABELLED_SHARE = 18;
const FIRST_ROWS = 50;

function Drivers({ drivers }: { drivers: Driver[] }) {
  const ranked = [...drivers].sort((a, b) => Math.abs(b.part) - Math.abs(a.part));
  const rest = ranked.slice(SHOWN_DRIVERS);
  const shown: Driver[] = ranked.slice(0, SHOWN_DRIVERS);
  if (rest.length > 0) {
    shown.push({
      name: rest.length === 1 ? "1 other" : `${count(rest.length)} others`,
      part: rest.reduce((sum, d) => sum + d.part, 0),
    });
  }
  const total = shown.reduce((sum, d) => sum + Math.abs(d.part), 0);
  if (shown.length === 0 || total === 0) return null;
  const share = (d: Driver) => Math.round((Math.abs(d.part) / total) * 100);
  const way = (d: Driver) => (d.part >= 0 ? "up" : "down");
  const text = (d: Driver) => `${d.part >= 0 ? "▲" : "▼"} ${d.name} ${share(d)}%`;
  const narrow = shown.filter((d) => share(d) < MIN_LABELLED_SHARE);
  const label = shown.map((d) => `${d.name} ${share(d)}%, ${way(d)} ${count(Math.abs(d.part))}`);
  return (
    <>
      <div className="eyebrow" style={{ marginTop: 10 }}>
        Where it came from
      </div>
      <div
        className="drivers"
        role="img"
        aria-label={`Share of the change by campaign: ${label.join("; ")}`}
      >
        {shown.map((d) => (
          <span
            key={d.name}
            style={{ flex: Math.abs(d.part) }}
            title={`${d.name} ${share(d)}%: ${way(d)} ${count(Math.abs(d.part))}`}
            aria-label={`${d.name} ${share(d)}%, ${way(d)} ${count(Math.abs(d.part))}`}
          >
            {share(d) >= MIN_LABELLED_SHARE ? text(d) : null}
          </span>
        ))}
      </div>
      {narrow.length > 0 ? (
        <div className="drivers-legend" data-testid="drivers-legend">
          {narrow.map((d) => (
            <span key={d.name}>{text(d)}</span>
          ))}
        </div>
      ) : null}
    </>
  );
}

const GROUPS: { call: Row["call"]; title: string }[] = [
  { call: "shift", title: "Real shifts" },
  { call: "steady", title: "Steady" },
  { call: "too_early", title: "Too early to tell" },
];

function Table({ rows, onOpen }: { rows: Row[]; onOpen?: (key: string) => void }) {
  const [all, setAll] = useState(false);
  const ordered = GROUPS.flatMap((g) => rows.filter((r) => r.call === g.call));
  const visible = all ? ordered : ordered.slice(0, FIRST_ROWS);
  return (
    <>
      <p className="pending-note" data-testid="group-counts">
        {GROUPS.map((g) => ({ g, n: rows.filter((r) => r.call === g.call).length }))
          .filter(({ n }) => n > 0)
          .map(({ g, n }) => `${g.title} ${count(n)}`)
          .join(" · ")}
      </p>
      <RowTable rows={visible} onOpen={onOpen} />
      {visible.length < ordered.length ? (
        <button className="btn" onClick={() => setAll(true)}>
          Show all {count(ordered.length)}
        </button>
      ) : null}
    </>
  );
}

function RowTable({ rows, onOpen }: { rows: Row[]; onOpen?: (key: string) => void }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Campaign</th>
          <th>Call</th>
          <th>What it says</th>
          <th className="r">This week</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr
            key={`${row.subject.platform}/${row.subject.account_key}/${row.subject.key}`}
            data-call={row.call}
          >
            <td>
              <CampaignLink subject={row.subject} onOpen={onOpen} />
              <span className="fig-sub">{row.subject.platform}</span>
            </td>
            <td>
              <Call row={row} />
            </td>
            <td>
              <div>{row.headline.text}</div>
              <div className="path">
                {row.path.map((step) => (
                  <div key={step.text}>{step.text}</div>
                ))}
              </div>
            </td>
            <td className="r">
              <WhyButton id={row.estimate_id}>
                <ThisWeek row={row} />
              </WhyButton>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function allTooEarly(rows: Row[]): rows is TooEarlyChange[] {
  return rows.length > 0 && rows.every((r) => r.call === "too_early");
}

function Loaded({
  env,
  stale,
  onOpen,
}: {
  env: { as_of: string; data: ChangesPayload };
  stale: boolean;
  onOpen?: (key: string) => void;
}) {
  const { data } = env;
  const summary = data.summary.filter((s) => s.code !== WINDOW_CODE);
  const early = allTooEarly(data.campaigns)
    ? data.campaigns.map((r) => r.check_on).sort()[0]
    : null;
  return (
    <>
      <p className="page-sub">
        {day(data.window.start)} to {day(data.window.end)} compared with {day(data.before.start)}{" "}
        to {day(data.before.end)}. A move is called real only when it is beyond day-to-day scatter.
        {stale ? " These numbers are from an earlier upload." : ""}
      </p>
      {data.campaigns.length === 0 ? (
        <div className="card" data-testid="no-changes">
          <div className="eyebrow">Nothing to compare yet</div>
          <p>No campaign has a full window to compare with the one before.</p>
          <ReasonList reasons={data.unmet} />
        </div>
      ) : (
        <>
          <div className="card">
            <div className="sumline num">
              {summary.map((s) => (
                <p key={s.code}>{s.text}</p>
              ))}
            </div>
            <Drivers drivers={data.drivers} />
          </div>
          {early ? (
            <div className="card" data-testid="all-too-early">
              <div className="eyebrow">Too early to tell</div>
              <p>
                Every campaign is too early to call, because late conversions could still decide
                it. Check again on {day(early)}.
              </p>
            </div>
          ) : null}
          <Table rows={data.campaigns} onOpen={onOpen} />
          {data.unmet.length > 0 ? <ReasonList reasons={data.unmet} /> : null}
        </>
      )}
    </>
  );
}

export function ChangesView({
  answer,
  onOpen,
}: {
  answer: ChangesAnswer | null;
  onOpen?: (key: string) => void;
}) {
  return (
    <>
      <h2 className="page-q">What moved since last week, and is it real?</h2>
      <Body answer={answer}>{(env, stale) => <Loaded env={env} stale={stale} onOpen={onOpen} />}</Body>
    </>
  );
}

export interface ChangesScreenProps {
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
  onOpen?: (key: string) => void;
  load?: () => Promise<Reply>;
}

const loadChanges = () => call({ route: "changes" });

export function ChangesScreen({
  refreshKey,
  onActivity,
  onLost,
  onOpen,
  load = loadChanges,
}: ChangesScreenProps) {
  const [answer] = useAnswer({ load, parse: parseChanges, refreshKey, onActivity, onLost });
  return <ChangesView answer={answer} onOpen={onOpen} />;
}
