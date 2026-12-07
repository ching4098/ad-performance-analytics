import { useCallback, useEffect, useState } from "react";
import { beginStartup, call, onStartup, parseBrief, startupState, windowMaterial } from "./api";
import { type ScreenId, Sidebar, Toolbar } from "./chrome";
import { detectSkin } from "./platform";
import { BriefView, waitingCount } from "./screens/Brief";
import { ChangesScreen } from "./screens/Changes";
import { OverviewScreen } from "./screens/Overview";
import { useAnswer } from "./shared";
import type { Material, Startup } from "./startup";
import { StartupView } from "./StartupView";

function useStartup(): [Startup, () => void] {
  const [startup, setStartup] = useState<Startup>({ state: "starting", step: "looking" });
  useEffect(() => {
    let live = true;
    let unlisten: (() => void) | undefined;
    void (async () => {
      const stop = await onStartup((next) => live && setStartup(next));
      if (live) unlisten = stop;
      else stop();
      const current = await startupState();
      if (live) setStartup(current);
      await beginStartup(false);
    })();
    return () => {
      live = false;
      unlisten?.();
    };
  }, []);
  return [startup, useCallback(() => void beginStartup(true), [])];
}

const TITLES: Partial<Record<ScreenId, string>> = {
  brief: "Brief",
  overview: "Overview",
  changes: "Changes",
};

const BRIEF_LIMIT = 5;
const loadBrief = () => call({ route: "recommendations", limit: BRIEF_LIMIT });

export function App() {
  const skin = detectSkin();
  const [material, setMaterial] = useState<Material>("none");
  const [startup, retry] = useStartup();
  const [activity, setActivity] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [screen, setScreen] = useState<ScreenId>("overview");
  const running = startup.state === "running";
  const [brief, reloadBrief] = useAnswer({
    load: loadBrief,
    parse: parseBrief,
    refreshKey,
    enabled: running,
    onActivity: screen === "brief" ? setActivity : undefined,
    onLost: retry,
  });
  const [recorded, setRecorded] = useState<ReadonlySet<string>>(new Set());
  const briefCount = waitingCount(brief, recorded);

  useEffect(() => {
    document.documentElement.dataset.os = skin;
  }, [skin]);
  useEffect(() => {
    void windowMaterial().then(setMaterial);
  }, []);
  useEffect(() => {
    document.documentElement.dataset.material = material;
  }, [material]);

  const footer =
    startup.state === "running"
      ? `Engine ${startup.engine}, contract ${startup.contract}`
      : "Engine not running";

  return (
    <div className="app">
      <Sidebar current={screen} onGo={setScreen} footer={footer} briefCount={briefCount} />
      <div className="content">
        <Toolbar
          title={TITLES[screen] ?? ""}
          skin={skin}
          activity={activity}
          onRefresh={() => setRefreshKey((k) => k + 1)}
        />
        <main className="main">
          {running ? (
            screen === "brief" ? (
              <BriefView
                answer={brief}
                refreshKey={refreshKey}
                reload={reloadBrief}
                onRecorded={setRecorded}
              />
            ) : screen === "changes" ? (
              <ChangesScreen refreshKey={refreshKey} onActivity={setActivity} onLost={retry} />
            ) : (
              <OverviewScreen refreshKey={refreshKey} onActivity={setActivity} onLost={retry} />
            )
          ) : (
            <StartupView startup={startup} onRetry={retry} />
          )}
        </main>
      </div>
    </div>
  );
}
