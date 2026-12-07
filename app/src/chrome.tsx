import type { ReactNode } from "react";
import type { Skin } from "./platform";

export type ScreenId = "brief" | "overview" | "changes" | "record" | "data";

const ICONS: Record<ScreenId | "refresh", ReactNode> = {
  brief: (
    <>
      <path d="M3 4h10M3 8h10M3 12h6" />
      <path d="M12 10.5l1.2 1.2 2-2.4" />
    </>
  ),
  overview: (
    <>
      <rect x="2.5" y="2.5" width="4.5" height="4.5" rx="1" />
      <rect x="9" y="2.5" width="4.5" height="4.5" rx="1" />
      <rect x="2.5" y="9" width="4.5" height="4.5" rx="1" />
      <rect x="9" y="9" width="4.5" height="4.5" rx="1" />
    </>
  ),
  changes: (
    <>
      <path d="M2 11l3.5-4 3 2.5L14 4" />
      <path d="M10.5 4H14v3.5" />
    </>
  ),
  record: (
    <>
      <circle cx="8" cy="8" r="5.5" />
      <circle cx="8" cy="8" r="2.5" />
    </>
  ),
  data: (
    <>
      <ellipse cx="8" cy="4" rx="5" ry="2" />
      <path d="M3 4v8c0 1.1 2.2 2 5 2s5-.9 5-2V4" />
      <path d="M3 8c0 1.1 2.2 2 5 2s5-.9 5-2" />
    </>
  ),
  refresh: <path d="M13 8a5 5 0 10-1.6 3.7M13 3v3.5h-3.5" />,
};

function Icon({ name }: { name: ScreenId | "refresh" }) {
  return (
    <svg viewBox="0 0 16 16" aria-hidden="true">
      {ICONS[name]}
    </svg>
  );
}

const GROUPS: { title: string; items: { id: ScreenId; label: string; built: boolean }[] }[] = [
  {
    title: "Today",
    items: [
      { id: "brief", label: "Brief", built: true },
      { id: "overview", label: "Overview", built: true },
      { id: "changes", label: "Changes", built: true },
    ],
  },
  {
    title: "Trust and data",
    items: [
      { id: "record", label: "Track Record", built: false },
      { id: "data", label: "Data", built: false },
    ],
  },
];

export interface SidebarProps {
  current: ScreenId;
  onGo: (id: ScreenId) => void;
  footer: string;
  briefCount: number | null;
}

export function Sidebar({ current, onGo, footer, briefCount }: SidebarProps) {
  return (
    <nav className="side" aria-label="Screens">
      <div className="side-top" data-tauri-drag-region />
      {GROUPS.map((group) => (
        <div key={group.title}>
          <div className="group">{group.title}</div>
          {group.items.map((item) => (
            <button
              key={item.id}
              className="nav"
              aria-current={item.id === current ? "page" : undefined}
              disabled={!item.built}
              title={item.built ? undefined : "Arrives in a later release"}
              onClick={() => onGo(item.id)}
            >
              <Icon name={item.id} />
              <span>{item.label}</span>
              {item.id === "brief" && briefCount ? (
                <span className="badge" aria-label={`${briefCount} waiting`}>
                  {briefCount}
                </span>
              ) : null}
            </button>
          ))}
        </div>
      ))}
      <div className="spacer" />
      <div className="foot">{footer}</div>
    </nav>
  );
}

export interface ToolbarProps {
  title: string;
  skin: Skin;
  activity: string | null;
  onRefresh: () => void;
}

export function Toolbar({ title, skin, activity, onRefresh }: ToolbarProps) {
  return (
    <header className="toolbar" data-tauri-drag-region>
      <h1 data-tauri-drag-region>{title}</h1>
      <div className="grow" data-tauri-drag-region />
      {activity ? (
        <span className="job running" role="status">
          <span className="dot" />
          {activity}
        </span>
      ) : null}
      <button className="tbtn" onClick={onRefresh} aria-label="Refresh">
        <Icon name="refresh" />
        {skin === "win" ? <span className="lbl">Refresh</span> : null}
      </button>
    </header>
  );
}
