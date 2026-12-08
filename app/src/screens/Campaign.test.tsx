import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EnvelopeCampaignPayload } from "../../generated/contract";
import early from "../../fixtures/campaign_early.json";
import segmentsClear from "../../fixtures/segments_clear.json";
import { type CampaignAnswer, parseCampaign } from "../api";
import { count, day, dayShort, money } from "../format";
import { InspectProvider } from "../shared";
import { CampaignScreen, CampaignView } from "./Campaign";

const fresh = (body: unknown): CampaignAnswer => parseCampaign({ status: 200, body });
const earlyEnv = early as unknown as EnvelopeCampaignPayload;

function renderOnlyThirtyDay(): EnvelopeCampaignPayload {
  const body = structuredClone(earlyEnv);
  const group = structuredClone(body.data.horizons[0]);
  if (!group) throw new Error("fixture has no early group");
  group.analysis.params = "horizon=30";
  group.title = "Conversions by day 30 after delivery (30-day forecast)";
  for (const d of group.days) {
    d.number.value = { ...d.number.value, point: d.number.value.point * 1.4, hi: d.number.value.hi * 1.5 };
  }
  body.data.horizons.push(group);
  body.data.unavailable = body.data.unavailable.filter((u) => u.analysis.params !== "horizon=30");
  return body;
}

const view = (answer: CampaignAnswer | null, props: Partial<Parameters<typeof CampaignView>[0]> = {}) =>
  render(<CampaignView answer={answer} campaign="c1" onBack={vi.fn()} {...props} />);

describe("Campaign with a payload from the real engine", () => {
  it("shows the header figures: the by-day-7 total, its range, what is seen so far and cost per conversion", () => {
    view(fresh(early));
    const header = within(screen.getByTestId("campaign-header"));
    const conversions = earlyEnv.data.figures.find((f) => f.metric === "conversions")?.number;
    const cpa = earlyEnv.data.figures.find((f) => f.metric === "cpa")?.number;
    expect(conversions && cpa).toBeTruthy();
    expect(header.getByText(count(conversions?.value.point ?? 0))).toBeInTheDocument();
    expect(header.getByText(new RegExp(`${count(conversions?.so_far ?? 0)} so far`))).toBeInTheDocument();
    expect(header.getByText(money(cpa?.value.point ?? 0))).toBeInTheDocument();
    expect(header.getByRole("img")).toHaveAccessibleName(conversions?.say.text ?? "");
  });

  it("draws the daily chart and one table row per day with its range bar", () => {
    view(fresh(early));
    const days = earlyEnv.data.horizons[0]?.days ?? [];
    expect(screen.getByRole("img", { name: /Daily conversions by day 7/ })).toBeInTheDocument();
    const rows = screen.getAllByRole("row").slice(1);
    expect(rows).toHaveLength(days.length);
    const first = days[0];
    expect(within(rows[0] as HTMLElement).getByText(dayShort(first?.day ?? ""))).toBeInTheDocument();
    expect(within(rows[0] as HTMLElement).getByRole("img")).toHaveAccessibleName(first?.number.say.text ?? "");
  });

  it("says the 30-day forecast is unavailable, with the engine's reason and next step", () => {
    view(fresh(early));
    fireEvent.click(screen.getByRole("tab", { name: "30-day forecast" }));
    const box = within(screen.getByTestId("horizon-unavailable"));
    const thirty = earlyEnv.data.unavailable.find((u) => u.analysis.params === "horizon=30");
    const reason = thirty?.reasons[0];
    expect(reason).toBeDefined();
    expect(box.getByText(reason?.say.text ?? "")).toBeInTheDocument();
    expect(box.getByText(reason?.next_steps[0]?.label ?? "")).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("names the day the service gives for uploading again, not one the screen works out", () => {
    const body = structuredClone(earlyEnv);
    const thirty = body.data.unavailable.find((u) => u.analysis.params === "horizon=30");
    const reminder = thirty?.reasons[0]?.reminders[0];
    if (!thirty || !reminder) throw new Error("fixture has no 30-day reminder");
    reminder.on = "2031-07-04";
    const { unmount } = view(fresh(body));
    fireEvent.click(screen.getByRole("tab", { name: "30-day forecast" }));
    expect(screen.getByTestId("remind-on")).toHaveTextContent(day("2031-07-04"));
    unmount();
    for (const reason of thirty.reasons) reason.reminders = [];
    view(fresh(body));
    fireEvent.click(screen.getByRole("tab", { name: "30-day forecast" }));
    expect(screen.queryByTestId("remind-on")).not.toBeInTheDocument();
  });

  it("keeps the early and 30-day forecasts apart when both exist", () => {
    const body = renderOnlyThirtyDay();
    view(fresh(body));
    const early7 = screen.getAllByRole("row")[1] as HTMLElement;
    const earlyPoint = body.data.horizons[0]?.days[0]?.number.value.point ?? 0;
    expect(within(early7).getByText(count(earlyPoint))).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "30-day forecast" }));
    expect(screen.getByRole("columnheader", { name: "By day 30" })).toBeInTheDocument();
    const point30 = body.data.horizons[1]?.days[0]?.number.value.point ?? 0;
    expect(within(screen.getAllByRole("row")[1] as HTMLElement).getByText(count(point30))).toBeInTheDocument();
    expect(screen.getByText(/different number from the early forecast/)).toBeInTheDocument();
  });

  it("opens the inspector from a day's figure, a header figure and nothing else", () => {
    const open = vi.fn();
    render(
      <InspectProvider value={open}>
        <CampaignView answer={fresh(early)} campaign="c1" onBack={vi.fn()} />
      </InspectProvider>,
    );
    const first = earlyEnv.data.horizons[0]?.days[0];
    fireEvent.click(within(screen.getAllByRole("row")[1] as HTMLElement).getByRole("button"));
    expect(open).toHaveBeenLastCalledWith(first?.number.estimate_id, expect.any(HTMLElement));
    const conversions = earlyEnv.data.figures.find((f) => f.metric === "conversions")?.number;
    fireEvent.click(within(screen.getByTestId("campaign-header")).getAllByRole("button")[0] as HTMLElement);
    expect(open).toHaveBeenLastCalledWith(conversions?.estimate_id, expect.any(HTMLElement));
  });

  it("goes back", () => {
    const onBack = vi.fn();
    view(fresh(early), { onBack });
    fireEvent.click(screen.getByRole("button", { name: /Back/ }));
    expect(onBack).toHaveBeenCalledOnce();
  });

  it("shows the job's sentence while computing, with Back still there", () => {
    const job = { id: "j", kind: "recompute", state: "running", say: { code: "job.recompute", text: "Working." } };
    view(parseCampaign({ status: 202, body: { data: { state: "computing", job } } }));
    expect(screen.getByTestId("computing")).toHaveTextContent("Working.");
    expect(screen.getByRole("button", { name: /Back/ })).toBeInTheDocument();
  });
});

describe("CampaignScreen", () => {
  it("reads the campaign, then its segments when the Segments tab opens", async () => {
    const load = vi.fn(async () => ({ status: 200, body: early }));
    const segmentsLoad = vi.fn(async () => ({ status: 200, body: segmentsClear }));
    render(
      <CampaignScreen
        campaign="c1"
        onBack={vi.fn()}
        refreshKey={0}
        onActivity={vi.fn()}
        onLost={vi.fn()}
        load={load}
        segmentsLoad={segmentsLoad}
      />,
    );
    await waitFor(() => expect(screen.getByTestId("campaign-header")).toBeInTheDocument());
    expect(segmentsLoad).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("tab", { name: "Segments" }));
    await waitFor(() => expect(screen.getByText("Clear lead")).toBeInTheDocument());
    expect(segmentsLoad).toHaveBeenCalledOnce();
  });
});
