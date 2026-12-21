import type { Theme } from "@earendil-works/pi-coding-agent";
import { translator } from "../i18n.ts";
import { displayed, experiment, experimentId, type Dashboard } from "../state.ts";
import { badge, bar, clean, count, gauge, heading, layout, minutes, money, split, tint } from "../theme.ts";
import { budgetTone, cacheRate, contextLevel, contextTone, other } from "../usage.ts";

const number = (s: Dashboard) => (n: number) => n.toLocaleString(s.language === "es" ? "es-CO" : "en-US");

/** The short version for Overview: what this Pi session has spent so far. */
export function session(s: Dashboard, theme: Theme, width: number, bars = false) {
    const t = translator(s.language), u = s.usage, percent = s.context?.percent, cache = cacheRate(u);
    const level = contextLevel(percent, s.threshold);
    const rows = [heading(theme, t("Session")), ...(s.model ? [clean(s.model)] : [tint(theme, "info", t("No model"))])];
    if (bars) rows.push(`${count(u.tokens)} tokens    ${money(u.cost)}    ${minutes(s.now - s.started)}`);
    else rows.push(split(t("Tokens"), count(u.tokens), width), split(t("Cost"), money(u.cost), width));
    if (bars && percent != null) rows.push(gauge(theme, t("Context"), percent, contextTone(level), width));
    else rows.push(split(t("Context"), percent == null ? "—" : tint(theme, contextTone(level), `${percent.toFixed(1)}%`), width));
    if (cache !== undefined) rows.push(bars ? gauge(theme, t("Cache"), cache, "pass", width) : split(t("Cache"), `${cache.toFixed(1)}%`, width));
    if (s.budget) rows.push(split(t("Budget"), tint(theme, budgetTone(u.tokens / s.budget), `${Math.min(100, Math.floor(100 * u.tokens / s.budget))}%`), width));
    return rows;
}

export function usageRows(s: Dashboard, theme: Theme, width: number) {
    const t = translator(s.language), num = number(s), u = s.usage, ctx = s.context;
    const run = displayed(s.data);
    const e = experiment(s.data);
    const activity = t(e ? e.ended_at ? "Last exploration" : "Current exploration" : run && !s.data?.run ? "Last run" : "Current run");
    const seen = s.observed?.runId === (e ? experimentId(e) : run?.id ?? run?.run_id) ? s.observed : undefined;
    const price = (cost: number) => cost > 0 ? money(cost) : t("No price reported");
    const level = contextLevel(ctx?.percent, s.threshold), ratio = s.budget ? u.tokens / s.budget : 0;
    const cache = cacheRate(u);
    const wideBar = (percent: number, w: number) => bar(percent / 100, Math.max(8, Math.min(40, w - 8)));
    return layout(theme, width, [
        {
            left: () => [heading(theme, t("Session")), theme.bold(num(u.tokens) + " tokens"), price(u.cost),
                tint(theme, "info", `${t("Time")} ${minutes(s.now - s.started)} · ${clean(s.model || t("No model"))}`)],
            right: () => [heading(theme, activity + (e ? " " + clean(e.id) : "")), ...(s.failed ? [t("Activity unavailable")] : !run && !e ? [t("No active run")] : !seen
                ? [tint(theme, "info", t("Unavailable")), tint(theme, "info", t("No run markers in this session"))]
                : [theme.bold(num(seen.usage.tokens) + " tokens"), price(seen.usage.cost), seen.partial
                    ? badge(theme, "pending", `${t("Partial measurement")}. ${t("Some intervals were not observed.")}`)
                    : badge(theme, "pass", t("Complete measurement"))])],
        },
        [heading(theme, t("Model distribution")), ...(u.models.size ? [] : [tint(theme, "info", t("No model activity yet"))]),
            ...[...u.models].sort(([, a], [, b]) => b.tokens - a.tokens).flatMap(([key, bucket]) => {
                const share = u.tokens ? bucket.tokens / u.tokens : 0, w = Math.min(width, 96);
                const mine = seen?.usage.models.get(key)?.tokens;
                return [split(clean(key === other ? t(other) : key), `${num(bucket.tokens)} · ${money(bucket.cost)}`, w),
                    split(tint(theme, "running", bar(share, Math.max(8, Math.min(48, w - 40)))) + `  ${(share * 100).toFixed(1)}%`,
                        mine ? tint(theme, "info", `${activity} ${num(mine)}`) : "", w)];
            })],
        {
            left: w => [heading(theme, t("Token breakdown")), split(t("Input"), num(u.input), w),
                split("  " + t("Cached"), num(u.read), w), split("  " + t("Uncached"), num(u.input - u.read), w),
                split("    " + t("Cache writes"), num(u.write), w), split(t("Output"), num(u.output), w), "",
                heading(theme, t("Cache efficiency")), cache === undefined ? tint(theme, "info", "—")
                    : `${tint(theme, "pass", wideBar(cache, w))}  ${cache.toFixed(1)}%`],
            right: w => [heading(theme, t("Context window")), ...(ctx?.percent == null ? [tint(theme, "info", t("Unknown"))] : [
                `${tint(theme, contextTone(level), wideBar(ctx.percent, w))}  ${ctx.percent.toFixed(1)}%`,
                split(ctx.tokens == null ? "—" : `${num(ctx.tokens)} / ${num(ctx.contextWindow)}`,
                    `${t("Threshold")} ${s.threshold ? s.threshold + "%" : t("Off")}`, w)]),
                ...(level ? [badge(theme, contextTone(level), level >= 90 ? `${t("Context almost full")}. ${t("Consider /compact")}` : t("Consider /compact"))] : []),
                "", heading(theme, t("Budget")), ...(!s.budget ? [tint(theme, "info", t("Off") + " · /rapid budget 100000")] : [
                    `${tint(theme, budgetTone(ratio), wideBar(ratio * 100, w))}  ${Math.min(100, Math.floor(ratio * 100))}%`,
                    split(`${num(u.tokens)} / ${num(s.budget)}`, ratio > 1 ? tint(theme, "error", `${t("Excess")} ${num(u.tokens - s.budget)}`) : "", w),
                    ...(ratio >= 1 ? [badge(theme, "error", t("Budget exhausted"))] : [])])],
        },
    ]);
}
