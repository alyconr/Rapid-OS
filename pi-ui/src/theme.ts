import { stripVTControlCharacters } from "node:util";
import type { Theme } from "@earendil-works/pi-coding-agent";
import { rgbColor, truncateToWidth, visibleWidth, wrapTextWithAnsi } from "@earendil-works/pi-tui";

// Treat project text and CLI output as data, never as terminal control sequences.
export function clean(value: unknown) {
    return stripVTControlCharacters(String(value ?? ""))
        .replace(/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g, " ").trim();
}
export const ascii = process.env.RAPID_PI_ASCII === "1";
export const atLeast = ascii ? ">=" : "≥";
// One column each, so replacing them last keeps every width already measured.
const symbols: Record<string, string> = { "→": ">", "←": "<", "·": "-", "≥": ">", "—": "-", "›": ">", "×": "x", "Σ": "#", "…": "~" };
export const output = (rows: string[]) => ascii ? rows.map(row => row.replace(/[→←·≥—›×Σ…]/g, c => symbols[c])) : rows;
export function fit(text: string, width: number) {
    // Most rows already fit. Pi caches this width, truncating measures it again every time.
    if (visibleWidth(text) <= width) return text;
    return width > 0 ? truncateToWidth(text, width, ascii ? "..." : "…") : "";
}
export function split(left: string, right: string, width: number) {
    const room = width - visibleWidth(right) - 1;
    if (room < 12) return fit(left, width);
    const start = fit(left, room);
    return start + " ".repeat(room - visibleWidth(start) + 1) + right;
}

// Theme tokens where Pi has one. Violet, amber and blue have no token, so they follow the background.
const palette = {
    brand: { dark: rgbColor(165, 180, 252), light: rgbColor(79, 70, 229) },
    violet: { dark: rgbColor(196, 160, 255), light: rgbColor(124, 58, 237) },
    amber: { dark: rgbColor(251, 176, 64), light: rgbColor(180, 83, 9) },
    blue: { dark: rgbColor(125, 190, 255), light: rgbColor(29, 99, 200) },
};
export type Tone = "pass" | "running" | "pending" | "approval" | "error" | "updating" | "info";
const glyphs: Record<Tone, [string, string]> = {
    pass: ["✓", "[ok]"], running: ["●", "[*]"], pending: ["○", "[ ]"], approval: ["◈", "[!]"],
    error: ["✗", "[x]"], updating: ["↻", "[~]"], info: ["·", "-"],
};
export const glyph = (tone: Tone) => glyphs[tone][ascii ? 1 : 0];

export function tint(theme: Theme, tone: Tone, text: string) {
    switch (tone) {
        case "pass": return theme.fg("success", text);
        case "pending": return theme.fg("warning", text);
        case "error": return theme.fg("error", text);
        case "info": return theme.fg("muted", text);
        case "approval": return theme.style(text, { fg: palette.amber[theme.appearance], bold: true });
        case "running": return theme.style(text, { fg: palette.violet[theme.appearance] });
        case "updating": return theme.style(text, { fg: palette.blue[theme.appearance] });
    }
}

const tones: Record<string, Tone> = {
    done: "pass", pass: "pass", approved: "pass", proved: "pass", validated: "pass",
    in_progress: "running", active: "running", run_baseline: "running", activate: "running",
    implement_task: "running", verify: "running", finish: "running", explore: "running", author_spec: "pending",
    pending: "pending", prepared: "pending", unverified: "pending", waived: "pending", pass_with_waivers: "pending",
    untested: "pending",
    await_human_approval: "approval",
    failed: "error", fail: "error", blocked: "error", rejected: "error", hollow: "error", refuted: "error", abort: "error",
};
export const toneOf = (status?: string | null): Tone => tones[status ?? ""] ?? "info";

// Colour never carries the meaning alone: glyph plus word.
export const badge = (theme: Theme, tone: Tone, text: string) => tint(theme, tone, `${glyph(tone)} ${clean(text)}`);

export const mark = ascii ? "*" : "◆";
export const title = (theme: Theme, s: string) => theme.style(s, { fg: palette.brand[theme.appearance], bold: true });
export const heading = (theme: Theme, s: string) => title(theme, s.toUpperCase());

export function bar(fraction: number, size = 12) {
    let full = Math.max(0, Math.min(size, Math.round(size * fraction) || 0));
    // Never draw an unfinished measure as complete, or a started one as empty.
    if (fraction < 1 && full === size) full = size - 1;
    if (fraction > 0 && !full) full = 1;
    return (ascii ? "#" : "█").repeat(full) + (ascii ? "-" : "░").repeat(size - full);
}
export function count(n: number) {
    return n >= 1e6 ? `${(n / 1e6).toFixed(2)}M` : n >= 1000 ? `${(n / 1000).toFixed(1)}K` : String(n);
}
export const money = (cost: number) => cost > 0 ? `~$${cost.toFixed(3)} USD` : "—";
export const minutes = (ms: number) => {
    const total = Math.max(0, Math.floor(ms / 60000));
    return total < 60 ? `${total}m` : `${Math.floor(total / 60)}h ${total % 60}m`;
};

export function meter(theme: Theme, label: string, n: number, total: number, width: number, percent = false) {
    const fraction = total ? n / total : 0;
    const chart = tint(theme, total && n >= total ? "pass" : "running", bar(fraction, width < 38 ? 7 : width < 56 ? 10 : 14));
    const share = percent ? `  ${String(Math.floor(fraction * 100)).padStart(3)}%` : "";
    return split(label, `${chart}  ${n}/${total}${share}`, width);
}
export function gauge(theme: Theme, label: string, percent: number, tone: Tone, width: number) {
    return split(label, `${tint(theme, tone, bar(percent / 100, width < 38 ? 7 : width < 56 ? 10 : 14))}  ${percent.toFixed(1).padStart(5)}%`, width);
}

// Measures stay readable on wide single-column terminals: labels and values never drift apart.
const readable = 64;
const wide = 106;
const gap = 5;
export const twoColumns = (width: number) => width >= wide;
const half = (width: number) => Math.floor((width - gap) / 2);

type Column = (width: number) => string[];
export type Block = string[] | { left: Column; right: Column };
const wrap = (rows: string[], width: number) => rows.flatMap(row => row ? wrapTextWithAnsi(row, width) : [""]);

// A rule is data until the frame draws it, so its junctions meet the column divider and both borders.
const rules = { "-": "─", v: "┬", "^": "┴", "+": "┼" };
const rule = (above: boolean, below: boolean) => "\0" + (above && below ? "+" : above ? "^" : below ? "v" : "-");
export const isRule = (row: string) => row.startsWith("\0");
export const plainRule = "\0-";

export function drawRule(theme: Theme, row: string, width: number) {
    const line = [...(ascii ? "-" : "─").repeat(Math.max(0, width - 2))];
    const kind = row[1] as keyof typeof rules;
    const at = half(width - 4) + 3;
    if (kind !== "-" && at < line.length) line[at] = ascii ? "+" : rules[kind];
    return theme.fg("dim", fit((ascii ? "+" : "├") + line.join("") + (ascii ? "+" : "┤"), width));
}

/** Sections separated by rules. Side by side from 110 terminal columns, stacked below. Starts with a rule. */
export function layout(theme: Theme, width: number, blocks: (Block | undefined)[]): string[] {
    const rows: string[] = [];
    let above = false;
    const add = (lines: string[], paired = false) => {
        if (!lines.length) return;
        rows.push(rule(above, paired), ...lines);
        above = paired;
    };
    for (const block of blocks) {
        if (!block) continue;
        if (Array.isArray(block)) { add(wrap(block, width)); continue; }
        const side = twoColumns(width) ? half(width) : Math.min(width, readable);
        const a = wrap(block.left(side), side), b = wrap(block.right(side), side);
        if (!twoColumns(width) || !a.length || !b.length) { add(a); add(b); continue; }
        const divider = theme.fg("dim", ascii ? "  |  " : "  │  ");
        add(Array.from({ length: Math.max(a.length, b.length) }, (_, i) =>
            (a[i] ?? "") + " ".repeat(Math.max(0, side - visibleWidth(a[i] ?? ""))) + divider + (b[i] ?? "")), true);
    }
    return rows;
}

// Rapid keeps "AC1: text" and "T001: text" as written. The view already shows the id.
export function description(id: string, text?: string) {
    const value = clean(text);
    return value.startsWith(id + ":") ? value.slice(id.length + 1).trim() : value;
}
