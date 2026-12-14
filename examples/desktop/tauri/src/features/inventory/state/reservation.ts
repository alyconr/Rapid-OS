import { preview, ready } from "../data-access/bridge";
import { validQuantity } from "../model/quantity";

export async function remaining(quantity: number) {
  if (!validQuantity(quantity)) throw new Error("Invalid quantity");
  return preview(quantity);
}
export async function checkBridge() {
  if (await remaining(2) === 10) await ready();
}
