import type { AnalysisRef, TrackRecordPayload, TrackRecordRow } from "../../generated/contract";
import { type Reply, type TrackRecordAnswer, call, parseTrackRecord } from "../api";
import { count, day, wholePercent, wilson } from "../format";
import { Body, useAnswer } from "../shared";

const LABELS: Record<TrackRecordRow["label"]["code"], string> = {
  about_right: "About right",
  too_wide: "Too wide",
  too_narrow: "Too narrow",
  too_few_to_judge: "Too few to judge",
};

const ANALYSES: Record<string, string> = {
  delay_forecast: "Daily forecast",
  campaign_total: "Campaign total",
  segment_ranking: "Segment ranking",
};

function horizonWords(params: string): string {
  const match = /horizon=(\d+)/.exec(params);
  if (!match) return "";
  return match[1] === "7" ? "early, by day 7" : `by day ${match[1]}`;
}

export function kindOf(analysis: AnalysisRef, stratum: string): string {
  const name = ANALYSES[analysis.name] ?? analysis.name.replace(/_/g, " ");
  const horizon = horizonWords(analysis.params);
  const age = /^age=(\d+)d$/.exec(stratum);
  const detail = age
    ? `made ${age[1]} ${age[1] === "1" ? "day" : "days"} in`
    : stratum.replace(/[,_]/g, " ").replace(/\s+/g, " ").trim();
  return [name, horizon ? `(${horizon})` : "", "·", detail].filter(Boolean).join(" ");
}

function Coverage({ row }: { row: TrackRecordRow }) {
  const share = row.in_range.corrected;
  const [lo, hi] = wilson(share, row.n);
  const text = `${wholePercent(share)} landed in range, 95% interval ${wholePercent(lo)} to ${wholePercent(hi)}`;
  return (
    <>
      <div className="range-box record" role="img" aria-label={`${text}. Aim ${wholePercent(row.in_range.target)}.`}>
        <span className="range" style={{ left: `${lo * 100}%`, width: `${(hi - lo) * 100}%` }} />
        <span className="pt" style={{ left: `${share * 100}%` }} />
        <span className="aim" style={{ left: `${row.in_range.target * 100}%` }} />
      </div>
      <span className="fig-sub num">
        {wholePercent(share)} ({wholePercent(lo)} to {wholePercent(hi)})
      </span>
    </>
  );
}

function Rows({ rows }: { rows: TrackRecordRow[] }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Kind of forecast</th>
          <th className="r">Scored</th>
          <th>Landed in range (aim 80%)</th>
          <th>What it means</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={`${row.analysis.name}/${row.analysis.params}/${row.stratum}`} data-label={row.label.code}>
            <td>{kindOf(row.analysis, row.stratum)}</td>
            <td className="r num">{count(row.n)}</td>
            <td>
              <Coverage row={row} />
            </td>
            <td>
              <span className="chip quiet">{LABELS[row.label.code]}</span>
              <span className="fig-sub">{row.label.say.text}</span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Table({ title, table }: { title: string; table: TrackRecordPayload["by_made_at"] }) {
  return (
    <>
      <div className="sec">{title}</div>
      {table.kind === "scored" ? (
        <Rows rows={table.rows} />
      ) : (
        <div className="card" data-testid="nothing-scored">
          <div className="eyebrow">Nothing scored yet</div>
          <p>{table.say.text.charAt(0).toUpperCase() + table.say.text.slice(1)}.</p>
        </div>
      )}
    </>
  );
}

export function RecordView({ answer }: { answer: TrackRecordAnswer | null }) {
  return (
    <>
      <h2 className="page-q">Can I trust these ranges?</h2>
      <Body answer={answer}>
        {(env, stale) => (
          <>
            <p className="page-sub">
              As of {day(env.as_of)}. Each row says how often earlier forecasts landed inside their
              80% range. The label comes from the engine, using a 95% interval on that share. No
              colour marks a row good or bad.
              {stale ? " These numbers are from an earlier upload." : ""}
            </p>
            <Table title="By when the forecast was made" table={env.data.by_made_at} />
            <Table title="By size" table={env.data.by_size} />
          </>
        )}
      </Body>
    </>
  );
}

export interface RecordScreenProps {
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
  load?: () => Promise<Reply>;
}

const loadRecord = () => call({ route: "track_record" });

export function RecordScreen({ refreshKey, onActivity, onLost, load = loadRecord }: RecordScreenProps) {
  const [answer] = useAnswer({ load, parse: parseTrackRecord, refreshKey, onActivity, onLost });
  return <RecordView answer={answer} />;
}
