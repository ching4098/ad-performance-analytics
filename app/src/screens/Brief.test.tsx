import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EnvelopeBriefPayload } from "../../generated/contract";
import decisionAlreadyRecorded from "../../fixtures/decision_already_recorded.json";
import decisionApproved from "../../fixtures/decision_approved.json";
import decisionUndone from "../../fixtures/decision_undone.json";
import decidedBrief from "../../fixtures/brief_decided.json";
import followups from "../../fixtures/brief_followups.json";
import ready from "../../fixtures/brief_ready.json";
import { type BriefAnswer, type Reply, parseBrief, parseDecision } from "../api";
import { count } from "../format";
import { BriefView, waitingCount } from "./Brief";

const outOfRange = {
  code: "input.out_of_range",
  text: "limit must be between 1 and 1000 (got '0'). Use a value inside the allowed range.",
  kind: "out_of_range",
  field: "limit",
  next_steps: [{ label: "Correct the input and try again", command: "" }],
};
const fresh = (body: unknown): BriefAnswer => parseBrief({ status: 200, body });
const readyEnv = ready as unknown as EnvelopeBriefPayload;
const followEnv = followups as unknown as EnvelopeBriefPayload;
const decidedEnv = decidedBrief as unknown as EnvelopeBriefPayload;
const job = {
  id: "j1",
  kind: "recompute",
  state: "running",
  say: { code: "job.recompute", text: "Recomputing the answers for the new upload." },
};

const view = (answer: BriefAnswer | null, extra: Partial<Parameters<typeof BriefView>[0]> = {}) =>
  render(<BriefView answer={answer} refreshKey={0} reload={vi.fn()} {...extra} />);

describe("Brief with a payload from the real engine", () => {
  it("shows each item's advice sentence, volume, gain range on an axis with zero, and confidence", () => {
    view(fresh(ready));
    const cards = screen.getAllByTestId("pick");
    expect(cards).toHaveLength(readyEnv.data.items.length);
    for (const [i, item] of readyEnv.data.items.entries()) {
      const card = within(cards[i] as HTMLElement);
      expect(card.getByText(item.say.text)).toBeInTheDocument();
      expect(card.getByText(/^Moving volume of/)).toHaveTextContent(
        `${count(item.volume.amount)} ${item.volume.unit}`,
      );
      expect(card.getByText(item.confidence.say.text)).toBeInTheDocument();
      expect(card.getByText(item.effect.say.text)).toBeInTheDocument();
      const axis = card.getByRole("img");
      expect(axis).toHaveAccessibleName(/zero marked/);
      expect(axis).toHaveAccessibleName(new RegExp(`${count(item.effect.range.lo)} to ${count(item.effect.range.hi)}`));
    }
  });

  it("counts the waiting items and the held-back advice", () => {
    view(fresh(ready));
    expect(screen.getByText("Today (2 waiting)")).toBeInTheDocument();
    expect(screen.getByTestId("held-back")).toHaveTextContent("2 more pieces of advice are held back");
  });

  it("shows the engine's notes", () => {
    view(fresh(ready));
    for (const note of readyEnv.data.notes) {
      expect(screen.getByText(note.text)).toBeInTheDocument();
    }
  });

  it("lists how earlier advice went and says each assumes the change was made", () => {
    view(fresh(followups));
    expect(screen.getByText("How earlier advice went")).toBeInTheDocument();
    for (const up of followEnv.data.follow_ups) {
      expect(screen.getByText(up.say.text)).toBeInTheDocument();
    }
    expect(screen.getAllByText(/This assumes you made the change/)).toHaveLength(
      followEnv.data.follow_ups.length,
    );
    expect(screen.getAllByText(/The favoured segment did better/).length).toBeGreaterThan(0);
  });

  it("says nothing is waiting for an empty brief, with no cards and no held-back line", () => {
    view(fresh({ ...ready, data: { ...ready.data, items: [], held_back: 0, notes: [], follow_ups: [] } }));
    expect(screen.getByTestId("empty-brief")).toHaveTextContent("Nothing waiting");
    expect(screen.queryByTestId("pick")).not.toBeInTheDocument();
    expect(screen.queryByTestId("held-back")).not.toBeInTheDocument();
    expect(screen.queryByText("How earlier advice went")).not.toBeInTheDocument();
  });
});

describe("Brief decisions", () => {
  const sent = () => vi.fn(async (): Promise<Reply> => ({ status: 200, body: decisionApproved }));

  it("sends the item's id and verdict, shows Recorded and refetches", async () => {
    const send = sent();
    const reload = vi.fn();
    view(fresh(ready), { send, reload });
    const first = readyEnv.data.items[0];
    if (!first) throw new Error("fixture has no items");
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(card.getByRole("status")).toHaveTextContent("Recorded: approved"));
    expect(send).toHaveBeenCalledWith({ id: first.recommendation_id, verdict: "approved" });
    expect(reload).toHaveBeenCalledTimes(1);
    expect(card.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
  });

  it("says a repeated verdict was already recorded and that nothing changed", async () => {
    const send = vi.fn(async (): Promise<Reply> => ({ status: 200, body: decisionAlreadyRecorded }));
    const reload = vi.fn();
    view(fresh(ready), { send, reload });
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    await waitFor(() =>
      expect(card.getByText("Already approved: nothing changed.")).toBeInTheDocument(),
    );
    expect(reload).toHaveBeenCalledTimes(1);
  });

  it("sends a rejection", async () => {
    const send = sent();
    view(fresh(ready), { send });
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Reject" }));
    await waitFor(() => expect(send).toHaveBeenCalled());
    expect(send.mock.calls[0]).toEqual([
      { id: readyEnv.data.items[0]?.recommendation_id, verdict: "rejected" },
    ]);
  });

  it("lists the picks the service says were decided today, each with its verdict and Undo", () => {
    view(fresh(decidedBrief));
    const decided = decidedEnv.data.decided;
    expect(decided.length).toBeGreaterThan(0);
    expect(screen.getByText(`Decided today (${decided.length})`)).toBeInTheDocument();
    const cards = within(screen.getByTestId("decided")).getAllByTestId("pick");
    expect(cards).toHaveLength(decided.length);
    for (const [i, pick] of decided.entries()) {
      const card = within(cards[i] as HTMLElement);
      expect(card.getByText(pick.say.text)).toBeInTheDocument();
      expect(card.getByRole("status")).toHaveTextContent(`Recorded: ${pick.verdict}`);
      expect(card.getByRole("button", { name: "Undo" })).toBeEnabled();
      expect(card.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
    }
    expect(screen.getByText(`Today (${decidedEnv.data.items.length} waiting)`)).toBeInTheDocument();
  });

  it("undoes a decision back to pending, refetches, and lists it as the reloaded brief says", async () => {
    const send = vi.fn(async (): Promise<Reply> => ({ status: 200, body: decisionUndone }));
    const reload = vi.fn();
    const { rerender } = view(fresh(decidedBrief), { send, reload });
    const [target, ...kept] = decidedEnv.data.decided;
    if (!target) throw new Error("fixture has no decided picks");
    const first = within(within(screen.getByTestId("decided")).getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(first.getByRole("button", { name: "Undo" }));
    await waitFor(() => expect(reload).toHaveBeenCalledTimes(1));
    expect(send).toHaveBeenCalledWith({ id: target.recommendation_id, verdict: "pending" });
    expect(first.getByText("Undoing…")).toBeInTheDocument();
    expect(first.getByRole("button", { name: "Undo" })).toBeDisabled();
    const reloaded = {
      ...decidedEnv,
      data: { ...decidedEnv.data, decided: kept, items: [...decidedEnv.data.items, { ...target, verdict: "pending" }] },
    };
    rerender(<BriefView answer={fresh(reloaded)} refreshKey={0} reload={reload} send={send} />);
    expect(within(screen.getByTestId("decided")).queryByText(target.say.text)).not.toBeInTheDocument();
    expect(screen.getByText(`Decided today (${kept.length})`)).toBeInTheDocument();
    expect(screen.getByText(`Today (${decidedEnv.data.items.length + 1} waiting)`)).toBeInTheDocument();
    expect(screen.queryByText("Undoing…")).not.toBeInTheDocument();
  });

  it("undoes the newest decision with Ctrl+Z or Cmd+Z, but not while typing", async () => {
    const send = vi.fn(async (): Promise<Reply> => ({ status: 200, body: decisionUndone }));
    view(fresh(decidedBrief), { send });
    const field = document.createElement("input");
    document.body.append(field);
    fireEvent.keyDown(field, { key: "z", ctrlKey: true });
    expect(send).not.toHaveBeenCalled();
    fireEvent.keyDown(window, { key: "z", metaKey: true });
    await waitFor(() => expect(send).toHaveBeenCalledTimes(1));
    expect(send).toHaveBeenCalledWith({
      id: decidedEnv.data.decided[0]?.recommendation_id,
      verdict: "pending",
    });
    field.remove();
  });

  it("keeps an undo waiting through a stale brief, so Ctrl+Z never undoes the same pick twice", async () => {
    const send = vi.fn(async (): Promise<Reply> => ({ status: 200, body: decisionUndone }));
    const reload = vi.fn();
    const brief = (answer: BriefAnswer) => (
      <BriefView answer={answer} refreshKey={0} reload={reload} send={send} />
    );
    const { rerender } = render(brief(fresh(decidedBrief)));
    const [target, next] = decidedEnv.data.decided;
    if (!target || !next) throw new Error("fixture needs two decided picks");
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    await waitFor(() => expect(reload).toHaveBeenCalledTimes(1));
    expect(send).toHaveBeenCalledWith({ id: target.recommendation_id, verdict: "pending" });
    const targetCard = () =>
      within(
        within(screen.getByTestId("decided"))
          .getAllByTestId("pick")
          .find((c) => within(c).queryByText(target.say.text)) as HTMLElement,
      );

    rerender(brief(parseBrief({ status: 202, body: { data: { state: "stale", job, answer: decidedBrief } } })));
    expect(targetCard().getByText("Undoing…")).toBeInTheDocument();
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    expect(send).toHaveBeenCalledTimes(1);

    rerender(brief(fresh(decidedBrief)));
    expect(targetCard().getByText("Undoing…")).toBeInTheDocument();
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    expect(send).toHaveBeenCalledTimes(1);

    const reloaded = { ...decidedEnv, data: { ...decidedEnv.data, decided: [next] } };
    rerender(brief(fresh(reloaded)));
    expect(screen.queryByText("Undoing…")).not.toBeInTheDocument();
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    await waitFor(() => expect(send).toHaveBeenCalledTimes(2));
    expect(send).toHaveBeenLastCalledWith({ id: next.recommendation_id, verdict: "pending" });
  });

  it("leaves a Ctrl+Z that something else already handled", () => {
    const send = vi.fn(async (): Promise<Reply> => ({ status: 200, body: decisionUndone }));
    view(fresh(decidedBrief), { send });
    const handled = (event: KeyboardEvent) => event.preventDefault();
    document.addEventListener("keydown", handled);
    fireEvent.keyDown(document.body, { key: "z", ctrlKey: true });
    document.removeEventListener("keydown", handled);
    expect(send).not.toHaveBeenCalled();
  });

  it("undoes this session's latest decision first, and the item is waiting again", async () => {
    const send = vi.fn(async ({ verdict }: { verdict: string }): Promise<Reply> => ({
      status: 200,
      body: verdict === "pending" ? decisionUndone : decisionApproved,
    }));
    const reload = vi.fn();
    const { rerender } = view(fresh(ready), { send, reload });
    const first = readyEnv.data.items[0];
    if (!first) throw new Error("fixture has no items");
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(screen.getByText("Today (1 waiting)")).toBeInTheDocument());
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    await waitFor(() => expect(screen.getByText("Today (2 waiting)")).toBeInTheDocument());
    await waitFor(() => expect(send).toHaveBeenLastCalledWith({ id: first.recommendation_id, verdict: "pending" }));
    expect(card.getByText("Undoing…")).toBeInTheDocument();
    await waitFor(() => expect(reload).toHaveBeenCalledTimes(2));
    rerender(<BriefView answer={fresh(ready)} refreshKey={0} reload={reload} send={send} />);
    expect(card.getByRole("button", { name: "Approve" })).toBeEnabled();
  });

  it("ignores Ctrl+Z while a decision is still being recorded, so no other pick is undone", () => {
    const send = vi.fn((_input: { id: string; verdict: string }) => new Promise<Reply>(() => undefined));
    view(fresh(decidedBrief), { send });
    const waiting = decidedEnv.data.items[0];
    if (!waiting || decidedEnv.data.decided.length === 0) throw new Error("fixture lacks a waiting or decided pick");
    const card = within(
      screen.getAllByTestId("pick").find((c) => within(c).queryByText(waiting.say.text)) as HTMLElement,
    );
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    expect(card.getByRole("status")).toHaveTextContent("Recording…");
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    fireEvent.keyDown(window, { key: "z", metaKey: true });
    expect(send).toHaveBeenCalledTimes(1);
    expect(send).toHaveBeenCalledWith({ id: waiting.recommendation_id, verdict: "approved" });
  });

  it("ignores Ctrl+Z while the upload sheet covers the Brief, and acts once it is closed", async () => {
    const send = vi.fn(async (): Promise<Reply> => ({ status: 200, body: decisionUndone }));
    const screenWith = (sheet: boolean) => (
      <>
        <div className="app" inert={sheet}>
          <BriefView answer={fresh(decidedBrief)} refreshKey={0} reload={vi.fn()} send={send} />
        </div>
        {sheet ? (
          <div role="dialog" aria-modal="true">
            <button type="button">Choose a file</button>
          </div>
        ) : null}
      </>
    );
    const { rerender } = render(screenWith(true));
    fireEvent.keyDown(screen.getByRole("button", { name: "Choose a file" }), { key: "z", ctrlKey: true });
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    expect(send).not.toHaveBeenCalled();
    rerender(screenWith(false));
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    await waitFor(() => expect(send).toHaveBeenCalledTimes(1));
    expect(send).toHaveBeenCalledWith({
      id: decidedEnv.data.decided[0]?.recommendation_id,
      verdict: "pending",
    });
  });

  const queued = { status: 202, body: { data: job } } satisfies Reply;
  const jobReply = (state: string, extra: object = {}): Reply => ({
    status: 200,
    body: { data: { id: "j1", kind: "decide", state, say: job.say, ...extra } },
  });

  it("treats a queued reply as pending, disables the buttons, polls the job, then shows Recorded", async () => {
    const send = vi.fn(async () => queued);
    const reload = vi.fn();
    const replies = [jobReply("running"), jobReply("done")];
    const watch = vi.fn(async (_id: string) => replies.shift() as Reply);
    view(fresh(ready), { send, watch, reload, pollMs: 1 });
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(card.getByRole("status")).toHaveTextContent("Recording…"));
    expect(card.getByRole("button", { name: "Approve" })).toBeDisabled();
    expect(card.getByRole("button", { name: "Reject" })).toBeDisabled();
    expect(reload).not.toHaveBeenCalled();
    await waitFor(() => expect(card.getByRole("status")).toHaveTextContent("Recorded: approved"));
    expect(watch).toHaveBeenCalledTimes(2);
    expect(watch).toHaveBeenCalledWith("j1");
    expect(reload).toHaveBeenCalledTimes(1);
  });

  it("shows the job's already-recorded sentence when a queued decision was a repeat", async () => {
    const say = { code: "decision.already_recorded", text: "Already approved: nothing changed." };
    const watch = vi.fn(async (_id: string) => jobReply("done", { say }));
    view(fresh(ready), { send: vi.fn(async () => queued), watch, pollMs: 1 });
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(card.getByText(say.text)).toBeInTheDocument());
  });

  it("shows the job's failure sentence when a queued decision fails", async () => {
    const say = { code: "service.failed", text: "The decision could not be saved." };
    const watch = vi.fn(async (_id: string) => jobReply("failed", { say }));
    view(fresh(ready), { send: vi.fn(async () => queued), watch, pollMs: 1 });
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(card.getByRole("alert")).toHaveTextContent(say.text));
    expect(card.queryByText(/Recorded/)).not.toBeInTheDocument();
    expect(card.getByRole("button", { name: "Approve" })).toBeEnabled();
  });

  it("excludes items recorded this session from the stale count and reports them for the badge", async () => {
    const onRecorded = vi.fn();
    const stale = parseBrief({ status: 202, body: { data: { state: "stale", job, answer: ready } } });
    view(stale, { send: sent(), onRecorded });
    expect(screen.getByText("Today (2 waiting)")).toBeInTheDocument();
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(screen.getByText("Today (1 waiting)")).toBeInTheDocument());
    const first = readyEnv.data.items[0]?.recommendation_id as string;
    await waitFor(() => expect(onRecorded).toHaveBeenLastCalledWith(new Set([first])));
    expect(waitingCount(stale, new Set([first]))).toBe(1);
    expect(waitingCount(stale, new Set())).toBe(2);
  });

  it("shows the engine's refusal and leaves the buttons so the person can try again", async () => {
    const send = vi.fn(async (): Promise<Reply> => ({
      status: 404,
      body: {
        data: {
          code: "input.unknown_recommendation",
          text: "no single recommendation 'x'. Choose a recommendation from the current list.",
          kind: "unknown_recommendation",
          field: "id",
          next_steps: [{ label: "List the recommendations", command: "adperf brief" }],
        },
      },
    }));
    const reload = vi.fn();
    view(fresh(ready), { send, reload });
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(card.getByRole("alert")).toHaveTextContent("no single recommendation"));
    expect(card.getByRole("button", { name: "Approve" })).toBeEnabled();
    expect(reload).not.toHaveBeenCalled();
  });

  it("says nothing was recorded when the engine cannot be reached", async () => {
    const send = vi.fn(async (): Promise<Reply> => {
      throw { kind: "unreachable", detail: "gone", refused: true };
    });
    view(fresh(ready), { send });
    const card = within(screen.getAllByTestId("pick")[0] as HTMLElement);
    fireEvent.click(card.getByRole("button", { name: "Reject" }));
    await waitFor(() => expect(card.getByRole("alert")).toHaveTextContent("Nothing was recorded"));
  });

  it("reads the engine's replies to a decision", () => {
    expect(parseDecision({ status: 200, body: decisionApproved })).toEqual({
      kind: "recorded",
      verdict: "approved",
      outcome: "recorded",
    });
    expect(parseDecision({ status: 200, body: decisionAlreadyRecorded })).toEqual({
      kind: "recorded",
      verdict: "approved",
      outcome: "already_recorded",
    });
    expect(parseDecision({ status: 200, body: decisionUndone })).toEqual({
      kind: "recorded",
      verdict: "pending",
      outcome: "recorded",
    });
    expect(parseDecision({ status: 202, body: { data: job } })).toEqual({ kind: "queued", job });
    const refusal = {
      code: "input.bad_body",
      text: "id is required. Send a request the service can read.",
      kind: "bad_body",
      field: "id",
      next_steps: [{ label: "Correct the input and try again", command: "" }],
    };
    expect(parseDecision({ status: 400, body: { data: refusal } })).toEqual({
      kind: "refused",
      status: 400,
      say: refusal,
    });
  });
});

describe("Brief for the service's other states", () => {
  it("keeps the old list on a stale answer and says it is being updated", () => {
    view(parseBrief({ status: 202, body: { data: { state: "stale", job, answer: ready } } }));
    expect(screen.getAllByTestId("pick").length).toBeGreaterThan(0);
    expect(screen.getByText(/This list is being updated/)).toBeInTheDocument();
  });

  it("shows the job's sentence while computing", () => {
    view(parseBrief({ status: 202, body: { data: { state: "computing", job } } }));
    expect(screen.getByTestId("computing")).toHaveTextContent(job.say.text);
  });

  it("shows the failure and a refusal", () => {
    const say = { code: "service.failed", text: "The recompute failed." };
    view(parseBrief({ status: 500, body: { data: { state: "failed", job, say } } }));
    expect(screen.getByTestId("failed")).toHaveTextContent(say.text);
  });

  it("shows a refusal with its status", () => {
    view(parseBrief({ status: 400, body: { data: outOfRange } }));
    expect(screen.getByTestId("refused")).toHaveTextContent("(400)");
  });
});
