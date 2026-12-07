use std::path::PathBuf;
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::Duration;

use serde::Serialize;
use tauri::{AppHandle, DragDropEvent, Emitter, Manager, State, WindowEvent};
use tauri_plugin_dialog::DialogExt;

use adperf_client::route::{Decision, Route};
use adperf_client::service::{self, CallError, Reply};
use adperf_client::startup::{self, ServeProcess, Settings, Startup, Step};
use adperf_client::state::{self, Platform, ServiceInfo, Vars};
use adperf_client::upload::{
    COMMIT_TARGET, Chosen, Dropped, EXPORT_EXTENSION, HandleError, HandleId, Overrides,
    PREVIEW_TARGET, Rejection, UploadPlatform, Uploads, upload_id_of, validate,
};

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
    uploads: Mutex<Uploads>,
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

#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
enum UploadError {
    Rejected { reason: Rejection },
    UnknownHandle,
    NotPreviewed,
    NotRunning,
    Unreachable { detail: String, refused: bool },
    Unreadable { detail: String },
}

impl From<CallError> for UploadError {
    fn from(error: CallError) -> Self {
        match error {
            CallError::NotRunning => UploadError::NotRunning,
            CallError::Unreachable { detail, refused } => {
                UploadError::Unreachable { detail, refused }
            }
            CallError::Unreadable { detail } => UploadError::Unreadable { detail },
        }
    }
}

impl From<HandleError> for UploadError {
    fn from(error: HandleError) -> Self {
        match error {
            HandleError::UnknownHandle => UploadError::UnknownHandle,
            HandleError::NotPreviewed => UploadError::NotPreviewed,
        }
    }
}

fn hold_file(app: &AppHandle, path: &std::path::Path) -> Result<Chosen, Rejection> {
    let file = validate(path)?;
    let shared = app.state::<Shared>();
    let chosen = shared.uploads.lock().expect("uploads lock").hold(file);
    Ok(chosen)
}

fn pick_path(app: &AppHandle) -> Option<PathBuf> {
    #[cfg(debug_assertions)]
    if let Some(forced) = app.state::<Shared>().vars.get("ADPERF_TEST_PICK") {
        return Some(PathBuf::from(forced));
    }
    let mut dialog = app
        .dialog()
        .file()
        .add_filter("CSV export", &[EXPORT_EXTENSION]);
    if let Some(window) = app.get_webview_window("main") {
        dialog = dialog.set_parent(&window);
    }
    dialog.blocking_pick_file()?.into_path().ok()
}

#[tauri::command]
async fn choose_export(app: AppHandle) -> Result<Option<Chosen>, UploadError> {
    let picked = tauri::async_runtime::spawn_blocking({
        let app = app.clone();
        move || pick_path(&app)
    })
    .await
    .map_err(|e| UploadError::Unreadable {
        detail: e.to_string(),
    })?;
    match picked {
        None => Ok(None),
        Some(path) => hold_file(&app, &path)
            .map(Some)
            .map_err(|reason| UploadError::Rejected { reason }),
    }
}

#[tauri::command]
async fn preview_upload(
    app: AppHandle,
    handle: HandleId,
    overrides: Overrides,
    platform: UploadPlatform,
) -> Result<Reply, UploadError> {
    let request = app
        .state::<Shared>()
        .uploads
        .lock()
        .expect("uploads lock")
        .preview_body(&handle, &overrides, platform)?;
    let reply = blocking_fetch(app.clone(), PREVIEW_TARGET.into(), Some(request.body)).await?;
    if reply.status == 200
        && let Some(upload_id) = upload_id_of(&reply.body)
    {
        app.state::<Shared>()
            .uploads
            .lock()
            .expect("uploads lock")
            .previewed(&handle, request.generation, upload_id);
    }
    Ok(reply)
}

#[tauri::command]
async fn commit_upload(app: AppHandle, handle: HandleId) -> Result<Reply, UploadError> {
    let body = app
        .state::<Shared>()
        .uploads
        .lock()
        .expect("uploads lock")
        .commit_body(&handle)?;
    let reply = blocking_fetch(app.clone(), COMMIT_TARGET.into(), Some(body)).await?;
    if reply.status == 202 {
        app.state::<Shared>()
            .uploads
            .lock()
            .expect("uploads lock")
            .release(&handle);
    }
    Ok(reply)
}

#[tauri::command]
fn discard_upload(shared: State<'_, Shared>, handle: HandleId) {
    shared
        .uploads
        .lock()
        .expect("uploads lock")
        .release(&handle);
}

fn relay_drops(window: &tauri::WebviewWindow) {
    let app = window.app_handle().clone();
    window.on_window_event(move |event| {
        let WindowEvent::DragDrop(drag) = event else {
            return;
        };
        match drag {
            DragDropEvent::Enter { .. } | DragDropEvent::Over { .. } => {
                let _ = app.emit("upload_drag", true);
            }
            DragDropEvent::Leave => {
                let _ = app.emit("upload_drag", false);
            }
            DragDropEvent::Drop { paths, .. } => {
                let _ = app.emit("upload_drag", false);
                let landed = match paths.as_slice() {
                    [one] => hold_file(&app, one)
                        .map(Dropped::Chosen)
                        .unwrap_or_else(|reason| Dropped::Rejected { reason }),
                    _ => Dropped::Rejected {
                        reason: Rejection::Several,
                    },
                };
                let _ = app.emit("upload_dropped", landed);
            }
            _ => {}
        }
    });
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
        .plugin(tauri_plugin_dialog::init())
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
                uploads: Mutex::new(Uploads::default()),
            });
            relay_drops(&window);
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            startup_state,
            begin_startup,
            material,
            call,
            decide,
            choose_export,
            preview_upload,
            commit_upload,
            discard_upload
        ])
        .run(tauri::generate_context!())
        .expect("error while running the adperf app");
}
