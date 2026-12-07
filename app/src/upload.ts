import { useCallback, useEffect, useRef, useState } from "react";
import type { Job } from "../generated/contract";
import { type Chosen, loadJob, onUploadDrag, onUploadDropped, parseJob, rejectionText } from "./api";

const JOB_POLL_MS = 1000;
const MISSES_BEFORE_LOST = 5;

export interface TrackedJob {
  id: string;
  text: string;
}

export interface UploadJob {
  running: TrackedJob | null;
  failure: string | null;
  track: (job: Job) => void;
  dismiss: () => void;
}

export function useUploadJob(onDone: () => void): UploadJob {
  const [running, setRunning] = useState<TrackedJob | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const done = useRef(onDone);
  done.current = onDone;
  const id = running?.id;

  useEffect(() => {
    if (!id) return;
    let live = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let misses = 0;
    const poll = async () => {
      try {
        const settled = parseJob(await loadJob(id));
        if (!live) return;
        misses = 0;
        if (settled.kind === "pending") {
          const text = settled.say?.text;
          if (text) setRunning((now) => (now?.id === id ? { id, text } : now));
          timer = setTimeout(poll, JOB_POLL_MS);
          return;
        }
        setRunning(null);
        if (settled.kind === "done") done.current();
        else setFailure(settled.kind === "failed" ? settled.say.text : "The engine lost track of the upload.");
      } catch {
        if (!live) return;
        misses += 1;
        if (misses < MISSES_BEFORE_LOST) {
          timer = setTimeout(poll, JOB_POLL_MS);
          return;
        }
        setRunning(null);
        setFailure("Lost the engine while the upload was running.");
      }
    };
    timer = setTimeout(poll, JOB_POLL_MS);
    return () => {
      live = false;
      if (timer) clearTimeout(timer);
    };
  }, [id]);

  const track = useCallback((job: Job) => {
    setFailure(null);
    setRunning({ id: job.id, text: job.say.text });
  }, []);
  const dismiss = useCallback(() => setFailure(null), []);
  return { running, failure, track, dismiss };
}

export function useDrops(onFile: (file: Chosen | { reason: string }) => void): boolean {
  const [over, setOver] = useState(false);
  const handler = useRef(onFile);
  handler.current = onFile;
  useEffect(() => {
    let live = true;
    const stops: (() => void)[] = [];
    const keep = (stop: () => void) => (live ? stops.push(stop) : stop());
    void onUploadDrag((now) => live && setOver(now)).then(keep);
    void onUploadDropped((dropped) => {
      if (!live) return;
      handler.current(
        dropped.kind === "chosen"
          ? { handle: dropped.handle, name: dropped.name }
          : { reason: rejectionText(dropped.reason) },
      );
    }).then(keep);
    return () => {
      live = false;
      for (const stop of stops) stop();
    };
  }, []);
  return over;
}
