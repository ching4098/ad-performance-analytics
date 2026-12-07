import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Job } from "../generated/contract";
import { useUploadJob } from "./upload";

const invoke = vi.hoisted(() => vi.fn());
vi.mock("@tauri-apps/api/core", () => ({ invoke }));

const job: Job = {
  id: "j7",
  kind: "commit_upload",
  state: "queued",
  say: { code: "job.queued", text: "Waiting to write the upload." },
};

const reply = (state: string, text: string) => ({
  status: 200,
  body: { data: { id: "j7", kind: "commit_upload", state, say: { code: `job.${state}`, text } } },
});

beforeEach(() => {
  vi.useFakeTimers();
  invoke.mockReset();
});
afterEach(() => vi.useRealTimers());

const tick = () => act(() => vi.advanceTimersByTimeAsync(1000));

describe("useUploadJob", () => {
  it("shows the job's sentence, follows it, and refreshes once when it is done", async () => {
    invoke
      .mockResolvedValueOnce(reply("running", "Writing the upload."))
      .mockResolvedValueOnce(reply("done", "Done."));
    const done = vi.fn();
    const { result } = renderHook(() => useUploadJob(done));
    act(() => result.current.track(job));
    expect(result.current.running?.text).toBe("Waiting to write the upload.");
    await tick();
    expect(result.current.running?.text).toBe("Writing the upload.");
    expect(done).not.toHaveBeenCalled();
    await tick();
    expect(result.current.running).toBeNull();
    expect(done).toHaveBeenCalledTimes(1);
    expect(invoke).toHaveBeenCalledWith("call", { route: { route: "job", id: "j7" } });
    await tick();
    expect(invoke).toHaveBeenCalledTimes(2);
  });

  it("reports a failed job in its own words until dismissed", async () => {
    invoke.mockResolvedValueOnce(reply("failed", "The upload could not be written."));
    const done = vi.fn();
    const { result } = renderHook(() => useUploadJob(done));
    act(() => result.current.track(job));
    await tick();
    expect(result.current.failure).toBe("The upload could not be written.");
    expect(done).not.toHaveBeenCalled();
    act(() => result.current.dismiss());
    expect(result.current.failure).toBeNull();
  });

  it("gives up with a message when the engine stops answering", async () => {
    invoke.mockRejectedValue({ kind: "unreachable", detail: "x", refused: true });
    const { result } = renderHook(() => useUploadJob(vi.fn()));
    act(() => result.current.track(job));
    for (let i = 0; i < 5; i += 1) await tick();
    expect(result.current.running).toBeNull();
    expect(result.current.failure).toMatch(/Lost the engine/);
  });
});
