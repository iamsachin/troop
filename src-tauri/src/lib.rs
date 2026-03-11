use std::sync::Mutex;
use tauri::Manager;

/// Holds the sidecar child process handle for lifecycle management.
pub struct SidecarState {
    pub child: Option<tauri_plugin_shell::process::CommandChild>,
}

/// Placeholder: starts the Python backend sidecar.
/// Full implementation in Plan 02.
#[tauri::command]
async fn start_backend(app: tauri::AppHandle) -> Result<String, String> {
    let sidecar_command = app
        .shell()
        .sidecar("backend")
        .map_err(|e| format!("Failed to create sidecar command: {}", e))?;

    let (_rx, child) = sidecar_command
        .spawn()
        .map_err(|e| format!("Failed to spawn sidecar: {}", e))?;

    let state = app.state::<Mutex<SidecarState>>();
    let mut state_guard = state.lock().map_err(|e| e.to_string())?;
    state_guard.child = Some(child);

    Ok("Backend starting".to_string())
}

/// Placeholder: checks if the Python backend is healthy.
/// Full implementation in Plan 02.
#[tauri::command]
async fn check_backend_health() -> Result<String, String> {
    let client = reqwest::Client::new();
    let resp = client
        .get("http://127.0.0.1:8008/health")
        .timeout(std::time::Duration::from_secs(2))
        .send()
        .await
        .map_err(|e| format!("Health check failed: {}", e))?;

    if resp.status().is_success() {
        Ok("ok".to_string())
    } else {
        Err(format!("Backend unhealthy: {}", resp.status()))
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .manage(Mutex::new(SidecarState { child: None }))
        .invoke_handler(tauri::generate_handler![start_backend, check_backend_health])
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                let state = window.app_handle().state::<Mutex<SidecarState>>();
                if let Some(child) = state.lock().unwrap().child.take() {
                    let _ = child.kill();
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
