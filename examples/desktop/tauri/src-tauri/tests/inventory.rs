use rapid_stock::modules::inventory::available;

#[test]
fn rejects_overbooking() {
    assert_eq!(available(7, 2), Ok(5));
    assert_eq!(available(7, 7), Ok(0));
    assert!(available(7, 8).is_err());
}
