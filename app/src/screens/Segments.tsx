import { useCallback, useState } from "react";
import type { SegmentCut, SegmentsPayload } from "../../generated/contract";
import { type Reply, type SegmentsAnswer, call, parseSegments } from "../api";
import { METRIC_NAMES, metricValue } from "../format";
import { RangeBar } from "../RangeBar";
import { Body, ReasonList, WhyButton, useAnswer } from "../shared";

const UNCLEAR_WORDS = {
  too_close: "Too close to call",
  thin: "Too thin to rank",
  alone: "Only one segment",
} as const;

function Lead({ cut }: { cut: SegmentCut }) {
  if (cut.lead.state === "clear") {
    return <span className="chip">Clear lead</span>;
  }
  return <span className="chip quiet">{UNCLEAR_WORDS[cut.lead.why]}</span>;
}

const sentence = (cut: SegmentCut) =>
  cut.lead.state === "clear" ? cut.lead.rec.say.text : cut.lead.say.text;

const cap = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

function Ranked({ cut }: { cut: SegmentCut }) {
  const scale = 1.1 * Math.max(...cut.ranked.map((r) => r.value.hi), Number.EPSILON);
  return (
    <table>
      <thead>
        <tr>
          <th className="r">Rank</th>
          <th>Segment</th>
          <th>Range</th>
          <th className="r">{cap(METRIC_NAMES[cut.metric])}</th>
        </tr>
      </thead>
      <tbody>
        {cut.ranked.map((r) => (
          <tr key={r.estimate_id}>
            <td className="r num">{r.rank}</td>
            <td>{r.segment.values.join(", ")}</td>
            <td>
              <RangeBar
                soFar={0}
                lo={r.value.lo}
                point={r.value.point}
                hi={r.value.hi}
                scale={scale}
                label={r.say.text}
              />
            </td>
            <td className="r">
              <WhyButton id={r.estimate_id}>
                <span className="fig-main num">{metricValue(cut.metric, r.value.point)}</span>
                <span className="fig-sub num">
                  {metricValue(cut.metric, r.value.lo)} to {metricValue(cut.metric, r.value.hi)}
                </span>
              </WhyButton>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Cuts({ data }: { data: SegmentsPayload }) {
  const metrics = [...new Set(data.cuts.map((c) => c.metric))];
  const [chosen, setChosen] = useState<string>("all");
  const shown = chosen === "all" ? data.cuts : data.cuts.filter((c) => c.metric === chosen);
  const unclear = data.cuts.filter((c) => c.lead.state === "unclear").length;
  return (
    <>
      <p className="page-sub">
        Inside this campaign, which segment leads where?
        {unclear * 2 > data.cuts.length
          ? " Most answers are “too close to call”, which is the honest result."
          : ""}
      </p>
      {metrics.length > 1 ? (
        <p>
          Compare on{" "}
          <select
            className="pop"
            aria-label="Metric"
            value={chosen}
            onChange={(e) => setChosen(e.target.value)}
          >
            <option value="all">All</option>
            {metrics.map((m) => (
              <option key={m} value={m}>
                {cap(METRIC_NAMES[m])}
              </option>
            ))}
          </select>
        </p>
      ) : null}
      {data.cuts.length === 0 ? (
        <div className="card" data-testid="no-cuts">
          <div className="eyebrow">Nothing to compare</div>
          <p>This campaign has no segment answers yet.</p>
        </div>
      ) : null}
      {shown.map((cut) => (
        <div
          className="card cut"
          key={`${cut.analysis.params}/${cut.breakdown}`}
          data-lead={cut.lead.state === "clear" ? "clear" : cut.lead.why}
        >
          <div className="cut-head">
            <div>
              <div className="eyebrow">
                {cap(cut.breakdown)} &middot; {METRIC_NAMES[cut.metric]}
              </div>
              <div>{sentence(cut)}</div>
            </div>
            <Lead cut={cut} />
          </div>
          <Ranked cut={cut} />
        </div>
      ))}
      {data.unavailable.map((group) => (
        <div className="card" key={group.title}>
          <div className="eyebrow">{group.title}</div>
          <ReasonList reasons={group.reasons} />
        </div>
      ))}
    </>
  );
}

export function SegmentsView({ answer }: { answer: SegmentsAnswer | null }) {
  return <Body answer={answer}>{(env) => <Cuts data={env.data} />}</Body>;
}

export interface SegmentsScreenProps {
  campaign: string;
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
  load?: () => Promise<Reply>;
}

export function SegmentsScreen({
  campaign,
  refreshKey,
  onActivity,
  onLost,
  load,
}: SegmentsScreenProps) {
  const fetchSegments = useCallback(
    () => call({ route: "segments", campaign }),
    [campaign],
  );
  const [answer] = useAnswer({
    load: load ?? fetchSegments,
    parse: parseSegments,
    refreshKey,
    onActivity,
    onLost,
  });
  return <SegmentsView answer={answer} />;
}
