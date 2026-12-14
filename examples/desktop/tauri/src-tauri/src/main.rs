use rapid_stock::modules::inventory;

#[tauri::command]
fn ready(app: tauri::AppHandle) {
    if std::env::args().any(|s| s == "--rapid-smoke") {
        println!("RAPID_DESKTOP_READY");
        app.exit(0);
    }
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![inventory::preview, ready])
        .run(tauri::generate_context!())
        .expect("desktop runtime failed");
}
