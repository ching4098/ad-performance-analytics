import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EnvelopeExplainPayload } from "../generated/contract";
import calibrated from "../fixtures/why_calibrated.json";
import uncalibrated from "../fixtures/why_uncalibrated.json";
import { Inspector, InspectorView, useInspector } from "./Inspector";
import { InspectProvider, WhyButton } from "./shared";
import { parseExplain } from "./api";
import { day } from "./format";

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
    expect(data.sources.length).toBeGreaterThan(0);
    for (const source of data.sources) {
      expect(screen.getByText(source.file)).toBeInTheDocument();
      expect(screen.getByText(new RegExp(`known ${day(source.known_at)}`))).toBeInTheDocument();
      expect(screen.queryByText(source.upload_id)).not.toBeInTheDocument();
    }
  });

  it("falls back to the bare id for a source upload the ledger does not describe", () => {
    const body = structuredClone(calibratedEnv);
    body.data.sources = [];
    render(<InspectorView answer={parseExplain({ status: 200, body })} />);
    for (const id of body.data.uploads) expect(screen.getByText(id)).toBeInTheDocument();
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

  it("is a labelled complementary region", () => {
    render(<Inspector estimateId="abc" onClose={vi.fn()} load={async () => ({ status: 200, body: calibrated })} />);
    expect(screen.getByRole("complementary", { name: "Why this number" })).toBeInTheDocument();
  });

  it("moves focus into the panel when it opens", () => {
    render(<Inspector estimateId="abc" onClose={vi.fn()} load={async () => ({ status: 200, body: calibrated })} />);
    expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();
  });
});

function Host() {
  const { inspecting, open, close } = useInspector();
  return (
    <InspectProvider value={open}>
      <WhyButton id="one">first figure</WhyButton>
      <WhyButton id="two">second figure</WhyButton>
      {inspecting ? (
        <Inspector key={inspecting} estimateId={inspecting} onClose={close} load={async () => ({ status: 200, body: calibrated })} />
      ) : null}
    </InspectProvider>
  );
}

describe("Inspector focus", () => {
  it("returns focus to the figure that opened it, on Close and on Escape", () => {
    render(<Host />);
    const second = screen.getByRole("button", { name: "second figure" });
    fireEvent.click(second);
    expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByTestId("inspector")).not.toBeInTheDocument();
    expect(second).toHaveFocus();
    fireEvent.click(second);
    fireEvent.keyDown(window, { key: "Escape" });
    expect(second).toHaveFocus();
  });

  it("returns focus to the latest figure when another figure is chosen while open", () => {
    render(<Host />);
    fireEvent.click(screen.getByRole("button", { name: "first figure" }));
    const second = screen.getByRole("button", { name: "second figure" });
    fireEvent.click(second);
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(second).toHaveFocus();
  });

  it("does not trap focus: the panel is not modal", () => {
    render(<Host />);
    fireEvent.click(screen.getByRole("button", { name: "first figure" }));
    expect(screen.getByTestId("inspector")).not.toHaveAttribute("aria-modal");
    expect(screen.getByRole("button", { name: "second figure" })).toBeEnabled();
  });
});
