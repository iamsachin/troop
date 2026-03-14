use std::sync::Mutex;
use tauri::Manager;
use tauri_plugin_shell::ShellExt;

/// Holds the sidecar child process handle for lifecycle management.
pub struct SidecarState {
    pub child: Option<tauri_plugin_shell::process::CommandChild>,
}

/// Starts the Python backend sidecar process.
/// Spawns the binary, stores the child handle, and logs stdout/stderr.
#[tauri::command]
async fn start_backend(app: tauri::AppHandle) -> Result<String, String> {
    let sidecar_command = app
        .shell()
        .sidecar("backend")
        .map_err(|e| format!("Failed to create sidecar command: {}", e))?;

    let (mut rx, child) = sidecar_command
        .spawn()
        .map_err(|e| format!("Failed to spawn sidecar: {}", e))?;

    // Store child handle for cleanup
    let state = app.state::<Mutex<SidecarState>>();
    let mut state_guard = state.lock().map_err(|e| e.to_string())?;
    state_guard.child = Some(child);
    drop(state_guard);

    // Log sidecar stdout/stderr in a background task
    tauri::async_runtime::spawn(async move {
        use tauri_plugin_shell::process::CommandEvent;
        while let Some(event) = rx.recv().await {
            match event {
                CommandEvent::Stdout(line) => {
                    let text = String::from_utf8_lossy(&line);
                    eprintln!("[backend stdout] {}", text.trim());
                }
                CommandEvent::Stderr(line) => {
                    let text = String::from_utf8_lossy(&line);
                    eprintln!("[backend stderr] {}", text.trim());
                }
                CommandEvent::Terminated(payload) => {
                    eprintln!(
                        "[backend] process terminated: code={:?} signal={:?}",
                        payload.code, payload.signal
                    );
                    break;
                }
                CommandEvent::Error(err) => {
                    eprintln!("[backend error] {}", err);
                }
                _ => {}
            }
        }
    });

    Ok("Backend starting".to_string())
}

/// Checks if the Python backend is healthy by calling GET /health.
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

/// Generic proxy: forwards a request to the Python backend.
/// Enables Vue to call any Python endpoint through Tauri.
/// Supports method override via `method` parameter (GET, POST, PUT, DELETE).
/// Defaults to GET when no body, POST when body is present.
#[tauri::command]
async fn proxy_request(
    path: String,
    body: Option<String>,
    method: Option<String>,
) -> Result<String, String> {
    let client = reqwest::Client::new();
    let url = format!("http://127.0.0.1:8008/{}", path.trim_start_matches('/'));

    let effective_method = method
        .unwrap_or_else(|| if body.is_some() { "POST".to_string() } else { "GET".to_string() });

    let mut request = match effective_method.to_uppercase().as_str() {
        "GET" => client.get(&url),
        "POST" => client.post(&url),
        "PUT" => client.put(&url),
        "DELETE" => client.delete(&url),
        "PATCH" => client.patch(&url),
        _ => return Err(format!("Unsupported HTTP method: {}", effective_method)),
    };

    if let Some(body_str) = body {
        request = request
            .header("content-type", "application/json")
            .body(body_str);
    }

    let resp = request
        .timeout(std::time::Duration::from_secs(30))
        .send()
        .await
        .map_err(|e| format!("Proxy request failed: {}", e))?;

    let status = resp.status();
    let text = resp
        .text()
        .await
        .map_err(|e| format!("Failed to read response: {}", e))?;

    if status.is_success() {
        Ok(text)
    } else {
        Err(format!("Backend returned {}: {}", status, text))
    }
}

/// Writes text content to a file path on disk (used by conversation export).
#[tauri::command]
async fn write_file(path: String, contents: String) -> Result<String, String> {
    std::fs::write(&path, contents.as_bytes())
        .map_err(|e| format!("Failed to write file: {}", e))?;
    Ok("ok".to_string())
}

/// Attempts graceful shutdown of the Python backend by calling POST /shutdown,
/// then kills the child process.
fn shutdown_backend(state: &Mutex<SidecarState>) {
    // Try to call POST /shutdown first (fire and forget with short timeout)
    let client = reqwest::blocking::Client::builder()
        .timeout(std::time::Duration::from_secs(1))
        .build();
    if let Ok(client) = client {
        let _ = client.post("http://127.0.0.1:8008/shutdown").send();
    }

    // Then kill the child process
    if let Ok(mut guard) = state.lock() {
        if let Some(child) = guard.child.take() {
            let _ = child.kill();
        }
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_keyring::init())
        .plugin(tauri_plugin_dialog::init())
        .manage(Mutex::new(SidecarState { child: None }))
        .invoke_handler(tauri::generate_handler![
            start_backend,
            check_backend_health,
            proxy_request,
            write_file,
        ])
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                let state = window.app_handle().state::<Mutex<SidecarState>>();
                shutdown_backend(&state);
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
