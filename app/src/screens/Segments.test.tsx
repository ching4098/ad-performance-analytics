import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { EnvelopeSegmentsPayload } from "../../generated/contract";
import alone from "../../fixtures/segments_alone.json";
import clear from "../../fixtures/segments_clear.json";
import thin from "../../fixtures/segments_thin.json";
import close from "../../fixtures/segments_too_close.json";
import { type SegmentsAnswer, parseSegments } from "../api";
import { percent } from "../format";
import { SegmentsView } from "./Segments";

const fresh = (body: unknown): SegmentsAnswer => parseSegments({ status: 200, body });
const cutOf = (body: unknown) => (body as EnvelopeSegmentsPayload).data.cuts[0];

describe("Segments with payloads from the real engine", () => {
  it("shows a clear lead with the engine's recommendation sentence and a range per segment", () => {
    render(<SegmentsView answer={fresh(clear)} />);
    const cut = cutOf(clear);
    if (cut?.lead.state !== "clear") throw new Error("fixture lead is not clear");
    expect(screen.getByText("Clear lead")).toBeInTheDocument();
    expect(screen.getByText(cut.lead.rec.say.text)).toBeInTheDocument();
    const rows = screen.getAllByRole("row").slice(1);
    expect(rows).toHaveLength(cut.ranked.length);
    const top = cut.ranked[0];
    expect(within(rows[0] as HTMLElement).getByText(percent(top?.value.point ?? 0))).toBeInTheDocument();
    expect(within(rows[0] as HTMLElement).getByRole("img")).toHaveAccessibleName(top?.say.text ?? "");
  });

  it.each([
    ["too_close", close, "Too close to call"],
    ["thin", thin, "Too thin to rank"],
    ["alone", alone, "Only one segment"],
  ])("says %s in the engine's words and styles it as normal", (why, body, word) => {
    render(<SegmentsView answer={fresh(body)} />);
    const cut = cutOf(body);
    if (cut?.lead.state !== "unclear") throw new Error("fixture lead is not unclear");
    expect(cut.lead.why).toBe(why);
    expect(screen.getByText(cut.lead.say.text)).toBeInTheDocument();
    const chip = screen.getByText(word);
    expect(chip).toHaveClass("chip", "quiet");
    expect(chip).not.toHaveClass("accent");
    expect(chip.closest(".cut")).toHaveAttribute("data-lead", why);
  });

  it("lists the unavailable conversion-rate cut with its reason", () => {
    render(<SegmentsView answer={fresh(clear)} />);
    const group = (clear as unknown as EnvelopeSegmentsPayload).data.unavailable[0];
    expect(screen.getByText(group?.reasons[0].say.text ?? "")).toBeInTheDocument();
  });

  it("does not claim most answers are too close to call above a clear lead", () => {
    render(<SegmentsView answer={fresh(clear)} />);
    expect(screen.queryByText(/too close to call/)).not.toBeInTheDocument();
  });

  it("says most answers are too close to call only when most cuts are unclear", () => {
    render(<SegmentsView answer={fresh(close)} />);
    expect(screen.getByText(/Most answers are/)).toBeInTheDocument();
  });
});
