import { available } from "../domain/stock";
export const preview = (quantity: unknown) => available(12, quantity);
