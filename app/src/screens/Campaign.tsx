import { useCallback, useState } from "react";
import type {
  CampaignPayload,
  DaysGroup,
  Estimated,
  UnavailableGroup,
} from "../../generated/contract";
import { type CampaignAnswer, type Reply, call, parseCampaign } from "../api";
import { DayChart } from "../DayChart";
import { count, day, dayShort, money } from "../format";
import { RangeBar } from "../RangeBar";
import { Body, ReasonList, WhyButton, useAnswer } from "../shared";
import { SegmentsScreen } from "./Segments";

type Tab = "days" | "segments";
type Horizon = 7 | 30;

const HORIZONS: { days: Horizon; label: string; note: string }[] = [
  {
    days: 7,
    label: "Early (by day 7)",
    note: "Each day's conversions counted up to seven days after delivery. The older the day, the narrower its range, because late conversions have mostly arrived.",
  },
  {
    days: 30,
    label: "30-day forecast",
    note: "Each day's conversions counted up to thirty days after delivery. This is a different number from the early forecast for the same day, not a revision of it.",
  },
];

const horizonOf = (params: string): number | null => {
  const match = /(?:^|,)horizon=(\d+)(?:,|$)/.exec(params);
  return match ? Number(match[1]) : null;
};

function groupFor(data: CampaignPayload, horizon: Horizon): DaysGroup | undefined {
  return data.horizons.find((g) => horizonOf(g.analysis.params) === horizon);
}

function unavailableFor(data: CampaignPayload, horizon: Horizon): UnavailableGroup | undefined {
  return data.unavailable.find(
    (g) => g.analysis.name === "delay_forecast" && horizonOf(g.analysis.params) === horizon,
  );
}

function otherUnavailable(data: CampaignPayload): UnavailableGroup[] {
  return data.unavailable.filter((g) => g.analysis.name !== "delay_forecast");
}

function Header({ data }: { data: CampaignPayload }) {
  const find = (metric: "conversions" | "cpa"): Estimated | null =>
    data.figures.find((f) => f.metric === metric)?.number ?? null;
  const conversions = find("conversions");
  const cpa = find("cpa");
  return (
    <div className="card headline" data-testid="campaign-header">
      {conversions ? (
        <>
          <div>
            <div className="eyebrow">Conversions by day 7</div>
            <WhyButton id={conversions.estimate_id}>
              <span className="big num">{count(conversions.value.point)}</span>
            </WhyButton>
            <div className="muted num">
              {Math.round(conversions.value.level * 100)}% range {count(conversions.value.lo)} to{" "}
              {count(conversions.value.hi)} &middot; {count(conversions.so_far)} so far
            </div>
          </div>
          <div className="grow">
            <RangeBar
              soFar={conversions.so_far}
              lo={conversions.value.lo}
              point={conversions.value.point}
              hi={conversions.value.hi}
              scale={conversions.value.hi * 1.15}
              label={conversions.say.text}
            />
          </div>
        </>
      ) : (
        <div className="muted">No conversions estimate for this campaign yet.</div>
      )}
      {cpa ? (
        <div>
          <div className="eyebrow">Cost per conversion</div>
          <WhyButton id={cpa.estimate_id}>
            <span className="big num">{money(cpa.value.point)}</span>
          </WhyButton>
          <div className="muted num">
            {money(cpa.value.lo)} to {money(cpa.value.hi)}
          </div>
        </div>
      ) : null}
    </div>
  );
}

function Days({ group, horizon }: { group: DaysGroup; horizon: Horizon }) {
  const days = [...group.days].sort((a, b) => a.day.localeCompare(b.day));
  const scale = 1.1 * Math.max(1, ...days.map((d) => d.number.value.hi));
  const label = `Daily conversions by day ${horizon}: best estimate with the ${Math.round(
    (days[0]?.number.value.level ?? 0.8) * 100,
  )}% range and what has been seen so far`;
  return (
    <>
      <DayChart
        label={label}
        days={days.map((d) => ({
          day: d.day,
          lo: d.number.value.lo,
          point: d.number.value.point,
          hi: d.number.value.hi,
          seen: d.number.so_far,
        }))}
      />
      <p className="legend muted">
        Shaded band: the range. Solid line: the best estimate. Dashed line: seen so far.
      </p>
      <table>
        <thead>
          <tr>
            <th>Delivered</th>
            <th className="r">So far</th>
            <th>Range</th>
            <th className="r">By day {horizon}</th>
          </tr>
        </thead>
        <tbody>
          {days.map((d) => (
            <tr key={d.day}>
              <td>{dayShort(d.day)}</td>
              <td className="r num">{count(d.number.so_far)}</td>
              <td>
                <RangeBar
                  soFar={d.number.so_far}
                  lo={d.number.value.lo}
                  point={d.number.value.point}
                  hi={d.number.value.hi}
                  scale={scale}
                  label={d.number.say.text}
                />
              </td>
              <td className="r">
                <WhyButton id={d.number.estimate_id}>
                  <span className="fig-main num">{count(d.number.value.point)}</span>
                  <span className="fig-sub num">
                    {count(d.number.value.lo)} to {count(d.number.value.hi)}
                  </span>
                </WhyButton>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

function Horizons({ data }: { data: CampaignPayload }) {
  const [horizon, setHorizon] = useState<Horizon>(7);
  const current = HORIZONS.find((h) => h.days === horizon) ?? HORIZONS[0];
  const group = groupFor(data, horizon);
  const missing = unavailableFor(data, horizon);
  const reminder = missing?.reasons.flatMap((reason) => reason.reminders)[0];
  return (
    <>
      <div className="tabs" role="tablist" aria-label="Horizon">
        {HORIZONS.map((h) => (
          <button
            key={h.days}
            role="tab"
            aria-selected={h.days === horizon}
            onClick={() => setHorizon(h.days)}
          >
            {h.label}
          </button>
        ))}
      </div>
      {group ? (
        <>
          <Days group={group} horizon={horizon} />
          <p className="pending-note">{current?.note}</p>
        </>
      ) : (
        <div className="card" data-testid="horizon-unavailable">
          <div className="eyebrow">{current?.label}</div>
          <p>
            <b>This forecast is not available yet.</b>
          </p>
          {missing ? (
            <ReasonList reasons={missing.reasons} />
          ) : (
            <p className="muted">The engine reported nothing for this horizon.</p>
          )}
          {reminder ? (
            <p data-testid="remind-on">
              Earliest day to upload again: <b>{day(reminder.on)}</b>
            </p>
          ) : null}
        </div>
      )}
    </>
  );
}

function ByDay({ data }: { data: CampaignPayload }) {
  const rest = otherUnavailable(data);
  return (
    <>
      <Horizons data={data} />
      {rest.length > 0 ? (
        <>
          <div className="sec">Not available yet</div>
          {rest.map((group) => (
            <div className="card" key={group.title}>
              <div className="eyebrow">{group.title}</div>
              <ReasonList reasons={group.reasons} />
            </div>
          ))}
        </>
      ) : null}
    </>
  );
}

function Loaded({
  env,
  stale,
  campaign,
  tab,
  setTab,
  segmentsLoad,
  refreshKey,
  onActivity,
  onLost,
}: {
  env: { as_of: string; data: CampaignPayload };
  stale: boolean;
  campaign: string;
  tab: Tab;
  setTab: (tab: Tab) => void;
  segmentsLoad?: () => Promise<Reply>;
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
}) {
  const { data } = env;
  return (
    <>
      <h2 className="page-q">How is {data.subject.name} landing, day by day?</h2>
      <p className="page-sub">
        As of {day(env.as_of)}. {data.subject.platform}.
        {stale ? " These numbers are from an earlier upload." : ""}
      </p>
      <Header data={data} />
      <div className="tabs" role="tablist" aria-label="Campaign">
        <button role="tab" aria-selected={tab === "days"} onClick={() => setTab("days")}>
          By day
        </button>
        <button role="tab" aria-selected={tab === "segments"} onClick={() => setTab("segments")}>
          Segments
        </button>
      </div>
      {tab === "days" ? (
        <ByDay data={data} />
      ) : (
        <SegmentsScreen
          campaign={campaign}
          refreshKey={refreshKey}
          onActivity={onActivity}
          onLost={onLost}
          load={segmentsLoad}
        />
      )}
    </>
  );
}

export function CampaignView({
  answer,
  campaign,
  onBack,
  refreshKey = 0,
  onActivity = () => {},
  onLost = () => {},
  segmentsLoad,
}: {
  answer: CampaignAnswer | null;
  campaign: string;
  onBack: () => void;
  refreshKey?: number;
  onActivity?: (text: string | null) => void;
  onLost?: () => void;
  segmentsLoad?: () => Promise<Reply>;
}) {
  const [tab, setTab] = useState<Tab>("days");
  return (
    <>
      <button className="back" onClick={onBack}>
        <span aria-hidden="true">{"‹"}</span> Back
      </button>
      <Body answer={answer}>
        {(env, stale) => (
          <Loaded
            env={env}
            stale={stale}
            campaign={campaign}
            tab={tab}
            setTab={setTab}
            segmentsLoad={segmentsLoad}
            refreshKey={refreshKey}
            onActivity={onActivity}
            onLost={onLost}
          />
        )}
      </Body>
    </>
  );
}

export interface CampaignScreenProps {
  campaign: string;
  onBack: () => void;
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
  load?: () => Promise<Reply>;
  segmentsLoad?: () => Promise<Reply>;
}

export function CampaignScreen({
  campaign,
  onBack,
  refreshKey,
  onActivity,
  onLost,
  load,
  segmentsLoad,
}: CampaignScreenProps) {
  const fetchCampaign = useCallback(() => call({ route: "campaign", id: campaign }), [campaign]);
  const [answer] = useAnswer({
    load: load ?? fetchCampaign,
    parse: parseCampaign,
    refreshKey,
    onActivity,
    onLost,
  });
  return (
    <CampaignView
      answer={answer}
      campaign={campaign}
      onBack={onBack}
      refreshKey={refreshKey}
      onActivity={onActivity}
      onLost={onLost}
      segmentsLoad={segmentsLoad}
    />
  );
}
