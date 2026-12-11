import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EnvelopeChangesPayload } from "../../generated/contract";
import shift from "../../fixtures/changes_shift.json";
import tooEarly from "../../fixtures/changes_too_early.json";
import { type ChangesAnswer, type Reply, parseChanges } from "../api";
import { count } from "../format";
import { InspectProvider } from "../shared";
import { ChangesScreen, ChangesView } from "./Changes";

const fresh = (body: unknown): ChangesAnswer => parseChanges({ status: 200, body });
const shiftEnv = shift as unknown as EnvelopeChangesPayload;
const earlyEnv = tooEarly as unknown as EnvelopeChangesPayload;
const job = {
  id: "j1",
  kind: "recompute",
  state: "running",
  say: { code: "job.recompute", text: "Recomputing the answers for the new upload." },
};

describe("Changes with a payload from the real engine", () => {
  it("shows the engine's summary sentences", () => {
    render(<ChangesView answer={fresh(shift)} />);
    for (const line of shiftEnv.data.summary.filter((s) => s.code !== "change.summary.window")) {
      expect(screen.getByText(line.text)).toBeInTheDocument();
    }
  });

  it("draws the drivers bar with each driver's share and direction", () => {
    render(<ChangesView answer={fresh(shift)} />);
    const bar = screen.getByRole("img", { name: /Share of the change by campaign/ });
    const driver = shiftEnv.data.drivers[0];
    expect(driver).toBeDefined();
    expect(bar).toHaveAccessibleName(new RegExp(`${driver?.name} 100%, down ${count(Math.abs(driver?.part ?? 0))}`));
    expect(bar).toHaveTextContent(`${driver?.name} 100%`);
  });

  it("folds a long driver list into the biggest four and an others bar", () => {
    const body = structuredClone(shift) as unknown as EnvelopeChangesPayload;
    body.data.drivers = Array.from({ length: 30 }, (_, i) => ({ name: `D${i}`, part: -(i + 1) }));
    render(<ChangesView answer={fresh(body)} />);
    const bar = screen.getByRole("img", { name: /Share of the change by campaign/ });
    expect(bar.children).toHaveLength(5);
    expect(bar).toHaveAccessibleName(/D29/);
    expect(bar).toHaveAccessibleName(/26 others/);
    expect(bar).not.toHaveAccessibleName(/D0 /);
  });

  it("moves labels of narrow drivers to a legend and keeps the full text on each segment", () => {
    const body = structuredClone(shift) as unknown as EnvelopeChangesPayload;
    body.data.drivers = [
      { name: "Big", part: -90 },
      { name: "Tiny", part: -3 },
    ];
    render(<ChangesView answer={fresh(body)} />);
    const bar = screen.getByRole("img", { name: /Share of the change by campaign/ });
    expect(bar).toHaveTextContent("Big 97%");
    expect(bar).not.toHaveTextContent("Tiny");
    expect(screen.getByTestId("drivers-legend")).toHaveTextContent("Tiny 3%");
    const tiny = bar.children[1] as HTMLElement;
    expect(tiny).toHaveAttribute("title", expect.stringContaining("Tiny 3%"));
    expect(tiny).toHaveAttribute("aria-label", expect.stringContaining("Tiny 3%"));
  });

  it("orders shifts, then steady, then too early, counts each group and caps the first render", () => {
    const body = structuredClone(shift) as unknown as EnvelopeChangesPayload;
    const base = body.data.campaigns[0] as (typeof body.data.campaigns)[number];
    const early = structuredClone(earlyEnv.data.campaigns[0]) as (typeof body.data.campaigns)[number];
    const steady = structuredClone(body.data.campaigns.find((c) => c.call === "steady") ?? base);
    const make = (row: typeof base, i: number) => ({
      ...structuredClone(row),
      subject: { ...row.subject, key: `k${i}`, name: `${row.call}-${i}` },
    });
    body.data.campaigns = [
      ...Array.from({ length: 60 }, (_, i) => make(early, i)),
      ...Array.from({ length: 30 }, (_, i) => make(steady, i)),
      ...Array.from({ length: 5 }, (_, i) => make(base, i)),
    ] as typeof body.data.campaigns;
    render(<ChangesView answer={fresh(body)} />);
    expect(screen.getByTestId("group-counts")).toHaveTextContent(
      `Real shifts ${count(body.data.campaigns.filter((c) => c.call === "shift").length)}`,
    );
    expect(screen.getByTestId("group-counts")).toHaveTextContent("Steady 30");
    expect(screen.getByTestId("group-counts")).toHaveTextContent("Too early to tell 60");
    const rows = screen.getAllByRole("row").slice(1);
    expect(rows).toHaveLength(50);
    const calls = rows.map((r) => r.getAttribute("data-call"));
    expect(calls.slice(0, 5)).toEqual(Array(5).fill("shift"));
    expect(calls[5]).toBe("steady");
    expect(calls.slice(5, 35)).toEqual(Array(30).fill("steady"));
    expect(calls.slice(35)).toEqual(Array(15).fill("too_early"));
    fireEvent.click(screen.getByRole("button", { name: "Show all 95" }));
    const all = screen.getAllByRole("row").slice(1);
    expect(all).toHaveLength(95);
    expect(all[94]?.getAttribute("data-call")).toBe("too_early");
    expect(screen.queryByRole("button", { name: /Show all/ })).not.toBeInTheDocument();
  });

  it("marks each campaign's call with a word and an arrow, and lists its numbers", () => {
    render(<ChangesView answer={fresh(shift)} />);
    const rows = screen.getAllByRole("row").slice(1);
    expect(rows).toHaveLength(shiftEnv.data.campaigns.length);
    for (const [i, campaign] of shiftEnv.data.campaigns.entries()) {
      const row = within(rows[i] as HTMLElement);
      expect(row.getByText(campaign.subject.name)).toBeInTheDocument();
      expect(row.getByText(campaign.headline.text)).toBeInTheDocument();
      if (campaign.call === "shift") {
        expect(row.getByText(/Real shift down/)).toBeInTheDocument();
        expect(rows[i]).toHaveTextContent("\u25BC");
        expect(row.getByText(`was ${count(campaign.totals.prev)}`)).toBeInTheDocument();
      } else {
        expect(row.getByText("Steady")).toBeInTheDocument();
        expect(rows[i]).toHaveTextContent("\u2248");
      }
    }
  });

  it("lists the real shift first with its path", () => {
    render(<ChangesView answer={fresh(shift)} />);
    const first = within(screen.getAllByRole("row")[1] as HTMLElement);
    expect(first.getByText(/Real shift/)).toBeInTheDocument();
    for (const step of shiftEnv.data.campaigns[0]?.path ?? []) {
      expect(first.getByText(step.text)).toBeInTheDocument();
    }
  });

  it("names both windows", () => {
    render(<ChangesView answer={fresh(shift)} />);
    expect(screen.getByText(/compared with/)).toBeInTheDocument();
  });

  it("marks every too-early campaign with the check date and no verdict", () => {
    render(<ChangesView answer={fresh(tooEarly)} />);
    const rows = screen.getAllByRole("row").slice(1);
    expect(rows).toHaveLength(earlyEnv.data.campaigns.length);
    for (const row of rows) {
      expect(row).toHaveAttribute("data-call", "too_early");
      expect(within(row).getByText("Too early")).toBeInTheDocument();
      expect(row).toHaveTextContent("\u25F7");
      expect(within(row).getByText(/Check on/)).toBeInTheDocument();
    }
    expect(screen.queryByText(/Real shift|Steady/)).not.toBeInTheDocument();
    expect(screen.getByTestId("all-too-early")).toHaveTextContent("Every campaign is too early");
  });

  it("does not say every campaign is too early when only some are", () => {
    render(<ChangesView answer={fresh(shift)} />);
    expect(screen.queryByTestId("all-too-early")).not.toBeInTheDocument();
  });

  it("says there is nothing to compare when no campaign has a window", () => {
    const body = structuredClone(shift) as unknown as EnvelopeChangesPayload;
    body.data.campaigns = [];
    body.data.drivers = [];
    render(<ChangesView answer={fresh(body)} />);
    expect(screen.getByTestId("no-changes")).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });
});

describe("Changes for the service's other states", () => {
  it("keeps the old numbers on a stale answer and says so", () => {
    render(
      <ChangesView
        answer={parseChanges({ status: 202, body: { data: { state: "stale", job, answer: shift } } })}
      />,
    );
    expect(screen.getAllByRole("row").length).toBeGreaterThan(1);
    expect(screen.getByText(/from an earlier upload/)).toBeInTheDocument();
  });

  it("shows the job's sentence while computing", () => {
    render(<ChangesView answer={parseChanges({ status: 202, body: { data: { state: "computing", job } } })} />);
    expect(screen.getByTestId("computing")).toHaveTextContent(job.say.text);
  });

  it("shows the failure and a refusal", () => {
    const say = { code: "service.failed", text: "The recompute failed." };
    const { unmount } = render(
      <ChangesView answer={parseChanges({ status: 500, body: { data: { state: "failed", job, say } } })} />,
    );
    expect(screen.getByTestId("failed")).toHaveTextContent(say.text);
    unmount();
    render(
      <ChangesView
        answer={parseChanges({
          status: 400,
          body: {
            data: {
              code: "input.bad_day",
              text: "since must be a real day written like 2026-03-02, on or after 2000-01-01 (got '2026-02-31'). Use a day written like 2026-03-02.",
              kind: "bad_day",
              field: "since",
              next_steps: [{ label: "Correct the input and try again", command: "" }],
            },
          },
        })}
      />,
    );
    expect(screen.getByTestId("refused")).toHaveTextContent("(400)");
  });
});

describe("ChangesScreen", () => {
  it("polls until the answer is fresh and reports the job as activity", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const replies: Reply[] = [
      { status: 202, body: { data: { state: "computing", job } } },
      { status: 200, body: shift },
    ];
    const load = vi.fn(async () => replies.shift() ?? { status: 200, body: shift });
    const onActivity = vi.fn();
    render(<ChangesScreen refreshKey={0} onActivity={onActivity} onLost={vi.fn()} load={load} />);
    await waitFor(() => expect(onActivity).toHaveBeenCalledWith(job.say.text));
    await vi.advanceTimersByTimeAsync(1600);
    await waitFor(() => expect(screen.getAllByRole("row").length).toBeGreaterThan(1));
    expect(onActivity).toHaveBeenLastCalledWith(null);
    vi.useRealTimers();
  });
});

describe("Changes opens the campaign and the inspector", () => {
  it("opens a campaign by its key from its name", () => {
    const onOpen = vi.fn();
    render(<ChangesView answer={fresh(shift)} onOpen={onOpen} />);
    const row = shiftEnv.data.campaigns[0];
    fireEvent.click(screen.getAllByRole("button", { name: row?.subject.name ?? "" })[0] as HTMLElement);
    expect(onOpen).toHaveBeenCalledWith(row?.subject.key);
  });

  it("opens the inspector with the row's estimate id", () => {
    const open = vi.fn();
    render(
      <InspectProvider value={open}>
        <ChangesView answer={fresh(shift)} />
      </InspectProvider>,
    );
    const body = screen.getAllByRole("row")[1] as HTMLElement;
    fireEvent.click(within(body).getByTitle("Why this number"));
    const first = shiftEnv.data.campaigns.find((c) => c.call === "shift") ?? shiftEnv.data.campaigns[0];
    expect(open).toHaveBeenCalledWith(first?.estimate_id, expect.any(HTMLElement));
  });
});
