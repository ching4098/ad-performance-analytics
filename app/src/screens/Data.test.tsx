import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { EnvelopeCapabilitiesPayload } from "../../generated/contract";
import emptyLedger from "../../fixtures/readiness_empty.json";
import early from "../../fixtures/readiness_early.json";
import { type ReadinessAnswer, parseReadiness } from "../api";
import { DataView } from "./Data";

const fresh = (body: unknown): ReadinessAnswer => parseReadiness({ status: 200, body });
const earlyEnv = early as unknown as EnvelopeCapabilitiesPayload;

describe("Data with a payload from the real engine", () => {
  it("marks what you can ask as available and each missing one with its reason and next step", () => {
    const { container } = render(<DataView answer={fresh(early)} />);
    const cards = [...container.querySelectorAll<HTMLElement>(".cap")];
    expect(cards).toHaveLength(earlyEnv.data.capabilities.length);
    for (const [i, row] of earlyEnv.data.capabilities.entries()) {
      const card = within(cards[i] as HTMLElement);
      expect(card.getByText(row.title)).toBeInTheDocument();
      if (row.availability.state === "supported") {
        expect(card.getByText("Available")).toBeInTheDocument();
      } else {
        expect(card.getByText("Not yet")).toBeInTheDocument();
        for (const reason of row.availability.reasons) {
          expect(card.getByText(reason.say.text)).toBeInTheDocument();
          for (const step of reason.next_steps) expect(card.getByText(step.label)).toBeInTheDocument();
        }
      }
    }
  });

  it("names the 30-day forecast's next step", () => {
    render(<DataView answer={fresh(early)} />);
    expect(screen.getByText(/Upload the same dates again on or after/)).toBeInTheDocument();
  });

  it("shows only what is missing when nothing is uploaded", () => {
    render(<DataView answer={fresh(emptyLedger)} />);
    expect(screen.queryByText("Available")).not.toBeInTheDocument();
    expect(screen.getAllByText("Not yet").length).toBeGreaterThan(0);
  });

  it("leaves a placeholder naming the missing uploads route and invents no file", () => {
    render(<DataView answer={fresh(early)} />);
    const gap = screen.getByTestId("uploads-gap");
    expect(gap).toHaveTextContent("uploads");
    expect(gap).toHaveTextContent("engine gap");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });
});
