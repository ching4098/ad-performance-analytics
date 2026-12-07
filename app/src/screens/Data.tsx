import type { CapabilityRow } from "../../generated/contract";
import { type ReadinessAnswer, type Reply, call, parseReadiness } from "../api";
import { day } from "../format";
import { Body, ReasonList, useAnswer } from "../shared";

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

export function DataView({ answer }: { answer: ReadinessAnswer | null }) {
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
            <div className="card gap" data-testid="uploads-gap">
              <div className="eyebrow">Not served yet</div>
              <p>
                The engine has no route that lists the files you have uploaded, so they cannot be
                shown here. This is an engine gap: it needs an <code>uploads</code> list route.
              </p>
            </div>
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
}

const loadReadiness = () => call({ route: "readiness" });

export function DataScreen({ refreshKey, onActivity, onLost, load = loadReadiness }: DataScreenProps) {
  const [answer] = useAnswer({ load, parse: parseReadiness, refreshKey, onActivity, onLost });
  return <DataView answer={answer} />;
}
