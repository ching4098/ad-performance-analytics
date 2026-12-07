import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import noUploads from "../fixtures/home_no_uploads.json";
import { parseHome } from "./api";
import { OverviewView } from "./screens/Overview";
import { ChooseExportProvider, ReadingProvider } from "./shared";

const answer = () => parseHome({ status: 200, body: noUploads });

describe("first run welcome", () => {
  it("parses the service's empty state as a typed answer", () => {
    const parsed = answer();
    expect(parsed.kind).toBe("empty");
    if (parsed.kind === "empty") expect(parsed.reason.code).toBe("no_uploads");
  });

  it("shows the engine's one sentence and one Choose an export button, never a failure", () => {
    const choose = vi.fn();
    render(
      <ChooseExportProvider value={choose}>
        <OverviewView answer={answer()} />
      </ChooseExportProvider>,
    );
    expect(screen.getByTestId("welcome")).toHaveTextContent(noUploads.data.reason.say.text);
    expect(screen.queryByTestId("failed")).not.toBeInTheDocument();
    expect(screen.getAllByRole("button")).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "Choose an export" }));
    expect(choose).toHaveBeenCalledTimes(1);
  });

  it("keys on the reason code, not its wording", () => {
    const reworded = {
      ...noUploads,
      data: { ...noUploads.data, reason: { ...noUploads.data.reason, say: { code: "x", text: "Different words." } } },
    };
    render(<OverviewView answer={parseHome({ status: 200, body: reworded })} />);
    expect(screen.getByTestId("welcome")).toHaveTextContent("Different words.");
  });

  it("says it is reading the export while an upload job runs, with no button", () => {
    render(
      <ReadingProvider value={true}>
        <OverviewView answer={answer()} />
      </ReadingProvider>,
    );
    expect(screen.getByTestId("reading")).toHaveTextContent("Reading your export...");
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
    expect(screen.queryByTestId("failed")).not.toBeInTheDocument();
  });
});
