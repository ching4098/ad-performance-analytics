export type Step = "looking" | "launching" | "opening";

export type Failure =
  | { kind: "data_in_use"; pid: number | null; port: number | null; line: string }
  | { kind: "engine_missing"; command: string; reason: string }
  | { kind: "engine_exited"; code: number | null; line: string }
  | { kind: "contract_mismatch"; engine_contract: string; supported_major: number }
  | { kind: "timed_out"; waited_secs: number; line: string };

export type Startup =
  | { state: "starting"; step: Step }
  | { state: "running"; engine: string; contract: string }
  | { state: "failed"; failure: Failure };

export type Material = "mica" | "glass" | "none";
