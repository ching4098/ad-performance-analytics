import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { EnvelopeTrackRecordPayload } from "../../generated/contract";
import empty from "../../fixtures/track_record_empty.json";
import scored from "../../fixtures/track_record_scored.json";
import { type TrackRecordAnswer, parseTrackRecord } from "../api";
import { wholePercent, wilson } from "../format";
import { RecordView, kindOf } from "./Record";

const fresh = (body: unknown): TrackRecordAnswer => parseTrackRecord({ status: 200, body });
const scoredEnv = scored as unknown as EnvelopeTrackRecordPayload;
const rowsOf = (env: EnvelopeTrackRecordPayload) => {
  const table = env.data.by_made_at;
  if (table.kind !== "scored") throw new Error("fixture is not scored");
  return table.rows;
};

describe("Track Record with a payload from the real engine", () => {
  it("gives each row its coverage against the aim, with the 95% interval", () => {
    render(<RecordView answer={fresh(scored)} />);
    const rows = rowsOf(scoredEnv);
    const first = rows[0];
    if (!first) throw new Error("no rows");
    const [lo, hi] = wilson(first.in_range.corrected, first.n);
    const bar = screen.getAllByRole("img")[0] as HTMLElement;
    expect(bar).toHaveAccessibleName(
      new RegExp(
        `${wholePercent(first.in_range.corrected)} landed in range, 95% interval ${wholePercent(lo)} to ${wholePercent(hi)}.*Aim ${wholePercent(first.in_range.target)}`,
      ),
    );
  });

  it("shows the engine's honesty label for every row, including too few to judge", () => {
    render(<RecordView answer={fresh(scored)} />);
    const tables = screen.getAllByRole("table");
    const made = within(tables[0] as HTMLElement).getAllByRole("row").slice(1);
    const rows = rowsOf(scoredEnv);
    expect(made).toHaveLength(rows.length);
    const few = rows.findIndex((r) => r.label.code === "too_few_to_judge");
    expect(few).toBeGreaterThanOrEqual(0);
    const fewRow = within(made[few] as HTMLElement);
    expect(fewRow.getByText("Too few to judge")).toBeInTheDocument();
    expect(fewRow.getByText(rows[few]?.label.say.text ?? "")).toBeInTheDocument();
    expect(made[few]).toHaveAttribute("data-label", "too_few_to_judge");
  });

  it("agrees with the engine: the interval's width and position give the label it sent", () => {
    for (const table of [scoredEnv.data.by_made_at, scoredEnv.data.by_size]) {
      if (table.kind !== "scored") continue;
      for (const row of table.rows) {
        const [lo, hi] = wilson(row.in_range.corrected, row.n);
        const target = row.in_range.target;
        const expected =
          hi - lo > 0.2 ? "too_few_to_judge" : lo <= target && target <= hi ? "about_right" : lo > target ? "too_wide" : "too_narrow";
        expect(row.label.code, `${row.stratum} n=${row.n}`).toBe(expected);
      }
    }
  });

  it("marks no label with a colour class that judges it", () => {
    const body = structuredClone(scoredEnv);
    const rows = rowsOf(body);
    const codes = ["about_right", "too_wide", "too_narrow", "too_few_to_judge"] as const;
    for (const [i, row] of rows.slice(0, 4).entries()) {
      row.label = { code: codes[i] ?? "about_right", say: { code: `record.${codes[i]}`, text: `Label ${codes[i]}` } };
    }
    render(<RecordView answer={fresh(body)} />);
    const chips = ["About right", "Too wide", "Too narrow", "Too few to judge"].map((t) =>
      screen.getAllByText(t).find((el) => el.classList.contains("chip")),
    );
    for (const chip of chips) {
      expect(chip?.className).toBe("chip quiet");
    }
  });

  it("describes a row's kind of forecast in words", () => {
    expect(kindOf({ name: "delay_forecast", version: 5, params: "horizon=7" }, "age=1d")).toBe(
      "Daily forecast (early, by day 7) · made 1 day in",
    );
  });

  it("says nothing is scored yet when the engine has scored nothing", () => {
    render(<RecordView answer={fresh(empty)} />);
    expect(screen.getAllByTestId("nothing-scored")).toHaveLength(2);
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });
});
