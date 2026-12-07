import { render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EnvelopeChangesPayload } from "../../generated/contract";
import shift from "../../fixtures/changes_shift.json";
import tooEarly from "../../fixtures/changes_too_early.json";
import { type ChangesAnswer, type Reply, parseChanges } from "../api";
import { count } from "../format";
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
    expect(bar).toHaveTextContent("D29");
    expect(bar).toHaveTextContent("26 others");
    expect(bar).not.toHaveTextContent("D0 ");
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
        answer={parseChanges({ status: 400, body: { data: { code: "service.bad_day", text: "since" } } })}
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
