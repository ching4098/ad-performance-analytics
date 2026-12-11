import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Job } from "../generated/contract";
import already from "../fixtures/upload_preview_already_loaded.json";
import blocked from "../fixtures/upload_preview_blocked.json";
import clean from "../fixtures/upload_preview_clean.json";
import mapped from "../fixtures/upload_preview_mapped.json";
import warning from "../fixtures/upload_preview_warning.json";
import { UploadSheet } from "./UploadSheet";

const invoke = vi.hoisted(() => vi.fn());
vi.mock("@tauri-apps/api/core", () => ({ invoke }));

const file = { handle: "0123456789abcdef", name: "meta.csv" };
const job: Job = {
  id: "j1",
  kind: "commit_upload",
  state: "queued",
  say: { code: "job.queued", text: "Waiting to write the upload." },
};

interface Served {
  previews: unknown[];
  overrides: unknown[];
  platforms: unknown[];
}

function serve(...previews: unknown[]): Served {
  const served: Served = { previews: [...previews], overrides: [], platforms: [] };
  let next = 0;
  invoke.mockImplementation(async (command: string, args: Record<string, unknown>) => {
    if (command === "preview_upload") {
      served.overrides.push(args.overrides);
      served.platforms.push(args.platform);
      const body = served.previews[Math.min(next, served.previews.length - 1)];
      next += 1;
      return { status: 200, body };
    }
    if (command === "commit_upload") {
      return { status: 202, body: { data: job } };
    }
    if (command === "choose_export") return file;
    throw new Error(`unexpected ${String(command)}`);
  });
  return served;
}

function open(overrides: Partial<React.ComponentProps<typeof UploadSheet>> = {}) {
  const props = {
    file,
    notice: null,
    dragging: false,
    onFile: vi.fn(),
    onClose: vi.fn(),
    onQueued: vi.fn(),
    ...overrides,
  };
  render(<UploadSheet {...props} />);
  return props;
}

const upload = () => screen.getByRole("button", { name: "Upload" });

beforeEach(() => {
  invoke.mockReset();
});

describe("UploadSheet preview", () => {
  it("reads a clean file: summary, each field and its column, the ignored column, and Upload", async () => {
    serve(clean);
    const props = open();
    expect(await screen.findByTestId("summary")).toHaveTextContent("meta-clean.csv");
    expect(screen.getByTestId("summary")).toHaveTextContent("16 rows");
    expect(screen.getByTestId("field-spend")).toHaveTextContent("Amount spent (JPY)");
    expect(screen.getByTestId("field-date")).toHaveTextContent("Day");
    expect(screen.getByText("Reach", { selector: "p" })).toBeInTheDocument();
    expect(screen.getByText(/ignored columns: "Reach"/)).toBeInTheDocument();
    expect(upload()).toBeEnabled();
    fireEvent.click(upload());
    await waitFor(() => expect(props.onQueued).toHaveBeenCalledWith(job));
    expect(invoke).toHaveBeenCalledWith("commit_upload", { handle: file.handle });
  });

  it("lets a warning through and says what it is", async () => {
    serve(warning);
    open();
    expect(await screen.findByText(/were not numbers/)).toBeInTheDocument();
    expect(screen.getByText("Warning.")).toBeInTheDocument();
    expect(upload()).toBeEnabled();
  });

  it("disables Upload on a blocking issue and says nothing can be written", async () => {
    serve(blocked);
    open();
    expect(await screen.findByTestId("blocked")).toBeInTheDocument();
    expect(screen.getByText("Blocks the upload.")).toBeInTheDocument();
    expect(upload()).toBeDisabled();
  });

  it("says when the file is already loaded", async () => {
    serve(already);
    open();
    expect(await screen.findByTestId("already-loaded")).toHaveTextContent("Already loaded.");
  });

  it("shows only breakdown fields as pop-ups and the rest read-only with the reason", async () => {
    serve(mapped);
    open();
    const pop = await screen.findByRole("combobox", { name: "X audience" });
    expect(pop).toHaveValue("Audience");
    expect(screen.queryByRole("combobox", { name: "Spend" })).not.toBeInTheDocument();
    expect(screen.getByText(/read-only/)).toBeInTheDocument();
  });

  it("fixes a blocked split by mapping an unused column, then previews again with that override", async () => {
    const served = serve(blocked, mapped);
    open();
    await screen.findByTestId("blocked");
    fireEvent.change(screen.getByRole("combobox", { name: "Unused column" }), {
      target: { value: "Audience" },
    });
    fireEvent.change(screen.getByRole("combobox", { name: "Read it as" }), { target: { value: "custom" } });
    fireEvent.click(screen.getByRole("button", { name: "Use as breakdown" }));
    await waitFor(() => expect(upload()).toBeEnabled());
    expect(served.overrides).toEqual([{}, { x_audience: "Audience" }]);
    expect(screen.queryByTestId("blocked")).not.toBeInTheDocument();
  });

  it("keeps the unused-column pop-ups valid across two successive uses as a breakdown", async () => {
    const withData = (extra: Record<string, unknown>) => ({
      ...blocked,
      data: { ...blocked.data, ...extra },
    });
    const first = withData({ ignored_headers: ["Audience", "Region", "Reach"] });
    const second = withData({
      breakdown: ["x_audience"],
      ignored_headers: ["Region", "Reach"],
    });
    const third = withData({
      breakdown: ["x_audience", "x_region"],
      ignored_headers: ["Reach"],
    });
    const served = serve(first, second, third);
    open();
    await screen.findByTestId("blocked");
    fireEvent.change(screen.getByRole("combobox", { name: "Read it as" }), { target: { value: "custom" } });
    fireEvent.click(screen.getByRole("button", { name: "Use as breakdown" }));
    await waitFor(() => expect(served.overrides).toHaveLength(2));
    await waitFor(() => expect(screen.getByRole("combobox", { name: "Unused column" })).toHaveValue("Region"));
    fireEvent.click(screen.getByRole("button", { name: "Use as breakdown" }));
    await waitFor(() => expect(served.overrides).toHaveLength(3));
    expect(served.overrides).toEqual([
      {},
      { x_audience: "Audience" },
      { x_audience: "Audience", x_region: "Region" },
    ]);
  });

  it("shows the detected platform by its display name, and a changed platform previews again", async () => {
    const served = serve(clean, clean);
    open();
    const pick = await screen.findByRole("combobox", { name: "Platform (detected)" });
    expect(pick).toHaveValue("meta");
    expect(screen.getByRole("option", { name: "Google Ads" })).toBeInTheDocument();
    expect(screen.getByTestId("summary")).toHaveTextContent("· Meta ·");
    expect(screen.getByTestId("summary")).not.toHaveTextContent("google_ads");
    fireEvent.change(pick, { target: { value: "google_ads" } });
    await waitFor(() => expect(served.platforms).toEqual(["auto", "google_ads"]));
  });

  it("keeps the platform pick on a refused preview so another platform can be tried", async () => {
    const served = serve(clean);
    let calls = 0;
    invoke.mockImplementation(async (command: string, args: Record<string, unknown>) => {
      if (command !== "preview_upload") throw new Error(`unexpected ${String(command)}`);
      served.platforms.push(args.platform);
      calls += 1;
      if (calls === 1) {
        return {
          status: 400,
          body: {
            data: {
              code: "input.unreadable_file",
              text: "The export has no recognisable date column. Export it with a daily breakdown. Choose a file adperf can read.",
              kind: "unreadable_file",
              field: "upload",
              next_steps: [{ label: "Choose a different export file", command: "adperf ingest upload FILE" }],
            },
          },
        };
      }
      return { status: 200, body: clean };
    });
    open();
    expect(await screen.findByTestId("problem")).toHaveTextContent("no recognisable date column");
    const pick = screen.getByRole("combobox", { name: "Platform" });
    expect(screen.getByRole("option", { name: "Generic" })).toBeInTheDocument();
    fireEvent.change(pick, { target: { value: "generic" } });
    await waitFor(() => expect(served.platforms).toEqual(["auto", "generic"]));
    await screen.findByTestId("summary");
  });

  it("calls the platform detected only when the service detected it", async () => {
    serve({ ...clean, data: { ...clean.data, platform: "generic", platform_detected: false } });
    open();
    expect(await screen.findByRole("combobox", { name: "Platform" })).toHaveValue("generic");
    expect(screen.queryByRole("combobox", { name: "Platform (detected)" })).not.toBeInTheDocument();
  });

  it("keeps Cancel and Upload in a sticky footer", async () => {
    serve(clean);
    open();
    await screen.findByTestId("summary");
    const footer = screen.getByRole("button", { name: "Upload" }).parentElement;
    expect(footer).toHaveClass("row-end", "sticky");
    expect(footer).toContainElement(screen.getByRole("button", { name: "Cancel" }));
  });

  it("changes an existing breakdown column in place", async () => {
    const served = serve(mapped, mapped);
    open();
    const pop = await screen.findByRole("combobox", { name: "X audience" });
    fireEvent.change(pop, { target: { value: "Reach" } });
    await waitFor(() => expect(served.overrides).toHaveLength(2));
    expect(served.overrides[1]).toEqual({ x_audience: "Reach" });
  });

  it("shows the engine's refusal in the sheet and keeps it open", async () => {
    serve(clean);
    const props = open();
    await screen.findByTestId("summary");
    invoke.mockImplementationOnce(async () => ({
      status: 409,
      body: {
        data: {
          code: "input.unknown_upload",
          text: "That upload is not waiting to be written. Preview the upload again before writing it.",
          kind: "unknown_upload",
          field: "",
          next_steps: [{ label: "Preview the upload again", command: "adperf ingest upload FILE" }],
        },
      },
    }));
    fireEvent.click(upload());
    expect(await screen.findByTestId("refusal")).toHaveTextContent("Preview the upload again");
    expect(props.onQueued).not.toHaveBeenCalled();
  });
});

describe("UploadSheet dialog", () => {
  it("is a modal dialog that takes focus and keeps Tab inside", async () => {
    serve(clean);
    open();
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    await screen.findByTestId("summary");
    const cancel = screen.getByRole("button", { name: "Cancel" });
    const last = upload();
    last.focus();
    fireEvent.keyDown(last, { key: "Tab" });
    const first = dialog.querySelector<HTMLElement>("select, button");
    expect(document.activeElement).toBe(first);
    first?.focus();
    fireEvent.keyDown(first as HTMLElement, { key: "Tab", shiftKey: true });
    expect(document.activeElement).toBe(last);
    expect(cancel).toBeInTheDocument();
  });

  it("puts focus back on the toolbar button when the opener is gone", async () => {
    serve(clean);
    const toolbar = document.createElement("button");
    toolbar.setAttribute("data-choose-export", "");
    document.body.append(toolbar);
    const view = render(<UploadSheet file={file} notice={null} dragging={false} onFile={vi.fn()} onClose={vi.fn()} onQueued={vi.fn()} />);
    await screen.findByTestId("summary");
    view.unmount();
    expect(document.activeElement).toBe(toolbar);
    toolbar.remove();
  });

  it("puts focus back on the opener when it is still there", async () => {
    serve(clean);
    const toolbar = document.createElement("button");
    toolbar.setAttribute("data-choose-export", "");
    const opener = document.createElement("button");
    document.body.append(toolbar, opener);
    opener.focus();
    const view = render(<UploadSheet file={file} notice={null} dragging={false} onFile={vi.fn()} onClose={vi.fn()} onQueued={vi.fn()} />);
    await screen.findByTestId("summary");
    view.unmount();
    expect(document.activeElement).toBe(opener);
    toolbar.remove();
    opener.remove();
  });

  it("closes on Escape and on Cancel", async () => {
    serve(clean);
    const props = open();
    await screen.findByTestId("summary");
    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(props.onClose).toHaveBeenCalledTimes(2);
  });

  it("starts at the pick step and hands a chosen file up", async () => {
    serve(clean);
    const props = open({ file: null });
    expect(screen.getByRole("heading", { name: "Choose an export" })).toBeInTheDocument();
    await act(async () => fireEvent.click(screen.getByRole("button", { name: /Choose a file/ })));
    expect(props.onFile).toHaveBeenCalledWith(file);
  });

  it("explains a refused file at the pick step", async () => {
    invoke.mockRejectedValue({ kind: "rejected", reason: "wrong_extension" });
    open({ file: null });
    fireEvent.click(screen.getByRole("button", { name: /Choose a file/ }));
    expect(await screen.findByTestId("pick-error")).toHaveTextContent("Only CSV exports");
  });

  it("shows a dropped file's rejection", () => {
    open({ file: null, notice: "Drop one file at a time." });
    expect(screen.getByTestId("pick-error")).toHaveTextContent("Drop one file at a time.");
  });
});
