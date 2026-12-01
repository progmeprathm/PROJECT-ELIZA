use std::fs::{create_dir_all, OpenOptions};
use std::io::Write;
use std::net::TcpListener;
use std::path::PathBuf;
use std::sync::Mutex;
use tauri::{
    menu::{Menu, MenuItem},
    tray::TrayIconBuilder,
    Manager, WebviewUrl, WebviewWindowBuilder,
};
use tauri_plugin_shell::process::CommandChild;
use tauri_plugin_shell::ShellExt;

struct SidecarState(Mutex<Option<CommandChild>>);

fn find_free_port() -> u16 {
    TcpListener::bind("127.0.0.1:0")
        .and_then(|listener| listener.local_addr())
        .map(|addr| addr.port())
        .unwrap_or(8001)
}

fn log_dir() -> PathBuf {
    let base = std::env::var("LOCALAPPDATA")
        .map(PathBuf::from)
        .unwrap_or_else(|_| std::env::temp_dir());
    let dir = base.join("ELIZA").join("logs");
    let _ = create_dir_all(&dir);
    dir
}

fn append_log(message: &str) {
    let path = log_dir().join("tauri_shell.log");
    if let Ok(mut file) = OpenOptions::new().create(true).append(true).open(path) {
        let _ = writeln!(file, "{}", message);
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let port = find_free_port();

    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .manage(SidecarState(Mutex::new(None)))
        .setup(move |app| {
            // Spawn Python backend sidecar if bundled; in dev mode it can run via uvicorn
            match app.shell().sidecar("eliza-backend") {
                Ok(cmd) => {
                    match cmd.env("ELIZA_PORT", port.to_string()).spawn() {
                        Ok((mut _rx, child)) => {
                            append_log(&format!("Spawned eliza-backend on port {}", port));
                            if let Ok(mut guard) = app.state::<SidecarState>().0.lock() {
                                *guard = Some(child);
                            }
                        }
                        Err(err) => {
                            append_log(&format!("Failed to spawn sidecar: {}", err));
                        }
                    }
                }
                Err(err) => {
                    append_log(&format!("Sidecar not configured/found: {}", err));
                }
            }

            // Inject discovered port into WebView2 window
            let init_script = format!("window.__ELIZA_API_PORT__ = {};", port);
            let _win = WebviewWindowBuilder::new(app, "main", WebviewUrl::default())
                .title("E.L.I.Z.A. — Personal Intelligence Environment")
                .inner_size(1280.0, 820.0)
                .min_inner_size(960.0, 640.0)
                .initialization_script(&init_script)
                .build()?;

            // System Tray setup
            let show_i = MenuItem::with_id(app, "show", "Open E.L.I.Z.A.", true, None::<&str>)?;
            let quit_i = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&show_i, &quit_i])?;

            let _tray = TrayIconBuilder::new()
                .menu(&menu)
                .tooltip("E.L.I.Z.A. Personal Intelligence Environment")
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "show" => {
                        if let Some(w) = app.get_webview_window("main") {
                            let _ = w.show();
                            let _ = w.set_focus();
                        }
                    }
                    "quit" => {
                        if let Ok(mut guard) = app.state::<SidecarState>().0.lock() {
                            if let Some(child) = guard.take() {
                                let _ = child.kill();
                            }
                        }
                        app.exit(0);
                    }
                    _ => {}
                })
                .build(app)?;

            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                // Hide to system tray instead of killing background automations
                let _ = window.hide();
                api.prevent_close();
            }
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application")
        .run(|app_handle, event| {
            if let tauri::RunEvent::Exit = event {
                if let Ok(mut guard) = app_handle.state::<SidecarState>().0.lock() {
                    if let Some(child) = guard.take() {
                        let _ = child.kill();
                    }
                }
            }
        });
}
