import { useCallback, useEffect, useState } from "react";
import { beginStartup, onStartup, startupState, windowMaterial } from "./api";
import { Sidebar, Toolbar } from "./chrome";
import { detectSkin } from "./platform";
import { OverviewScreen } from "./screens/Overview";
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

export function App() {
  const skin = detectSkin();
  const [material, setMaterial] = useState<Material>("none");
  const [startup, retry] = useStartup();
  const [activity, setActivity] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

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
      <Sidebar current="overview" onGo={() => undefined} footer={footer} />
      <div className="content">
        <Toolbar
          title="Overview"
          skin={skin}
          activity={activity}
          onRefresh={() => setRefreshKey((k) => k + 1)}
        />
        <main className="main">
          {startup.state === "running" ? (
            <OverviewScreen refreshKey={refreshKey} onActivity={setActivity} onLost={retry} />
          ) : (
            <StartupView startup={startup} onRetry={retry} />
          )}
        </main>
      </div>
    </div>
  );
}
