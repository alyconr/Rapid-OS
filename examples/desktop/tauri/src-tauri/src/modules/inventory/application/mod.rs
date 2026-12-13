use super::domain::available;

pub fn preview(quantity: u32) -> Result<u32, &'static str> {
    available(12, quantity)
}
