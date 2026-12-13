pub fn available(stock: u32, reserved: u32) -> Result<u32, &'static str> {
    stock.checked_sub(reserved).ok_or("Invalid reservation")
}
