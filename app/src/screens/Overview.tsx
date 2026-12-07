import type {
  CampaignRow,
  Estimated,
  HomePayload,
  Reason,
  UnavailableGroup,
} from "../../generated/contract";
import { type HomeAnswer, type Reply, call, parseHome } from "../api";
import { count, day, money } from "../format";
import { RangeBar } from "../RangeBar";
import { Body, CampaignLink, ReasonList, WhyButton, useAnswer } from "../shared";

type Metric = CampaignRow["figures"][number]["metric"];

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

function noTotals(groups: UnavailableGroup[]): boolean {
  return groups.some((g) => g.reasons.some((r) => r.code === "no_cut"));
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
  return <ReasonList reasons={uniqueReasons(groups)} />;
}

function Empty({ data }: { data: HomePayload }) {
  const first = noTotals(data.unavailable);
  return (
    <>
      <Waiting waiting={data.waiting} />
      <div className="card" data-testid={first ? "no-totals" : "too-early"}>
        <div className="eyebrow">{first ? "No totals to forecast" : "Too early to say"}</div>
        <p>
          {first
            ? "The uploads so far hold no totals, so there is nothing to forecast. Upload an export that includes totals."
            : "No campaign has enough days of data for an estimate yet."}
        </p>
        <Reasons groups={data.unavailable} />
      </div>
    </>
  );
}

function CampaignTable({ data, onOpen }: { data: HomePayload; onOpen?: (key: string) => void }) {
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
                <CampaignLink subject={row.subject} onOpen={onOpen} />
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
                    <WhyButton id={conversions.estimate_id}>
                      <span className="fig-main num">{count(conversions.value.point)}</span>
                      <span className="fig-sub num">
                        {count(conversions.value.lo)} to {count(conversions.value.hi)}
                      </span>
                    </WhyButton>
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
                    <WhyButton id={cpa.estimate_id} hint={cpa.say.text}>
                      <span className="fig-main num">{money(cpa.value.point)}</span>
                      <span className="fig-sub num">
                        {money(cpa.value.lo)} to {money(cpa.value.hi)}
                      </span>
                    </WhyButton>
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

function Loaded({
  env,
  stale,
  onOpen,
}: {
  env: { as_of: string; data: HomePayload };
  stale: boolean;
  onOpen?: (key: string) => void;
}) {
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
          <CampaignTable data={data} onOpen={onOpen} />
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

export function OverviewView({
  answer,
  onOpen,
}: {
  answer: HomeAnswer | null;
  onOpen?: (key: string) => void;
}) {
  return (
    <>
      <h2 className="page-q">Where will my campaigns end up, and what needs me?</h2>
      <Body answer={answer}>{(env, stale) => <Loaded env={env} stale={stale} onOpen={onOpen} />}</Body>
    </>
  );
}

export interface OverviewScreenProps {
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
  onOpen?: (key: string) => void;
  load?: () => Promise<Reply>;
}

const loadHome = () => call({ route: "home" });

export function OverviewScreen({
  refreshKey,
  onActivity,
  onLost,
  onOpen,
  load = loadHome,
}: OverviewScreenProps) {
  const [answer] = useAnswer({ load, parse: parseHome, refreshKey, onActivity, onLost });
  return <OverviewView answer={answer} onOpen={onOpen} />;
}
