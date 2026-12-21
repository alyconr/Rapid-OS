import type { Theme } from "@earendil-works/pi-coding-agent";
import { label, translator } from "../i18n.ts";
import { displayed, verdictOf, type Dashboard } from "../state.ts";
import { badge, clean, description, heading, layout, split, tint, toneOf } from "../theme.ts";
import { measures, verdictText } from "./overview.ts";

// Preserve the original evaluation text for deterministic replay.
function strengthReason(reason: string, language: string) {
    const match = /^The (\d+) test files of the run fail without the implementation(?: and cover the (\d+) acceptance criteria)?\.$/.exec(reason);
    if (!match) return clean(reason);
    const [, files, criteria] = match;
    if (language === "es") {
        const result = files === "1" ? "1 archivo de pruebas falla" : files + " archivos de pruebas fallan";
        return result + " sin la implementación." + (criteria ? " Criterios cubiertos · " + criteria : "");
    }
    const result = files === "1" ? "1 test file fails" : files + " test files fail";
    return result + " without the implementation." + (criteria ? " Criteria covered · " + criteria : "");
}

export function quality(s: Dashboard, theme: Theme, width: number, detail: boolean) {
    const t = translator(s.language), data = s.data, spec = data?.spec, run = displayed(data);
    if (!run) return layout(theme, width, [[t("No active run")]]);
    const check = run.test_strength, verdict = verdictOf(data);
    const warnings = [
        ...(check?.warnings ?? []).map(v => clean(typeof v === "string" ? v : JSON.stringify(v))),
        ...(check?.weakened ?? []).map(w => clean(`${t("Weakened tests")} · ${w.path} · ${label(s.language, w.kind)} ×${w.count}`)),
        ...(check?.uncovered_files?.length ? [clean(`${t("Files without coverage")} · ${check.uncovered_files.join(", ")}`)] : []),
    ];
    const rules = spec?.business_rules ?? [];
    return layout(theme, width, [
        {
            left: w => [heading(theme, t("Verdict")), verdict ? badge(theme, toneOf(verdict), verdictText(verdict))
                : badge(theme, "pending", t("No verdict yet")),
                ...(verdict || !data?.run ? [] : [tint(theme, "info", t("Verdict arrives when the run closes."))]), "", ...measures(s, theme, w, true)],
            right: w => [heading(theme, t("Test strength")), ...(check ? [
                split(badge(theme, toneOf(check.verdict), label(s.language, check.verdict)), clean(check.evidence_id), w),
                ...(check.reason ? [strengthReason(check.reason, s.language)] : []),
                ...(check.accepted ? [clean(`${t("Accepted by")} ${check.accepted.reviewer ?? "—"}`)] : [])] : [tint(theme, "info", t("Not measured"))])],
        },
        warnings.length ? [heading(theme, t("Warnings")), ...warnings.map(v => badge(theme, "pending", v))] : undefined,
        [heading(theme, t("Acceptance criteria")), ...(spec?.acceptance_criteria.length ? spec.acceptance_criteria.flatMap((text, i) => {
            const id = `AC${i + 1}`, c = check?.criteria?.find(c => c.id === id);
            return [split(badge(theme, toneOf(c?.status ?? "info"), id) + "  " + theme.bold(c ? label(s.language, c.status) : t("Not measured")), "", width),
                "  " + description(id, text), ...(c?.files.length && detail ? [tint(theme, "info", "  " + clean(c.files.join(", ")))] : [])];
        }) : [tint(theme, "info", t("No criteria measured"))])],
        rules.length ? [heading(theme, t("Business rules")), ...rules.map((v, i) => `${i + 1}. ${clean(v)}`)] : undefined,
    ]);
}
