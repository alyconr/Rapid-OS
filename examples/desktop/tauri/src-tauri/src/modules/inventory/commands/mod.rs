use super::application;

#[tauri::command]
pub fn preview(quantity: u32) -> Result<u32, &'static str> {
    application::preview(quantity)
}
