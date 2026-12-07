import { useEffect, useState } from "react";
import type {
  CampaignRow,
  Estimated,
  HomePayload,
  Reason,
  UnavailableGroup,
} from "../../generated/contract";
import { type HomeAnswer, type Reply, call, isCallError, parseHome } from "../api";
import { count, day, money } from "../format";
import { RangeBar } from "../RangeBar";

type Metric = CampaignRow["figures"][number]["metric"];

const POLL_MS = 1500;

function estimate(row: CampaignRow, metric: Metric): Estimated | null {
  return row.figures.find((f) => f.metric === metric)?.number ?? null;
}

function uniqueReasons(groups: UnavailableGroup[]): Reason[] {
  const seen = new Map<string, Reason>();
  for (const group of groups) {
    for (const reason of group.reasons) {
      if (!seen.has(reason.say.text)) seen.set(reason.say.text, reason);
    }
  }
  return [...seen.values()];
}

function nothingUploaded(groups: UnavailableGroup[]): boolean {
  return groups.every((g) => g.reasons.some((r) => r.code === "no_cut"));
}

function Waiting({ waiting }: { waiting: number }) {
  if (waiting === 0) return null;
  return (
    <div className="card">
      <div className="eyebrow">Waiting on you</div>
      <div>
        <b>
          {waiting === 1 ? "1 recommendation" : `${waiting} recommendations`} waiting for a decision
        </b>
      </div>
    </div>
  );
}

function Reasons({ groups }: { groups: UnavailableGroup[] }) {
  const reasons = uniqueReasons(groups);
  if (reasons.length === 0) return null;
  return (
    <ul className="reasons">
      {reasons.map((reason) => (
        <li key={reason.say.text}>
          <span>{reason.say.text}</span>
          {reason.next_steps.map((step) => (
            <span className="muted next" key={step.label}>
              {step.label}
            </span>
          ))}
        </li>
      ))}
    </ul>
  );
}

function Empty({ data }: { data: HomePayload }) {
  const first = nothingUploaded(data.unavailable);
  return (
    <>
      <Waiting waiting={data.waiting} />
      <div className="card" data-testid={first ? "empty" : "too-early"}>
        <div className="eyebrow">{first ? "Nothing uploaded yet" : "Too early to say"}</div>
        <p>
          {first
            ? "No campaigns have been logged, so there is nothing to forecast."
            : "No campaign has enough days of data for an estimate yet."}
        </p>
        <Reasons groups={data.unavailable} />
      </div>
    </>
  );
}

function CampaignTable({ data }: { data: HomePayload }) {
  const scale =
    1.1 *
    Math.max(
      1,
      ...data.campaigns.map((row) => estimate(row, "conversions")?.value.hi ?? 0),
    );
  return (
    <table>
      <thead>
        <tr>
          <th>Campaign</th>
          <th className="r">So far</th>
          <th>Once late conversions arrive</th>
          <th className="r">Conversions</th>
          <th className="r">Cost per conversion</th>
        </tr>
      </thead>
      <tbody>
        {data.campaigns.map((row) => {
          const conversions = estimate(row, "conversions");
          const cpa = estimate(row, "cpa");
          return (
            <tr key={`${row.subject.platform}/${row.subject.account_key}/${row.subject.key}`}>
              <td>
                <span className="cname">{row.subject.name}</span>
                <span className="fig-sub">{row.subject.platform}</span>
              </td>
              {conversions ? (
                <>
                  <td className="r num">{count(conversions.so_far)}</td>
                  <td>
                    <RangeBar
                      soFar={conversions.so_far}
                      lo={conversions.value.lo}
                      point={conversions.value.point}
                      hi={conversions.value.hi}
                      scale={scale}
                      label={conversions.say.text}
                    />
                  </td>
                  <td className="r">
                    <span className="fig-main num">{count(conversions.value.point)}</span>
                    <span className="fig-sub num">
                      {count(conversions.value.lo)} to {count(conversions.value.hi)}
                    </span>
                  </td>
                </>
              ) : (
                <td colSpan={3} className="muted">
                  No conversions estimate for this campaign yet.
                </td>
              )}
              <td className="r">
                {cpa ? (
                  <>
                    <span className="fig-main num" title={cpa.say.text}>
                      {money(cpa.value.point)}
                    </span>
                    <span className="fig-sub num">
                      {money(cpa.value.lo)} to {money(cpa.value.hi)}
                    </span>
                  </>
                ) : (
                  <span className="muted" aria-label="Not available">
                    {"—"}
                  </span>
                )}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function Missing({ groups }: { groups: UnavailableGroup[] }) {
  if (groups.length === 0) return null;
  return (
    <>
      <div className="sec">Not available yet</div>
      {groups.map((group) => (
        <div className="card" key={group.title}>
          <div className="eyebrow">{group.title}</div>
          <Reasons groups={[group]} />
        </div>
      ))}
    </>
  );
}

function Loaded({ env, stale }: { env: { as_of: string; data: HomePayload }; stale: boolean }) {
  const { data } = env;
  return (
    <>
      <p className="page-sub">
        As of {day(env.as_of)}. The bar shows what has been seen so far, the{" "}
        {data.campaigns[0] ? rangeLevel(data.campaigns[0]) : 80}% range and the best estimate.
        {stale ? " These numbers are from an earlier upload." : ""}
      </p>
      {data.campaigns.length === 0 ? (
        <Empty data={data} />
      ) : (
        <>
          <Waiting waiting={data.waiting} />
          <CampaignTable data={data} />
          {data.total > data.campaigns.length ? (
            <p className="pending-note">
              Showing {data.campaigns.length} of {data.total} campaigns.
            </p>
          ) : null}
          <Missing groups={data.unavailable} />
        </>
      )}
    </>
  );
}

function rangeLevel(row: CampaignRow): number {
  const first = row.figures[0]?.number;
  return Math.round((first?.value.level ?? 0.8) * 100);
}

export function OverviewView({ answer }: { answer: HomeAnswer | null }) {
  return (
    <>
      <h2 className="page-q">Where will my campaigns end up, and what needs me?</h2>
      {answer === null ? (
        <p className="page-sub" role="status">
          Loading
        </p>
      ) : answer.kind === "fresh" ? (
        <Loaded env={answer.env} stale={false} />
      ) : answer.kind === "stale" ? (
        <Loaded env={answer.env} stale />
      ) : answer.kind === "computing" ? (
        <div className="card" role="status" data-testid="computing">
          <div className="eyebrow">Working on it</div>
          <p>{answer.job.say.text}</p>
        </div>
      ) : answer.kind === "failed" ? (
        <div className="card" role="alert" data-testid="failed">
          <div className="eyebrow">This answer could not be computed</div>
          <p>{answer.say.text}</p>
          <p className="muted">Upload again, or restart adperf.</p>
        </div>
      ) : (
        <div className="card" role="alert" data-testid="refused">
          <div className="eyebrow">The engine refused the request ({answer.status})</div>
          {answer.say ? <p>{answer.say.text}</p> : null}
        </div>
      )}
    </>
  );
}

export interface OverviewScreenProps {
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
  load?: () => Promise<Reply>;
}

const loadHome = () => call({ route: "home" });

export function OverviewScreen({
  refreshKey,
  onActivity,
  onLost,
  load = loadHome,
}: OverviewScreenProps) {
  const [answer, setAnswer] = useState<HomeAnswer | null>(null);

  useEffect(() => {
    let live = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const pull = async () => {
      try {
        const next = parseHome(await load());
        if (!live) return;
        setAnswer(next);
        const job = next.kind === "stale" || next.kind === "computing" ? next.job : null;
        onActivity(job ? job.say.text : null);
        if (job) timer = setTimeout(pull, POLL_MS);
      } catch (error) {
        if (!live) return;
        onActivity(null);
        if (isCallError(error)) onLost();
      }
    };
    void pull();
    return () => {
      live = false;
      if (timer) clearTimeout(timer);
      onActivity(null);
    };
  }, [refreshKey, load, onActivity, onLost]);

  return <OverviewView answer={answer} />;
}
