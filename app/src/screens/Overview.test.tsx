import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EnvelopeHomePayload } from "../../generated/contract";
import ready from "../../fixtures/home_ready.json";
import noTotals from "../../fixtures/home_no_totals.json";
import tooEarly from "../../fixtures/home_too_early.json";
import { money } from "../format";
import { type HomeAnswer, type Reply, parseHome } from "../api";
import { InspectProvider } from "../shared";
import { OverviewScreen, OverviewView } from "./Overview";

const outOfRange = {
  code: "input.out_of_range",
  text: "limit must be between 1 and 1000 (got '0'). Use a value inside the allowed range.",
  kind: "out_of_range",
  field: "limit",
  next_steps: [{ label: "Correct the input and try again", command: "" }],
};
const fresh = (body: unknown): HomeAnswer => parseHome({ status: 200, body });
const readyEnv = ready as unknown as EnvelopeHomePayload;

const job = {
  id: "j1",
  kind: "recompute",
  state: "running",
  say: { code: "job.recompute", text: "Recomputing the answers for the new upload." },
};

describe("Overview with a payload from the real engine", () => {
  it("lists every campaign the payload holds with its so-far, range and cost per conversion", () => {
    render(<OverviewView answer={fresh(ready)} />);
    const rows = screen.getAllByRole("row").slice(1);
    expect(rows).toHaveLength(readyEnv.data.campaigns.length);
    for (const [i, campaign] of readyEnv.data.campaigns.entries()) {
      const row = within(rows[i] as HTMLElement);
      expect(row.getByText(campaign.subject.name)).toBeInTheDocument();
      const conversions = campaign.figures.find((f) => f.metric === "conversions");
      expect(conversions).toBeDefined();
      const bar = row.getByRole("img");
      expect(bar).toHaveAccessibleName(conversions?.number.say.text ?? "");
    }
    const first = readyEnv.data.campaigns[0];
    const cpa = first?.figures.find((f) => f.metric === "cpa")?.number;
    expect(cpa).toBeDefined();
    const formatted = money(cpa?.value.point ?? 0);
    expect(within(rows[0] as HTMLElement).getByText(formatted)).toBeInTheDocument();
  });

  it("titles the cost-per-conversion figure with the engine's sentence", () => {
    render(<OverviewView answer={fresh(ready)} />);
    const cpa = readyEnv.data.campaigns[0]?.figures.find((f) => f.metric === "cpa")?.number;
    if (!cpa) throw new Error("fixture has no cpa");
    const row = within(screen.getAllByRole("row")[1] as HTMLElement);
    expect(row.getByText(money(cpa.value.point)).closest("button")).toHaveAttribute("title", cpa.say.text);
  });

  it("says how many are waiting and what is not available yet", () => {
    render(<OverviewView answer={fresh(ready)} />);
    expect(screen.getByText(/waiting for a decision/)).toHaveTextContent(
      "4 recommendations waiting for a decision",
    );
    expect(screen.getByText("Not available yet")).toBeInTheDocument();
    for (const group of readyEnv.data.unavailable) {
      expect(screen.getByText(group.title)).toBeInTheDocument();
    }
  });

  it("uses the singular for one recommendation", () => {
    const one = { ...readyEnv, data: { ...readyEnv.data, waiting: 1 } };
    render(<OverviewView answer={fresh(one)} />);
    expect(screen.getByText(/waiting for a decision/)).toHaveTextContent(
      "1 recommendation waiting for a decision",
    );
  });

  it("states the range level from the payload and never draws a campaign it does not hold", () => {
    render(<OverviewView answer={fresh(ready)} />);
    expect(screen.getByText(/the 80% range/)).toBeInTheDocument();
    expect(screen.queryByText("C9")).not.toBeInTheDocument();
  });

  it("shows a too-early state that names what is missing, with no zero rows", () => {
    render(<OverviewView answer={fresh(tooEarly)} />);
    expect(screen.getByTestId("too-early")).toHaveTextContent("Too early to say");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    expect(screen.getAllByText(/Needs the same dates uploaded again/)[0]).toBeInTheDocument();
    expect(screen.getAllByText(/Upload the same dates again on or after/)[0]).toBeInTheDocument();
  });

  it("says the uploads hold no totals, not that nothing was uploaded, when only breakdowns are in the ledger", () => {
    render(<OverviewView answer={fresh(noTotals)} />);
    const card = screen.getByTestId("no-totals");
    expect(card).toHaveTextContent("No totals to forecast");
    expect(card).toHaveTextContent("Upload an export that includes totals");
    expect(card).not.toHaveTextContent("Nothing uploaded");
    expect(card).not.toHaveTextContent("No campaigns have been logged");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("renders a row with no conversions figure as no estimate, not as zero", () => {
    const body = structuredClone(ready) as unknown as EnvelopeHomePayload;
    const row = body.data.campaigns[1];
    if (!row) throw new Error("fixture has fewer than two campaigns");
    row.figures = row.figures.filter((f) => f.metric !== "conversions");
    render(<OverviewView answer={fresh(body)} />);
    expect(screen.getByText("No conversions estimate for this campaign yet.")).toBeInTheDocument();
  });

  it("says when the page is only part of the campaigns", () => {
    const body = structuredClone(ready) as unknown as EnvelopeHomePayload;
    body.data.total = 120;
    render(<OverviewView answer={fresh(body)} />);
    expect(screen.getByText("Showing 4 of 120 campaigns.")).toBeInTheDocument();
  });
});

describe("Overview opens the campaign and the inspector", () => {
  it("opens a campaign by its key from its name", () => {
    const onOpen = vi.fn();
    render(<OverviewView answer={fresh(ready)} onOpen={onOpen} />);
    const first = readyEnv.data.campaigns[0];
    fireEvent.click(screen.getByRole("button", { name: first?.subject.name ?? "" }));
    expect(onOpen).toHaveBeenCalledWith(first?.subject.key);
  });

  it("opens the inspector with the estimate id of the figure clicked", () => {
    const open = vi.fn();
    render(
      <InspectProvider value={open}>
        <OverviewView answer={fresh(ready)} />
      </InspectProvider>,
    );
    const first = readyEnv.data.campaigns[0];
    const conversions = first?.figures.find((f) => f.metric === "conversions")?.number;
    const row = screen.getAllByRole("row")[1] as HTMLElement;
    fireEvent.click(within(row).getAllByRole("button")[0] as HTMLElement);
    expect(open).toHaveBeenCalledWith(conversions?.estimate_id, expect.any(HTMLElement));
  });
});

describe("Overview for the service's other states", () => {
  it("keeps the old numbers on a stale answer and says they are old", () => {
    const answer = parseHome({
      status: 202,
      body: { data: { state: "stale", job, answer: ready } },
    });
    render(<OverviewView answer={answer} />);
    expect(screen.getAllByRole("row").length).toBeGreaterThan(1);
    expect(screen.getByText(/from an earlier upload/)).toBeInTheDocument();
  });

  it("shows the job's sentence while computing and no table", () => {
    const answer = parseHome({ status: 202, body: { data: { state: "computing", job } } });
    render(<OverviewView answer={answer} />);
    expect(screen.getByTestId("computing")).toHaveTextContent(job.say.text);
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("shows the failure's own sentence", () => {
    const say = { code: "service.failed", text: "The recompute failed: the ledger has no days." };
    const answer = parseHome({ status: 500, body: { data: { state: "failed", job, say } } });
    render(<OverviewView answer={answer} />);
    expect(screen.getByTestId("failed")).toHaveTextContent(say.text);
  });

  it("shows a refusal with its status", () => {
    const answer = parseHome({
      status: 400,
      body: { data: outOfRange },
    });
    render(<OverviewView answer={answer} />);
    expect(screen.getByTestId("refused")).toHaveTextContent("(400)");
  });
});

describe("OverviewScreen", () => {
  it("reports the job's sentence as activity, and polls until the answer is fresh", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const replies: Reply[] = [
      { status: 202, body: { data: { state: "computing", job } } },
      { status: 200, body: ready },
    ];
    const load = vi.fn(async () => replies.shift() ?? { status: 200, body: ready });
    const onActivity = vi.fn();
    render(<OverviewScreen refreshKey={0} onActivity={onActivity} onLost={vi.fn()} load={load} />);
    await waitFor(() => expect(onActivity).toHaveBeenCalledWith(job.say.text));
    await vi.advanceTimersByTimeAsync(1600);
    await waitFor(() => expect(screen.getAllByRole("row").length).toBeGreaterThan(1));
    expect(load).toHaveBeenCalledTimes(2);
    expect(onActivity).toHaveBeenLastCalledWith(null);
    vi.useRealTimers();
  });

  it("asks the shell to reconnect when the engine cannot be reached", async () => {
    const load = vi.fn(async () => {
      throw { kind: "unreachable", detail: "gone", refused: true };
    });
    const onLost = vi.fn();
    render(<OverviewScreen refreshKey={0} onActivity={vi.fn()} onLost={onLost} load={load} />);
    await waitFor(() => expect(onLost).toHaveBeenCalledTimes(1));
  });
});
