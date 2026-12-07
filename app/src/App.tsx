import { type ReactNode, useCallback, useEffect, useState } from "react";
import { beginStartup, call, onStartup, parseBrief, startupState, windowMaterial } from "./api";
import { type ScreenId, Sidebar, Toolbar } from "./chrome";
import { detectSkin } from "./platform";
import { BriefView, waitingCount } from "./screens/Brief";
import { CampaignScreen } from "./screens/Campaign";
import { ChangesScreen } from "./screens/Changes";
import { DataScreen } from "./screens/Data";
import { OverviewScreen } from "./screens/Overview";
import { RecordScreen } from "./screens/Record";
import { Inspector, useInspector } from "./Inspector";
import { InspectProvider, useAnswer } from "./shared";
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
  record: "Track Record",
  data: "Data",
};

interface ScreensProps {
  screen: ScreenId;
  campaign: string | null;
  refreshKey: number;
  onActivity: (text: string | null) => void;
  onLost: () => void;
  onOpen: (key: string) => void;
  onBack: () => void;
  brief: ReactNode;
}

function Screens({ screen, campaign, brief, onBack, ...live }: ScreensProps) {
  if (campaign) {
    return <CampaignScreen key={campaign} campaign={campaign} onBack={onBack} {...live} />;
  }
  switch (screen) {
    case "brief":
      return brief;
    case "changes":
      return <ChangesScreen {...live} />;
    case "record":
      return <RecordScreen {...live} />;
    case "data":
      return <DataScreen {...live} />;
    case "overview":
      return <OverviewScreen {...live} />;
  }
}

const BRIEF_LIMIT = 5;
const loadBrief = () => call({ route: "recommendations", limit: BRIEF_LIMIT });

export function App() {
  const skin = detectSkin();
  const [material, setMaterial] = useState<Material>("none");
  const [startup, retry] = useStartup();
  const [activity, setActivity] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [screen, setScreen] = useState<ScreenId>("overview");
  const [campaign, setCampaign] = useState<string | null>(null);
  const { inspecting, open: openInspector, close: closeInspector, dismiss } = useInspector();
  const go = useCallback(
    (id: ScreenId) => {
      dismiss();
      setCampaign(null);
      setScreen(id);
    },
    [dismiss],
  );
  const openCampaign = useCallback(
    (key: string) => {
      dismiss();
      setCampaign(key);
    },
    [dismiss],
  );
  const back = useCallback(() => {
    dismiss();
    setCampaign(null);
  }, [dismiss]);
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
    <InspectProvider value={openInspector}>
    <div className="app">
      <Sidebar current={screen} onGo={go} footer={footer} briefCount={briefCount} />
      <div className="content">
        <Toolbar
          title={campaign ? "Campaign" : (TITLES[screen] ?? "")}
          skin={skin}
          activity={activity}
          onRefresh={() => setRefreshKey((k) => k + 1)}
        />
        <div className="pane">
          <main className="main">
            {running ? (
              <Screens
                screen={screen}
                campaign={campaign}
                refreshKey={refreshKey}
                onActivity={setActivity}
                onLost={retry}
                onOpen={openCampaign}
                onBack={back}
                brief={
                  <BriefView
                    answer={brief}
                    refreshKey={refreshKey}
                    reload={reloadBrief}
                    onRecorded={setRecorded}
                  />
                }
              />
            ) : (
              <StartupView startup={startup} onRetry={retry} />
            )}
          </main>
          {running && inspecting ? (
            <Inspector key={inspecting} estimateId={inspecting} onClose={closeInspector} />
          ) : null}
        </div>
      </div>
    </div>
    </InspectProvider>
  );
}
