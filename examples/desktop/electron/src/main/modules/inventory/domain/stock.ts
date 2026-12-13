export function available(stock: number, quantity: unknown) {
  if (typeof quantity !== "number" || !Number.isSafeInteger(quantity) || quantity < 0 || quantity > stock)
    throw new RangeError("Invalid reservation");
  return stock - quantity;
}
