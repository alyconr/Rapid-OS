import { expect, test } from "vitest";
import { available } from "./stock";
test("rejects overbooking and malformed IPC inputs", () => {
  expect(available(7, 2)).toBe(5);
  expect(available(7, 7)).toBe(0);
  for (const value of [-1, 8, 0.5, "2"]) expect(() => available(7, value)).toThrow();
});
