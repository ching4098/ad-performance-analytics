import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EnvelopeExplainPayload } from "../generated/contract";
import calibrated from "../fixtures/why_calibrated.json";
import uncalibrated from "../fixtures/why_uncalibrated.json";
import { Inspector, InspectorView } from "./Inspector";
import { parseExplain } from "./api";

const calibratedEnv = calibrated as unknown as EnvelopeExplainPayload;

describe("Inspector with payloads from the real engine", () => {
  it("shows the headline, steps, caveats, track record and source uploads", () => {
    render(<InspectorView answer={parseExplain({ status: 200, body: calibrated })} />);
    const { data } = calibratedEnv;
    expect(screen.getByRole("heading", { name: data.headline.text })).toBeInTheDocument();
    for (const step of data.because) expect(screen.getByText(step.text)).toBeInTheDocument();
    for (const caveat of data.caveats) expect(screen.getByText(caveat.text)).toBeInTheDocument();
    if (data.track_record.state !== "calibrated") throw new Error("fixture is not calibrated");
    expect(screen.getByTestId("inspector-record")).toHaveTextContent(data.track_record.say.text);
    for (const id of data.uploads) expect(screen.getByText(id)).toBeInTheDocument();
  });

  it("says no forecasts were scored when the track record is empty", () => {
    render(<InspectorView answer={parseExplain({ status: 200, body: uncalibrated })} />);
    expect(screen.getByTestId("inspector-record")).toHaveTextContent("No earlier forecasts");
  });

  it("reads why/{id} for the clicked figure and closes on Escape", async () => {
    const load = vi.fn(async () => ({ status: 200, body: calibrated }));
    const onClose = vi.fn();
    render(<Inspector estimateId="abc" onClose={onClose} load={load} />);
    await waitFor(() => expect(screen.getByText(calibratedEnv.data.headline.text)).toBeInTheDocument());
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalledOnce();
  });

  it("closes from its button", () => {
    const onClose = vi.fn();
    render(<Inspector estimateId="abc" onClose={onClose} load={async () => ({ status: 200, body: calibrated })} />);
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(onClose).toHaveBeenCalledOnce();
  });

  it("shows the engine's refusal for an unknown estimate", async () => {
    const say = { code: "service.no_such_estimate", text: "no such estimate" };
    render(<Inspector estimateId="zz" onClose={vi.fn()} load={async () => ({ status: 404, body: { data: say } })} />);
    await waitFor(() => expect(screen.getByTestId("refused")).toHaveTextContent("no such estimate"));
  });
});
