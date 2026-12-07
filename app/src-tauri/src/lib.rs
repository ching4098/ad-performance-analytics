mod route;
mod service;
mod startup;
mod state;

use std::path::PathBuf;
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::Duration;

use serde::Serialize;
use tauri::{AppHandle, Emitter, Manager, State};

use route::{Decision, Route};
use service::{CallError, Reply};
use startup::{ServeProcess, Settings, Startup, Step};
use state::{Platform, ServiceInfo, Vars};

const CALL_TIMEOUT: Duration = Duration::from_secs(30);
const START_TIMEOUT: Duration = Duration::from_secs(45);
const ORIGINS: [&str; 3] = [
    "tauri://localhost",
    "http://tauri.localhost",
    "https://tauri.localhost",
];

#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Material {
    Mica,
    Glass,
    None,
}

struct Shared {
    startup: Mutex<Startup>,
    info: Mutex<Option<ServiceInfo>>,
    working: AtomicBool,
    material: Material,
    locations: state::Locations,
    vars: Vars,
}

impl Shared {
    fn settings(&self) -> Settings {
        Settings {
            state_dir: self.locations.state_dir.clone(),
            timeout: START_TIMEOUT,
            interval: Duration::from_millis(150),
            probe_timeout: Duration::from_secs(2),
        }
    }

    fn launcher(&self) -> ServeProcess {
        ServeProcess {
            program: startup::default_serve_program(
                &self.vars,
                std::path::Path::new(env!("CARGO_MANIFEST_DIR")),
            ),
            ledger: self.locations.ledger.clone(),
            service_dir: self.vars.get("ADPERF_SERVICE_DIR").map(PathBuf::from),
            origins: ORIGINS.iter().map(|o| (*o).to_string()).collect(),
            log: std::env::temp_dir().join("adperf-app-serve.log"),
        }
    }

    fn publish(&self, app: &AppHandle, next: Startup) {
        *self.startup.lock().expect("startup lock") = next.clone();
        let _ = app.emit("startup", next);
    }
}

struct Idle(AppHandle);

impl Drop for Idle {
    fn drop(&mut self) {
        self.0
            .state::<Shared>()
            .working
            .store(false, Ordering::SeqCst);
    }
}

#[tauri::command]
fn startup_state(shared: State<'_, Shared>) -> Startup {
    shared.startup.lock().expect("startup lock").clone()
}

#[tauri::command]
fn material(shared: State<'_, Shared>) -> Material {
    shared.material
}

#[tauri::command]
fn begin_startup(app: AppHandle, retry: bool) {
    let shared = app.state::<Shared>();
    if shared.working.swap(true, Ordering::SeqCst) {
        return;
    }
    let running = matches!(
        *shared.startup.lock().expect("startup lock"),
        Startup::Running { .. }
    );
    if running && !retry {
        shared.working.store(false, Ordering::SeqCst);
        let current = shared.startup.lock().expect("startup lock").clone();
        let _ = app.emit("startup", current);
        return;
    }
    thread::spawn(move || {
        let shared = app.state::<Shared>();
        let (settings, launcher) = (shared.settings(), shared.launcher());
        let _idle = Idle(app.clone());
        let info = startup::run(
            &settings,
            &launcher,
            &mut |info| *shared.info.lock().expect("info lock") = Some(info.clone()),
            &mut |next| shared.publish(&app, next),
        );
        if info.is_none() {
            *shared.info.lock().expect("info lock") = None;
        }
    });
}

fn fetch(app: &AppHandle, target: &str, body: Option<&str>) -> Result<Reply, CallError> {
    let shared = app.state::<Shared>();
    let info = shared
        .info
        .lock()
        .expect("info lock")
        .clone()
        .ok_or(CallError::NotRunning)?;
    let reply = service::send(&info, target, body, CALL_TIMEOUT)?;
    if reply.status != 401 {
        return Ok(reply);
    }
    match state::read_info(&shared.locations.state_dir) {
        Some(fresh) if fresh != info => {
            *shared.info.lock().expect("info lock") = Some(fresh.clone());
            service::send(&fresh, target, body, CALL_TIMEOUT)
        }
        _ => Ok(reply),
    }
}

async fn blocking_fetch(
    app: AppHandle,
    target: String,
    body: Option<String>,
) -> Result<Reply, CallError> {
    tauri::async_runtime::spawn_blocking(move || fetch(&app, &target, body.as_deref()))
        .await
        .map_err(|e| CallError::Unreadable {
            detail: e.to_string(),
        })?
}

#[tauri::command]
async fn call(app: AppHandle, route: Route) -> Result<Reply, CallError> {
    blocking_fetch(app, route.target(), None).await
}

#[tauri::command]
async fn decide(app: AppHandle, decision: Decision) -> Result<Reply, CallError> {
    blocking_fetch(app, Decision::TARGET.into(), Some(decision.body())).await
}

#[cfg(target_os = "windows")]
fn apply_material(window: &tauri::WebviewWindow) -> Material {
    use tauri::window::{Effect, EffectsBuilder};
    let effects = EffectsBuilder::new().effect(Effect::Mica).build();
    if window.set_effects(effects).is_ok() {
        Material::Mica
    } else {
        Material::None
    }
}

#[cfg(target_os = "macos")]
fn apply_material(window: &tauri::WebviewWindow) -> Material {
    use tauri::window::{Effect, EffectsBuilder};
    let effects = EffectsBuilder::new()
        .effect(Effect::LiquidGlassRegular)
        .effect(Effect::Sidebar)
        .build();
    if window.set_effects(effects).is_ok() {
        Material::Glass
    } else {
        Material::None
    }
}

#[cfg(not(any(target_os = "windows", target_os = "macos")))]
fn apply_material(_window: &tauri::WebviewWindow) -> Material {
    Material::None
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_os::init())
        .setup(|app| {
            let window = app
                .get_webview_window("main")
                .expect("main window is declared in tauri.conf.json");
            let vars = Vars::from_process();
            let cwd = std::env::current_dir().unwrap_or_default();
            app.manage(Shared {
                startup: Mutex::new(Startup::Starting {
                    step: Step::Looking,
                }),
                info: Mutex::new(None),
                working: AtomicBool::new(false),
                material: apply_material(&window),
                locations: state::locate(Platform::host(), &vars, &cwd),
                vars,
            });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            startup_state,
            begin_startup,
            material,
            call,
            decide
        ])
        .run(tauri::generate_context!())
        .expect("error while running the adperf app");
}
