use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::time::Duration;
use tauri::{AppHandle, Manager, RunEvent};

struct ApiServerState(Mutex<Option<Child>>);

const API_PORT: u16 = 8765;

fn project_root() -> std::path::PathBuf {
    if let Ok(root) = std::env::var("EXAM_COACH_ROOT") {
        let p = std::path::PathBuf::from(&root);
        if p.join(".venv").exists() {
            return p;
        }
    }
    let dev = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..");
    if dev.join(".venv").exists() {
        return dev;
    }
    if let Ok(home) = std::env::var("HOME") {
        let desktop = std::path::PathBuf::from(home).join("Desktop/Exam Practice Coach");
        if desktop.join(".venv").exists() {
            return desktop;
        }
    }
    dev
}

fn wait_for_api(timeout: Duration) -> bool {
    let start = std::time::Instant::now();
    while start.elapsed() < timeout {
        if std::net::TcpStream::connect(("127.0.0.1", API_PORT)).is_ok() {
            return true;
        }
        std::thread::sleep(Duration::from_millis(200));
    }
    false
}

fn spawn_api() -> Result<Child, String> {
    let root = project_root();
    let python = root.join(".venv/bin/python");
    let script = root.join("api_server.py");
    if !python.exists() {
        return Err(format!("Missing venv: {}. Run ./start.sh first.", python.display()));
    }
    Command::new(&python)
        .arg(&script)
        .env("EXAM_COACH_HOST", "127.0.0.1")
        .env("EXAM_COACH_PORT", API_PORT.to_string())
        .current_dir(&root)
        .stdout(Stdio::inherit())
        .stderr(Stdio::inherit())
        .spawn()
        .map_err(|e| format!("Failed to start API: {e}"))
}

fn kill_api(handle: &AppHandle) {
    if let Some(state) = handle.try_state::<ApiServerState>() {
        if let Ok(mut g) = state.0.lock() {
            if let Some(c) = g.as_mut() {
                let _ = c.kill();
            }
            *g = None;
        }
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(ApiServerState(Mutex::new(None)))
        .setup(|app| {
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }
            let child = spawn_api().map_err(std::io::Error::other)?;
            app.state::<ApiServerState>().0.lock().unwrap().replace(child);

            if !wait_for_api(Duration::from_secs(45)) {
                return Err(Box::new(std::io::Error::other(
                    "Python API did not start on port 8765. Run ./start.sh from the app folder.",
                )));
            }
            log::info!("API ready on port {API_PORT}");
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error building app")
        .run(|handle, event| {
            if matches!(event, RunEvent::Exit) {
                kill_api(handle);
            }
        });
}
