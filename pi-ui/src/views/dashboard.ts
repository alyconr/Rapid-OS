import type { ExtensionContext, Theme } from "@earendil-works/pi-coding-agent";
import { matchesKey, visibleWidth } from "@earendil-works/pi-tui";
import { translator } from "../i18n.ts";
import { experimentPage } from "./explore.ts";
import { experiment, current, displayed, exploring, sync, type Dashboard } from "../state.ts";
import { ascii, badge, clean, drawRule, fit, isRule, mark, output, plainRule, split, tint, title } from "../theme.ts";
import { tasks } from "./tasks.ts";
import { usageRows } from "./usage.ts";
import { gates } from "./gates.ts";
import { quality } from "./quality.ts";
import { actions, settings } from "./actions.ts";
import { overview } from "./overview.ts";
import { evidence } from "./evidence.ts";

export const pages = ["Overview", "Tasks", "Gates", "Usage", "Quality", "Evidence", "Actions", "Settings"] as const;
export type Page = typeof pages[number];

/** Rows of a page, starting with a rule. Rules are markers that the frame draws. */
export function pageRows(page: Page, s: Dashboard, theme: Theme, width: number, detail = false) {
    if (experiment(s.data) && ["Tasks", "Gates", "Quality", "Evidence"].includes(page))
        return experimentPage(page, s, theme, width, detail);
    switch (page) {
        case "Usage": return usageRows(s, theme, width);
        case "Tasks": return tasks(s, theme, width, detail);
        case "Gates": return gates(s, theme, width, detail);
        case "Quality": return quality(s, theme, width, detail);
        case "Evidence": return evidence(s, theme, width, detail);
        case "Actions": return actions(s, theme, width);
        case "Settings": return settings(s, theme, width);
        default: return overview(s, theme, width, detail);
    }
}

export function syncBadge(s: Dashboard, theme: Theme) {
    const t = translator(s.language), state = sync(s);
    return state === "updating" ? badge(theme, "updating", t(s.data ? "Updating" : "Loading"))
        : state === "stale" ? badge(theme, "error", t("Outdated")) : state === "error" ? badge(theme, "error", t("Error")) : "";
}

// The frame sits inside an overlay. Past this width a line gets hard to follow.
const maxWidth = 156, chrome = 7;

export function frame(page: Page, s: Dashboard, theme: Theme, width: number, rows: number, offset: number, detail: boolean) {
    const t = translator(s.language), w = Math.max(1, width - 4), index = pages.indexOf(page);
    const d = s.data, run = displayed(d);
    const kind = experiment(d)?.ended_at ? t("Explore completed").toUpperCase() : exploring(d) ? "EXPLORE" : d && !d.run && run ? t(run.status === "finished" ? "Run completed" : "Last run").toUpperCase()
        : clean(run?.mode).toUpperCase();
    const line = ascii ? "-" : "─", edge = theme.fg("dim", ascii ? "|" : "│");
    const border = (open: string, close: string, left = "", right = "") => {
        const a = left && ` ${left} `, b = right && ` ${right} `;
        const room = width - 4 - visibleWidth(a) - visibleWidth(b);
        if (room < 1) return theme.fg("dim", fit(open + line.repeat(Math.max(0, width - 2)) + close, width));
        return theme.fg("dim", open + line) + a + theme.fg("dim", line.repeat(room)) + b + theme.fg("dim", line + close);
    };
    const box = (row: string) => {
        if (isRule(row)) return drawRule(theme, row, width);
        const text = fit(row, w);
        return fit(`${edge} ${text}${" ".repeat(Math.max(0, w - visibleWidth(text)))} ${edge}`, width);
    };
    const about = [clean(d?.project.branch), clean(d?.project.archetype).toUpperCase(), s.language.toUpperCase()].filter(Boolean).join(" · ");
    const state = syncBadge(s, theme);
    const name = (i: number, long: boolean) => {
        const text = (long ? i + 1 + " " : "") + t(pages[i]);
        return i === index ? title(theme, `[${text}]`) : text;
    };
    const tabs = [true, false].map(long => pages.map((_, i) => name(i, long)).join("  ")).find(x => visibleWidth(x) <= w)
        ?? `${title(theme, `[${t(page)}]`)}  ${index + 1}/${pages.length} · ${t("Choose a view")} 1-8`;

    const [top, ...content] = pageRows(page, s, theme, w, detail);
    const max = Math.max(1, Math.min(40, Math.floor(rows * 0.95) - chrome));
    const start = Math.max(0, Math.min(offset, content.length - max));
    const shown = content.slice(start, start + max);
    const choosing = page === "Settings" || page === "Actions" && current(s);
    const enter = choosing ? t("Select") : page === "Usage" || page === "Actions" ? "" : t(detail ? "Collapse" : "Expand");
    const nav = [ascii ? "1-8" : "← →  ↑ ↓", enter && "Enter " + enter, "R " + t("Refresh"), "Esc " + t("Back")].filter(Boolean).join("   ");
    return {
        offset: start,
        lines: output([
            border(ascii ? "+" : "╭", ascii ? "+" : "╮", title(theme, `${mark} RAPID OS`), kind && title(theme, kind)),
            ...[split(theme.bold(clean(d?.project.name) || "—"), [tint(theme, "info", about), state].filter(Boolean).join("  "), w), tabs,
                start ? plainRule : top ?? plainRule, ...shown, plainRule,
                tint(theme, "info", split(nav, `${start + shown.length}/${content.length}`, w))].map(box),
            border(ascii ? "+" : "╰", ascii ? "+" : "╯"),
        ]),
    };
}

export async function dashboard(ctx: ExtensionContext, s: Dashboard, initial: Page, refresh: () => void) {
    let page = pages.indexOf(initial), offset = 0, detail = false;
    return ctx.ui.custom<Page | undefined>((tui, theme, _keys, done) => ({
        invalidate() {},
        handleInput(key: string) {
            if (matchesKey(key, "escape") || key === "q") return done(undefined);
            if (matchesKey(key, "enter") || key === "d") {
                // Actions need a complete, current read. Settings are local.
                if (pages[page] === "Settings" || pages[page] === "Actions" && current(s)) return done(pages[page]);
                if (pages[page] !== "Usage" && pages[page] !== "Actions") { detail = !detail; offset = 0; }
            } else if (matchesKey(key, "left") || matchesKey(key, "right") || matchesKey(key, "tab") || /^[1-8]$/.test(key)) {
                page = /^[1-8]$/.test(key) ? Number(key) - 1 : (page + (matchesKey(key, "left") ? -1 : 1) + pages.length) % pages.length;
                offset = 0;
                detail = false;
            } else if (matchesKey(key, "up")) offset = Math.max(0, offset - 1);
            else if (matchesKey(key, "down")) offset++;
            else if (matchesKey(key, "pageUp")) offset = Math.max(0, offset - 8);
            else if (matchesKey(key, "pageDown")) offset += 8;
            else if (key === "r" || key === "R") refresh();
            tui.requestRender();
        },
        render(width: number) {
            const view = frame(pages[page], s, theme, width, tui.terminal.rows, offset, detail);
            offset = view.offset;
            return view.lines;
        },
    }), { overlay: true, overlayOptions: { width: maxWidth, maxHeight: "95%", anchor: "center" } });
}
