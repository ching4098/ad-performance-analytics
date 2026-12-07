import { act, fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Startup } from "./startup";
import { StartupView } from "./StartupView";

const view = (startup: Startup, onRetry = vi.fn()) => {
  render(<StartupView startup={startup} onRetry={onRetry} />);
  return onRetry;
};

describe("StartupView", () => {
  it("draws nothing for the first 300 ms, then the three steps", () => {
    vi.useFakeTimers();
    view({ state: "starting", step: "launching" });
    expect(screen.queryByTestId("starting")).not.toBeInTheDocument();
    act(() => {
      vi.advanceTimersByTime(300);
    });
    expect(screen.getByTestId("starting")).toHaveTextContent("Looking for the engine");
    expect(screen.getByText("Starting it")).toHaveAttribute("aria-current", "step");
    vi.useRealTimers();
  });

  it("explains a data folder in use with the engine's own line and offers a retry", () => {
    const retry = view({
      state: "failed",
      failure: {
        kind: "data_in_use",
        pid: 4242,
        port: 51234,
        line: "error: the ledger X is in use by service pid 4242 on port 51234",
      },
    });
    expect(screen.getByText("Your data is in use")).toBeInTheDocument();
    expect(screen.getByText(/process 4242/)).toBeInTheDocument();
    expect(screen.getByText(/^error: the ledger X is in use/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(retry).toHaveBeenCalledTimes(1);
  });

  it("says the data is safe when the engine did not start and shows the exit code", () => {
    view({
      state: "failed",
      failure: { kind: "engine_exited", code: 3, line: "error: state directory is not writable" },
    });
    expect(screen.getByText("The engine did not start")).toBeInTheDocument();
    expect(screen.getByText("Your data is safe.")).toBeInTheDocument();
    expect(screen.getByText(/exit code 3/)).toBeInTheDocument();
  });

  it("offers no retry for a contract mismatch", () => {
    view({
      state: "failed",
      failure: { kind: "contract_mismatch", engine_contract: "2.0.0", supported_major: 1 },
    });
    expect(screen.getByText("This version of adperf is out of date")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Try again" })).not.toBeInTheDocument();
  });

  it("draws nothing once the engine is running", () => {
    const { container } = render(
      <StartupView startup={{ state: "running", engine: "1", contract: "1.7.0" }} onRetry={vi.fn()} />,
    );
    expect(container).toBeEmptyDOMElement();
  });
});
