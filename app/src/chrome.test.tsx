import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EnvelopeBriefPayload } from "../generated/contract";
import ready from "../fixtures/brief_ready.json";
import { parseBrief } from "./api";
import { Sidebar } from "./chrome";

const briefCount = (body: unknown): number | null => {
  const answer = parseBrief({ status: 200, body });
  return answer.kind === "fresh" ? answer.env.data.items.length : null;
};

describe("Sidebar", () => {
  it("badges Brief with the items in today's brief", () => {
    const items = (ready as unknown as EnvelopeBriefPayload).data.items.length;
    render(<Sidebar current="overview" onGo={vi.fn()} footer="" briefCount={briefCount(ready)} />);
    expect(screen.getByLabelText(`${items} waiting`)).toHaveTextContent(String(items));
  });

  it("shows no badge for an empty brief or before the brief is known", () => {
    const { rerender } = render(<Sidebar current="brief" onGo={vi.fn()} footer="" briefCount={0} />);
    expect(screen.queryByLabelText(/waiting/)).not.toBeInTheDocument();
    rerender(<Sidebar current="brief" onGo={vi.fn()} footer="" briefCount={null} />);
    expect(screen.queryByLabelText(/waiting/)).not.toBeInTheDocument();
  });

  it("enables Brief, Overview and Changes and leaves the later screens off", () => {
    const onGo = vi.fn();
    render(<Sidebar current="overview" onGo={onGo} footer="" briefCount={null} />);
    for (const name of ["Brief", "Overview", "Changes"]) {
      expect(screen.getByRole("button", { name })).toBeEnabled();
    }
    for (const name of ["Track Record", "Data"]) {
      expect(screen.getByRole("button", { name })).toBeDisabled();
    }
    fireEvent.click(screen.getByRole("button", { name: "Changes" }));
    expect(onGo).toHaveBeenCalledWith("changes");
  });
});
