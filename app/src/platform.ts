import { type } from "@tauri-apps/plugin-os";

export type Skin = "mac" | "win";

export function detectSkin(): Skin {
  try {
    return type() === "macos" ? "mac" : "win";
  } catch {
    return /Mac/i.test(navigator.userAgent) ? "mac" : "win";
  }
}
