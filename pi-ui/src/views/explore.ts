import type { Theme } from "@earendil-works/pi-coding-agent";
import { experiment, type Dashboard } from "../state.ts";
import { label, translator } from "../i18n.ts";
import { badge, clean, fit, heading, layout, split, tint } from "../theme.ts";

export function journal(s: Dashboard, theme: Theme, w: number) {
    const t = translator(s.language), j = s.data?.exploration_journal;
    return [split(heading(theme, t("Exploration journal")), j ? String(j.total) : "—", w),
        ...Object.entries(j?.counts ?? {}).map(([kind, n]) => split(clean(label(s.language, kind)), String(n), w))];
}

export function experimentPage(page: string, s: Dashboard, theme: Theme, width: number, detail: boolean) {
    const t = translator(s.language), d = s.data!, e = experiment(d)!, j = d.exploration_journal;
    const a = d.exploration ? d.next_action : null;
    const tests = e.observed_test_files ?? a?.observed_test_files ?? [];
    const warnings = [...(e.testing_warnings ?? a?.testing_warnings ?? []).map(code => label(s.language, code)),
        ...a?.architecture ?? [], ...a?.client_secrets ?? [], ...a?.unnoted_files ?? []];
    const outcome = e.outcome ? badge(theme, e.outcome === "validated" ? "pass" : e.outcome === "refuted" ? "error" : "pending",
        clean(label(s.language, e.outcome)).toUpperCase()) : badge(theme, "pending", t("Outcome pending"));
    const details = warnings.map(x => badge(theme, "pending", clean(x)));
    if (page === "Evidence") {
        const notes = [...j?.entries ?? []].reverse();
        return layout(theme, width, [journal(s, theme, width),
            [heading(theme, t("Recent entries")), ...(!notes.length ? [t(j ? "No entries" : "Unavailable")] : []),
                ...notes.flatMap(n => {
                    const kind = n.id === j?.conclusion_id ? "conclusion" : n.kind;
                    const name = clean(n.id + "  " + label(s.language, kind));
                    const row = badge(theme, kind === "debt" || kind === "question" ? "pending" : "info", name);
                    // The immutable closing entry begins with a generated English summary.
                    const preview = kind === "conclusion" ? e.conclusion || e.hypothesis : n.text;
                    return detail ? [row, clean(n.text), tint(theme, "info", clean([n.created_at, n.author, ...n.files].join(" · ")))]
                        : [fit(row + "  " + clean(preview), width)];
                })]]);
    }
    if (page === "Tasks") {
        const mark = (ok: unknown, text: string) => badge(theme, ok ? "pass" : "pending", text);
        return layout(theme, width, [[heading(theme, t("Exploration progress")), tint(theme, "info", t("No formal tasks")),
            mark(e.hypothesis, t("Hypothesis defined")), mark(d.exploration_workspace?.available, t("Prototype workspace")),
            mark(e.testing, t("Testing strategy") + " · " + clean(label(s.language, e.testing))), mark(e.code_changed, t("Code changed")),
            mark(tests.length, t("Observed test files") + " · " + tests.length),
            mark(j?.total, t("Findings recorded") + " · " + (j?.total ?? "—")), outcome],
            detail ? [clean(e.hypothesis), ...tests.map(clean), ...details] : undefined]);
    }
    if (page === "Gates") return layout(theme, width, [[t("Explore has no engineering gates."), outcome],
        e.ended_at ? [clean(e.conclusion)] : [heading(theme, t("Decide in your terminal")),
            "validated · " + t("Hypothesis supported"), "refuted · " + t("Hypothesis disproved"),
            "open · " + t("More evidence needed"), ...(detail ? ["rapid explore end --help"] : [])], details]);
    return layout(theme, width, [{
        left: w => [heading(theme, t("Experiment quality")), outcome,
            split(t("Testing strategy"), clean(label(s.language, e.testing)).toUpperCase(), w),
            split(t("Observed test files"), String(tests.length), w), ...tests.map(clean),
            tint(theme, "info", t(tests.length ? "Tests detected, execution not verified" : "Not reported"))],
        right: w => [...journal(s, theme, w), split(t("Warnings"), String(warnings.length), w), ...details],
    }, [clean(e.hypothesis), clean(e.conclusion)].filter(Boolean)]);
}
