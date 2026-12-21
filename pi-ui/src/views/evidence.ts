import type { Theme } from "@earendil-works/pi-coding-agent";
import { evidenceKinds, label, translator } from "../i18n.ts";
import { displayed, type Dashboard, type Evidence } from "../state.ts";
import { badge, clean, fit, heading, layout, split, tint, type Tone } from "../theme.ts";

const tone = (result: string | null): Tone => result === "PASS" ? "pass" : result === "FAIL" ? "error" : result ? "pending" : "info";

export function evidence(s: Dashboard, theme: Theme, width: number, detail: boolean) {
    const t = translator(s.language), records = s.data?.evidence;
    if (!displayed(s.data) || !records?.length) return layout(theme, width, [[t("No evidence yet")]]);
    const kinds = Object.keys(evidenceKinds);
    const order = (kind: string) => kinds.includes(kind) ? kinds.indexOf(kind) : kinds.length;
    const groups = Map.groupBy(records, e => e.kind);
    return layout(theme, width, [...groups].sort(([a], [b]) => order(a) - order(b)).map(([kind, items]) => {
        // Equal records fold into one row that still names every id. Details list them one by one.
        const same = Map.groupBy(items, (e: Evidence) => detail ? e.id : JSON.stringify([e.result, e.summary, e.passed, e.failed, e.skipped]));
        return [split(heading(theme, evidenceKinds[kind] ? t(evidenceKinds[kind]) : label(s.language, kind)), String(items.length), width),
            ...[...same.values()].flatMap(list => {
                const e = list[0], head = badge(theme, tone(e.result), list.map(x => x.id).join(" ")) + (e.result ? "  " + clean(e.result) : "");
                const links = [...new Set(list.flatMap(x => [...(x.task_ids ?? []), ...(x.gate_ids ?? [])]))].map(clean).join(" · ");
                const line = `${head}  ${clean(e.summary)}`;
                return detail ? [head, "  " + clean(e.summary), ...(links ? [tint(theme, "info", `  ${t("Related to")} ${links}`)] : [])] : [fit(line, width)];
            })];
    }));
}
