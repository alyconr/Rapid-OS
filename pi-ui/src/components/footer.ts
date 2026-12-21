import type { ReadonlyFooterDataProvider, Theme } from "@earendil-works/pi-coding-agent";
import { translator } from "../i18n.ts";
import type { Dashboard } from "../state.ts";
import { bar, clean, count, fit, minutes, money, split, tint } from "../theme.ts";
import { budgetTone, cacheRate, contextLevel, contextTone } from "../usage.ts";

export function footer(s: Dashboard, theme: Theme, data: ReadonlyFooterDataProvider, width: number) {
    const t = translator(s.language), u = s.usage, percent = s.context?.percent, cache = cacheRate(u);
    const usage = [`Σ ${count(u.tokens)}`, money(u.cost), cache === undefined ? "" : `${t("Cache")} ${cache.toFixed(0)}%`].filter(Boolean).join(" · ");
    const level = contextLevel(percent, s.threshold);
    const context = percent == null ? `${t("Context")} ${t("Unknown")}`
        : `${t("Context")} ${bar(percent / 100, 10)} ${percent.toFixed(1)}%${s.threshold && width >= 80 ? ` · ${t("Threshold")} ${s.threshold}%` : ""}`;
    const where = [clean(data.getGitBranch()), minutes(s.now - s.started)].filter(Boolean).join(" · ");
    const lines = [split(theme.fg("accent", clean(s.model || t("No model"))), usage, width),
        split(tint(theme, level ? contextTone(level) : "info", context), tint(theme, "info", where), width)];
    if (s.budget && u.tokens >= .8 * s.budget) {
        const ratio = u.tokens / s.budget;
        lines.push(fit(tint(theme, budgetTone(ratio), `${t("Budget")} ${count(u.tokens)} / ${count(s.budget)} (${Math.min(100, Math.floor(100 * ratio))}%)` +
            (ratio > 1 ? ` · ${t("Excess")} ${count(u.tokens - s.budget)}` : "")), width));
    }
    const statuses = [...data.getExtensionStatuses()].filter(([key]) => key !== "rapid-os-ui")
        .map(([, message]) => clean(message)).filter(Boolean);
    if (statuses.length) lines.push(fit(statuses.join(" · "), width));
    return lines;
}
