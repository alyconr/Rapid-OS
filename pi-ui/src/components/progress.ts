import type { Theme } from "@earendil-works/pi-coding-agent";
import { label, phases, translator } from "../i18n.ts";
import { experiment, clock, displayed, exploring, progress, sync, verdictOf, type Dashboard } from "../state.ts";
import { badge, bar, clean, fit, mark, minutes, split, tint, title, toneOf } from "../theme.ts";

/** One or two lines above the editor. The last valid state stays, with its age when a read fails. */
export function widget(s: Dashboard, theme: Theme, width: number): string[] {
    const t = translator(s.language), data = s.data, r = displayed(data), action = data?.next_action;
    const tag = title(theme, `${mark} RAPID OS`), state = sync(s);
    if (!data) return [fit(`${tag}  ${s.failed ? badge(theme, "error", t(s.problem ?? "No data")) : badge(theme, "updating", t("Loading"))}`, width)];
    const problem = data.diagnostics[0];
    if (problem && !r) return [fit(`${tag}  ${badge(theme, "error", `${problem.code}  ${problem.message}`)}`, width)];
    const status = problem ? badge(theme, "error", problem.code)
        : state === "stale" ? badge(theme, "error", `${t("Outdated")} ${minutes(s.now - (s.updated ?? s.now))}`)
        : state === "updating" ? badge(theme, "updating", t("Updating"))
        : s.busy ? badge(theme, "running", t("Working")) : tint(theme, "info", "/rapid");
    if (!data.project.initialized) return [split(`${tag}  ${badge(theme, "pending", t("No project"))} · ${clean(s.parent || "/rapid-init")}`, status, width)];
    const e = experiment(data), time = clock(s);
    if (e?.ended_at) return [split(tag + "  EXPLORE  " + badge(theme,
        e.outcome === "validated" ? "pass" : e.outcome === "refuted" ? "error" : "pending",
        label(s.language, e.outcome).toUpperCase()) + "  " + clean(e.hypothesis), status, width)];
    if (exploring(data)) return [split(`${tag}  ${badge(theme, time.warning || time.expired ? "pending" : "running", "EXPLORE")}  ${
        clean(data.exploration?.hypothesis ?? "/rapid-explore")}`, [time.expired ? t("Time expired")
            : Number.isFinite(time.remaining) ? Math.ceil(time.remaining / 60000) + "m" : clean(action?.remaining), status].filter(Boolean).join("  "), width)];
    if (!r) return [split(`${tag}  ${t("No active run")}`, status, width)];

    const passed = r.gates.filter(g => g.status === "pass").length;
    const gates = `${t("Gates")} ${passed}/${r.gates.length}`, name = clean(data.spec?.title ?? r.id ?? r.run_id);
    if (!data.run) {
        const verdict = verdictOf(data) ?? r.status;
        return [split(`${tag}  ${badge(theme, toneOf(verdict), verdict === r.status ? label(s.language, verdict)
            : verdict.toUpperCase().replaceAll("_", " "))}  ${gates}  ${name}`, status, width)];
    }
    const { active, done, total } = progress(r), kind = action?.kind ?? "";
    const task = r.tasks.find(k => k.id === action?.task_id) ?? active;
    const about = kind === "await_human_approval" ? (action?.gate_ids ?? data.awaiting_human).join(", ") : task ? `${task.id} ${task.title ?? ""}` : "";
    return [split(`${tag}  ${clean(r.mode).toUpperCase()}  ${tint(theme, total && done === total ? "pass" : "running",
        bar(total ? done / total : 0, width < 70 ? 8 : 14))} ${done}/${total}  ${name}`, status, width),
        split(badge(theme, toneOf(kind), phases[kind] ? t(phases[kind]) : label(s.language, r.status)) + (about ? ` · ${clean(about)}` : ""), gates, width)];
}
