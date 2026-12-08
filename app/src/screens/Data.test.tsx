import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { EnvelopeCapabilitiesPayload, EnvelopeUploadsPayload } from "../../generated/contract";
import noUploads from "../../fixtures/home_no_uploads.json";
import early from "../../fixtures/readiness_early.json";
import uploadsEmpty from "../../fixtures/uploads_no_uploads.json";
import uploadsReady from "../../fixtures/uploads_ready.json";
import { type ReadinessAnswer, parseReadiness, parseUploads } from "../api";
import { count, day } from "../format";
import { DataView } from "./Data";

const fresh = (body: unknown): ReadinessAnswer => parseReadiness({ status: 200, body });
const heldEnv = uploadsReady as unknown as EnvelopeUploadsPayload;
const held = (body: unknown) => parseUploads({ status: 200, body });
const earlyEnv = early as unknown as EnvelopeCapabilitiesPayload;

describe("Data with a payload from the real engine", () => {
  it("marks what you can ask as available and each missing one with its reason and next step", () => {
    const { container } = render(<DataView answer={fresh(early)} uploads={null} />);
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
    render(<DataView answer={fresh(early)} uploads={null} />);
    expect(screen.getByText(/Upload the same dates again on or after/)).toBeInTheDocument();
  });

  it("shows the first-run welcome when nothing is uploaded", () => {
    render(<DataView answer={fresh(noUploads)} uploads={null} />);
    expect(screen.queryByText("Available")).not.toBeInTheDocument();
    expect(screen.getByTestId("welcome")).toBeInTheDocument();
  });
});

describe("Data uploads list from the real engine", () => {
  it("lists every upload newest first with file, known at, platform and rows", () => {
    render(<DataView answer={fresh(early)} uploads={held(uploadsReady)} />);
    const [head, ...body] = screen.getAllByRole("row");
    expect(within(head as HTMLElement).getAllByRole("columnheader").map((c) => c.textContent)).toEqual([
      "File",
      "Known at",
      "Platform",
      "Rows",
    ]);
    const rows = [...heldEnv.data.uploads].reverse();
    expect(body).toHaveLength(rows.length);
    for (const [i, row] of rows.entries()) {
      const cells = within(body[i] as HTMLElement).getAllByRole("cell");
      expect(cells[0]).toHaveTextContent(row.file);
      expect(cells[1]).toHaveTextContent(day(row.known_at));
      expect(cells[2]).toHaveTextContent(row.platform);
      expect(cells[3]).toHaveTextContent(count(row.rows));
    }
  });

  it("shows the engine's sentence when nothing has been uploaded", () => {
    render(<DataView answer={fresh(early)} uploads={held(uploadsEmpty)} />);
    expect(screen.getByTestId("uploads-empty")).toHaveTextContent(
      "Nothing has been uploaded yet. Upload an export to begin.",
    );
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("says Loading while the list is on its way", () => {
    render(<DataView answer={fresh(early)} uploads={null} />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("says the engine refused when the list is refused", () => {
    const refused = parseUploads({ status: 503, body: { data: { code: "x", text: "The engine is busy." } } });
    render(<DataView answer={fresh(early)} uploads={refused} />);
    expect(screen.getByTestId("refused")).toHaveTextContent("The engine is busy.");
  });
});
