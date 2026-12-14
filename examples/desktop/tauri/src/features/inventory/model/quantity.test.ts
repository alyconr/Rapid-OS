import { expect, test } from "vitest";
import { validQuantity } from "./quantity";
test("reservations need whole non-negative quantities", () => {
  expect([0, 2, -1, 0.5, NaN].map(validQuantity)).toEqual([true, true, false, false, false]);
});
