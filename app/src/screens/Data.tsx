import type { CapabilityRow, UploadRow } from "../../generated/contract";
import {
  type ReadinessAnswer,
  type Reply,
  type UploadsAnswer,
  call,
  parseReadiness,
  parseUploads,
} from "../api";
import { count, day } from "../format";
import { Body, NotAnswered, ReasonList, useAnswer } from "../shared";

function Capability({ row }: { row: CapabilityRow }) {
  const ok = row.availability.state === "supported";
  return (
    <div className="card cap" data-state={row.availability.state}>
      <div className="cut-head">
        <div>
          <b>{row.title}</b>
          <div className="muted">
            By {row.scope.level}
            {row.scope.breakdown ? `, by ${row.scope.breakdown}` : ""}
          </div>
        </div>
        {ok ? <span className="chip">Available</span> : <span className="chip quiet">Not yet</span>}
      </div>
      {row.availability.state === "unavailable" ? (
        <ReasonList reasons={row.availability.reasons} />
      ) : null}
    </div>
  );
}

function UploadTable({ rows }: { rows: UploadRow[] }) {
  return (
    <table>
      <thead>
        <tr>
          <th>File</th>
          <th>Known at</th>
          <th>Platform</th>
          <th className="r">Rows</th>
        </tr>
      </thead>
      <tbody>
        {[...rows].reverse().map((row) => (
          <tr key={row.upload_id}>
            <td className="cname">{row.file}</td>
            <td>{day(row.known_at)}</td>
            <td>{row.platform}</td>
            <td className="r num">{count(row.rows)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function UploadsSection({ answer }: { answer: UploadsAnswer | null }) {
  if (answer === null) {
    return (
      <p className="muted" role="status">
        Loading
      </p>
    );
  }
  if (answer.kind === "fresh" || answer.kind === "stale") {
    return <UploadTable rows={answer.env.data.uploads} />;
  }
  if (answer.kind === "empty") {
    return (
      <p className="muted" data-testid="uploads-empty">
        {answer.reason.say.text}
      </p>
    );
  }
  return <NotAnswered answer={answer} />;
}

export function DataView({
  answer,
  uploads,
}: {
  answer: ReadinessAnswer | null;
  uploads: UploadsAnswer | null;
}) {
  return (
    <>
      <h2 className="page-q">What have I given it, and what would unlock more?</h2>
      <Body answer={answer}>
        {(env, stale) => (
          <>
            <p className="page-sub">
              As of {day(env.as_of)}.{stale ? " These answers are from an earlier upload." : ""}
            </p>
            <div className="sec">What you can ask</div>
            {env.data.capabilities.map((row) => (
              <Capability key={`${row.analysis.name}/${row.analysis.params}`} row={row} />
            ))}
            <div className="sec">Uploads</div>
            <UploadsSection answer={uploads} />
          </>
        )}
      </Body>
    </>
  );
}

export interface DataScreenProps {
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
  load?: () => Promise<Reply>;
  loadUploads?: () => Promise<Reply>;
}

const loadReadiness = () => call({ route: "readiness" });
const loadUploadList = () => call({ route: "uploads" });

export function DataScreen({
  refreshKey,
  onActivity,
  onLost,
  load = loadReadiness,
  loadUploads = loadUploadList,
}: DataScreenProps) {
  const [answer] = useAnswer({ load, parse: parseReadiness, refreshKey, onActivity, onLost });
  const [uploads] = useAnswer({ load: loadUploads, parse: parseUploads, refreshKey, onLost });
  return <DataView answer={answer} uploads={uploads} />;
}
