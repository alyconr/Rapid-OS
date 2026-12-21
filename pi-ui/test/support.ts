// Snapshots recorded from the real CLI: `rapid status --json --full` during the e2e scenarios of tests/.
// Temporary paths are shortened. tests/test_pi_ui.py keeps the Python side of the contract.
import { readFileSync } from "node:fs";
import type { SessionEntry, Theme } from "@earendil-works/pi-coding-agent";
import { parseSnapshot, type Dashboard, type Snapshot } from "../src/state.ts";
import { totals } from "../src/usage.ts";

const recorded = JSON.parse(readFileSync(new URL("./snapshots.json", import.meta.url), "utf8")) as Record<string, unknown>;
export const names = Object.keys(recorded);
export const snapshot = (name: string, language: "en" | "es" = "en"): Snapshot =>
    parseSnapshot(JSON.stringify({ ...recorded[name] as object, language }));

export const plain = {
    appearance: "dark", fg: (_: string, s: string) => s, style: (s: string) => s, bold: (s: string) => s,
} as unknown as Theme;

const themes = new URL("../node_modules/@earendil-works/pi-coding-agent/dist/modes/interactive/theme/", import.meta.url);
const { loadThemeFromPath } = await import(new URL("theme.js", themes).href);
export const piTheme = (name: "dark" | "light"): Theme =>
    loadThemeFromPath(decodeURIComponent(new URL(name + ".json", themes).pathname).replace(/^\/(\w:)/, "$1"), "truecolor");

export const answer = (model: string, input: number, cacheRead = 0, total = 0) => ({ type: "message",
    message: { role: "assistant", provider: "p", model, usage: { input, output: 0, cacheRead, cacheWrite: 0, cost: { total } } } }) as unknown as SessionEntry;

export function board(data: Snapshot | undefined, extra: Partial<Dashboard> = {}): Dashboard {
    return { data, language: data?.language ?? "en", mode: "compact", failed: false, loading: false, busy: false,
        started: 0, now: 37 * 60000, updated: 36 * 60000, threshold: 50, budget: 0, model: "p/astra",
        usage: totals([answer("astra", 1000, 9000, 0.5)]), context: { tokens: 28159, percent: 10.4, contextWindow: 272000 }, ...extra };
}
