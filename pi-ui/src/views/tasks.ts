import type { Theme } from "@earendil-works/pi-coding-agent";
import { label, translator } from "../i18n.ts";
import { displayed, exploring, progress, type Dashboard } from "../state.ts";
import { badge, clean, description, layout, meter, split, tint, toneOf, type Block } from "../theme.ts";

export function tasks(s: Dashboard, theme: Theme, width: number, detail: boolean) {
    const data = s.data, t = translator(s.language), run = displayed(data);
    if (!run) return layout(theme, width, [[exploring(data) ? t("No formal tasks") : t("No active run")]]);
    if (!run.tasks.length) return layout(theme, width, [[t("No tasks")]]);
    const { done, total } = progress(run);
    const current = data?.run ? run.tasks.find(k => k.id === data.next_action?.task_id) ?? progress(run).active : undefined;
    const rows = run.tasks.map((task): Block => {
        const mine = data!.evidence.filter(e => task.evidence_ids.includes(e.id));
        const name = description(task.id, (detail && task.description) || task.title);
        return [
            split(badge(theme, toneOf(task.status), task.id) + "  " + (task === current ? theme.bold(name) : name),
                toneOf(task.status) === "pass" ? "" : label(s.language, task.status), width),
            ...(detail && task.description ? [name] : []),
            ...(detail ? mine.map(e => tint(theme, "info", `  ${clean(e.id)}  ${clean(e.result ? e.result + " · " : "")}${clean(e.summary)}`))
                : task.evidence_ids.length ? [tint(theme, "info", `  ${t("Evidence")} ${clean(task.evidence_ids.join("  "))}`)] : []),
            ...(detail && task.reason ? [tint(theme, "info", "  " + clean(task.reason))] : []),
        ];
    });
    return layout(theme, width, [[meter(theme, t("Tasks"), done, total, Math.min(width, 64), true)], ...rows]);
}
