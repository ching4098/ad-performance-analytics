import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { EnvelopeHomePayload } from "../generated/contract";
import campaign from "../fixtures/campaign_early.json";
import changes from "../fixtures/changes_shift.json";
import home from "../fixtures/home_ready.json";
import brief from "../fixtures/brief_ready.json";
import why from "../fixtures/why_calibrated.json";
import uploads from "../fixtures/uploads_ready.json";
import readiness from "../fixtures/readiness_early.json";

const bodies: Record<string, unknown> = {
  home,
  campaign,
  changes,
  why,
  recommendations: brief,
  uploads,
};

vi.mock("./api", async (importActual) => {
  const actual = await importActual<typeof import("./api")>();
  return {
    ...actual,
    call: vi.fn(async (route: { route: string }) => ({ status: 200, body: bodies[route.route] })),
    startupState: vi.fn(async () => ({ state: "running", engine: "t", contract: "1" })),
    beginStartup: vi.fn(async () => {}),
    onStartup: vi.fn(async () => () => {}),
    onUploadDrag: vi.fn(async () => () => {}),
    onUploadDropped: vi.fn(async () => () => {}),
    windowMaterial: vi.fn(async () => "none"),
  };
});

import { App } from "./App";

const firstCampaign = (home as unknown as EnvelopeHomePayload).data.campaigns[0];

async function openInspector() {
  const figure = await screen.findAllByRole("button", { name: /\d/ });
  const why = figure.find((b) => b.classList.contains("figbtn"));
  if (!why) throw new Error("no figure button");
  fireEvent.click(why);
  return screen.findByTestId("inspector");
}

beforeEach(() => {
  document.body.innerHTML = "";
});

describe("App closes the inspector when the screen changes", () => {
  it("closes it on a sidebar change", async () => {
    render(<App />);
    await openInspector();
    fireEvent.click(screen.getByRole("button", { name: "Changes" }));
    await waitFor(() => expect(screen.queryByTestId("inspector")).not.toBeInTheDocument());
  });

  it("closes it when a campaign is opened and when Back is clicked", async () => {
    render(<App />);
    await openInspector();
    fireEvent.click(await screen.findByRole("button", { name: firstCampaign?.subject.name ?? "" }));
    await waitFor(() => expect(screen.queryByTestId("inspector")).not.toBeInTheDocument());
    const back = await screen.findByRole("button", { name: /Back/ });
    await openInspector();
    fireEvent.click(back);
    await waitFor(() => expect(screen.queryByTestId("inspector")).not.toBeInTheDocument());
  });
});

describe("App opens the upload sheet", () => {
  it("from the toolbar button", async () => {
    render(<App />);
    const button = await screen.findByRole("button", { name: "Choose export" });
    await waitFor(() => expect(button).toBeEnabled());
    fireEvent.click(button);
    expect(await screen.findByRole("dialog")).toHaveTextContent("Choose an export");
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });

  it("from Ctrl+O and Cmd+O", async () => {
    render(<App />);
    await screen.findByRole("button", { name: "Refresh" });
    await waitFor(() => expect(screen.getByRole("button", { name: "Choose export" })).toBeEnabled());
    fireEvent.keyDown(window, { key: "o", ctrlKey: true });
    expect(await screen.findByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    fireEvent.keyDown(window, { key: "o", metaKey: true });
    expect(await screen.findByRole("dialog")).toBeInTheDocument();
  });

  it("from an upload step on the Data screen", async () => {
    bodies.readiness = readiness;
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Data" }));
    fireEvent.click(await screen.findByRole("button", { name: /^Upload the same dates again/ }));
    expect(await screen.findByRole("dialog")).toBeInTheDocument();
  });
});
