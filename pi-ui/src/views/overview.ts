import { studyRows } from "../comprehend.ts";
import type { Theme } from "@earendil-works/pi-coding-agent";
import { gateKinds, label, phases, translator, type Label } from "../i18n.ts";
import { journal } from "./explore.ts";
import { bar, minutes } from "../theme.ts";
import { clock, experiment, displayed, exploring, gateEvidence, progress, testResult, verdictOf, type Dashboard } from "../state.ts";
import { badge, clean, description, fit, heading, layout, meter, split, tint, toneOf, type Block, type Tone } from "../theme.ts";
import { guidance, tools } from "./actions.ts";
import { session } from "./usage.ts";

export const verdictText = (verdict: string) => clean(verdict).toUpperCase().replaceAll("_", " ");

export function measures(s: Dashboard, theme: Theme, width: number, percent = false) {
    const t = translator(s.language), d = s.data, r = displayed(d);
    if (!d || !r) return [];
    const rows: string[] = [], tasks = progress(r);
    if (tasks.total) rows.push(meter(theme, t("Tasks"), tasks.done, tasks.total, width, percent));
    if (r.gates.length) rows.push(meter(theme, t("Gates"), r.gates.filter(g => g.status === "pass").length, r.gates.length, width, percent));
    const criteria = d.spec?.acceptance_criteria, check = r.test_strength?.criteria;
    if (criteria?.length && check?.length) {
        const proved = criteria.filter((_, i) => check.some(c => c.id === `AC${i + 1}` && c.status === "proved")).length;
        rows.push(meter(theme, t("Acceptance"), proved, criteria.length, width, percent));
    }
    const ev = testResult(d);
    if (ev?.passed != null && ev.failed != null) {
        rows.push(meter(theme, t("Tests"), ev.passed, ev.passed + ev.failed, width, percent));
        if (ev.skipped) rows.push(split(tint(theme, "pending", t("Tests skipped")), String(ev.skipped), width));
    }
    return rows;
}

/** One line per control, with the record that backs it. Test strength is a check, not a gate, and says so by its id. */
function qualityRows(s: Dashboard, theme: Theme, width: number) {
    const t = translator(s.language), d = s.data!, r = displayed(d)!, rows: string[] = [];
    for (const g of r.gates) {
        const name = g.kind && gateKinds[g.kind] ? t(gateKinds[g.kind]) : g.id;
        rows.push(split(badge(theme, toneOf(g.status), name + (["pass", "pending"].includes(g.status) ? "" : ` · ${label(s.language, g.status)}`)),
            clean(gateEvidence(d, g)), width));
        if (g.id === "gate.tests" && r.test_strength) rows.push(split(badge(theme, toneOf(r.test_strength.verdict),
            t("Test strength") + (r.test_strength.verdict === "pass" ? "" : ` · ${label(s.language, r.test_strength.verdict)}`)),
            clean(r.test_strength.evidence_id), width));
    }
    return rows;
}

const limit = 5;
/** What matters in each engineering mode, only from data that mode records. */
export function modeRows(s: Dashboard, theme: Theme, width: number, detail = false): string[] {
    const t = translator(s.language), d = s.data!, spec = d.spec, run = displayed(d);
    if (!spec || !run) return [];
    const rows: string[] = [];
    const line = (text: string) => detail ? text : fit(text, width);
    const some = <T>(items: T[], row: (item: T, i: number) => string[], name: Label) => {
        const shown = detail ? items : items.slice(0, limit);
        rows.push(heading(theme, t(name)), ...shown.flatMap(row));
        if (shown.length < items.length) rows.push(tint(theme, "info", `+${items.length - shown.length} ${t("more")}`));
    };
    const tests = testResult(d);
    if (spec.bugfix) {
        const { root_cause: cause, reproduction_holds: holds, reproduction_accepted: accepted, touches_root_cause } = spec.bugfix;
        rows.push(heading(theme, t("Root cause")), theme.bold(clean(cause.location)), ...(cause.explanation ? [line(clean(cause.explanation))] : []),
            split(badge(theme, holds || accepted ? "pass" : "pending", `${t("Reproduction")}${holds || accepted ? "" : ` · ${t("Not demonstrated yet")}`}`),
                clean(holds ?? accepted), width));
        if (!holds && accepted) rows.push(tint(theme, "info", t("Accepted by a person")));
        if (tests) rows.push(split(badge(theme, tests.result === "PASS" ? "pass" : "error", t("Regression test")), clean(tests.id), width));
        if (touches_root_cause === true) rows.push(badge(theme, "pass", t("Fix touches the declared file")));
        if (touches_root_cause === false && tests) rows.push(badge(theme, "pending", t("Outside the declared cause")));
        if (spec.bugfix.warning && detail) rows.push(clean(spec.bugfix.warning));
    } else if (spec.refactor) {
        const { baseline_passed: before, latest_passed: after, command_mismatch: mismatch } = spec.refactor;
        const tone: Tone = before == null || after == null || mismatch ? "pending" : after < before ? "error" : "pass";
        rows.push(heading(theme, t("Behavior preserved")),
            split(badge(theme, tone, t("Passing tests")), `${t("Baseline")} ${before ?? "—"} → ${t("Latest")} ${after ?? "—"}`, width));
        if (mismatch) rows.push(tint(theme, "pending", t("Different test commands. Counts cannot be compared.")));
        else if (tone === "error") rows.push(tint(theme, "error", t("Fewer passing tests than the baseline")));
    } else if (spec.findings?.length) {
        some(spec.findings, f => [line(`${tint(theme, ["critical", "high"].includes(f.severity) ? "error" : f.severity === "medium" ? "pending" : "info",
            label(s.language, f.severity).toUpperCase())}  ${clean([f.id, f.cwe, f.title].filter(Boolean).join(" · "))}`),
            ...(detail ? [f.cvss_v4_vector, f.recommendation].filter(Boolean).map(v => tint(theme, "info", "  " + clean(v))) : [])], "Findings");
    } else if (spec.deploy) {
        const { plan, who_deploys, never } = spec.deploy;
        const fact = (name: Label, value?: string) => value ? [line(`${tint(theme, "info", t(name))}  ${clean(value)}`)] : [];
        rows.push(heading(theme, t("Deployment plan")), ...fact("Platform", [plan.platform, plan.profile, plan.ci].filter(Boolean).join(" · ")),
            ...fact("Environments", plan.environments?.join(", ")), ...fact("Smoke check", plan.smoke_check), ...fact("Rollback", plan.rollback));
        if (detail) rows.push(...[who_deploys, never].filter(Boolean).map(clean));
    } else if (run.mode === "research") {
        const attached = d.evidence.filter(e => e.kind === "artifact");
        rows.push(heading(theme, t("Research question")), clean(spec.problem), split(t("Attachments"), String(attached.length), width),
            ...(detail ? attached : attached.slice(-limit)).map(e => line(badge(theme, "pass", `${e.id}  ${e.summary}`))));
    }
    if (rows.length || !spec.acceptance_criteria.length) return rows.filter(Boolean);
    some(spec.acceptance_criteria, (text, i) => {
        const id = `AC${i + 1}`, c = run.test_strength?.criteria?.find(c => c.id === id);
        return [line(`${badge(theme, c ? toneOf(c.status) : d.run ? "pending" : "info", id)}  ${description(id, text)}`)];
    }, "Acceptance criteria");
    if (spec.business_rules.length) rows.push(split(t("Business rules"), String(spec.business_rules.length), width));
    return rows;
}

function exploration(s: Dashboard, theme: Theme, width: number, detail: boolean) {
    const t = translator(s.language), d = s.data!, e = experiment(d), a = d.exploration ? d.next_action : null;
    const time = clock(s), closed = !!e?.ended_at, j = d.exploration_journal;
    const duration = closed ? minutes(time.elapsed) : time.expired ? t("Time expired")
        : Number.isFinite(time.remaining) ? Math.ceil(time.remaining / 60000) + "m" : clean(a?.remaining) || "—";
    const list = (tone: Tone, name: Label, items?: string[]) => items?.length
        ? [badge(theme, tone, `${t(name)} · ${items.length}`), ...(detail ? items : items.slice(0, 3)).map(x => tint(theme, "info", "  " + clean(x)))] : [];
    return layout(theme, width, [
        e ? [split(badge(theme, closed ? e.outcome === "validated" ? "pass" : e.outcome === "refuted" ? "error" : "pending"
            : time.warning ? "pending" : "running", closed ? clean(label(s.language, e.outcome)).toUpperCase() : t("Exploring")), clean(e.id), width), theme.bold(clean(e.hypothesis))] : undefined,
        e ? {
            left: w => [heading(theme, t("Prototype")),
                split(t("Time"), duration, w),
                ...(!closed && e.deadline ? [tint(theme, time.warning ? "pending" : "running", bar(time.fraction, 20))] : []),
                ...(time.warning && !time.expired ? [badge(theme, "pending", t("10 minutes or less"))] : []),
                ...(d.exploration_workspace ? [split(t("Workspace"), !d.exploration_workspace.available ? t("Unavailable")
                    : clean(d.exploration_workspace.branch) || clean(d.project.branch), w)] : []),
                ...journal(s, theme, w),
                badge(theme, e.code_changed || a?.unnoted_files?.length ? "pass" : "info",
                    t(e.code_changed || a?.unnoted_files?.length ? "Code changed" : "No code changes yet")),
                ...list("pending", "Changes without a note", a?.unnoted_files), ...list("pending", "Architecture warnings", a?.architecture),
                ...list("error", "Client-readable secrets", a?.client_secrets),
                ...(detail && e.workspace_path ? [clean(e.workspace_path)] : [])],
            right: w => [heading(theme, t("Testing strategy")), theme.bold(clean(label(s.language, e.testing)).toUpperCase()),
                ...list("info", "Observed test files", e.observed_test_files ?? a?.observed_test_files),
                ...(e.testing_warnings ?? a?.testing_warnings ?? []).map(code => badge(theme, "pending", label(s.language, code))), "", ...session(s, theme, w)],
        } : session(s, theme, Math.min(width, 64)),
        closed ? [heading(theme, t("conclusion")), clean(e?.conclusion) || "—",
            ...(j?.entries ?? []).filter(n => ["debt", "question"].includes(n.kind)).map(n =>
                badge(theme, "pending", clean(n.id + "  " + n.text)))] : undefined,
        tools(s, theme, width, detail),
        [heading(theme, t("Next action")), ...guidance(s, theme, detail)],
    ]);
}

export function overview(s: Dashboard, theme: Theme, width: number, detail: boolean) {
    const t = translator(s.language), d = s.data, r = displayed(d);
    if (!d || d.diagnostics.length && !r) return layout(theme, width, [guidance(s, theme)]);
    if (exploring(d)) return [...layout(theme, width, [studyRows(s, theme)]), ...exploration(s, theme, width, detail)];
    const closed = !d.run && !!r, verdict = verdictOf(d), kind = d.next_action?.kind ?? "";
    const next: Block = [heading(theme, t(kind === "done" ? "Next steps" : "Next action")), ...guidance(s, theme, detail)];
    if (!r) return layout(theme, width, [studyRows(s, theme), [badge(theme, "info", t("No active run"))], next, session(s, theme, Math.min(width, 64)), tools(s, theme, width)]);

    const facts = [label(s.language, r.mode).replace(/^./, c => c.toUpperCase()), r.risk && `${t("Risk")} ${label(s.language, r.risk)}`, r.harness].filter(Boolean).join(" · ");
    const name = theme.bold(clean(d.spec?.title || r.id || r.run_id));
    const state = closed ? badge(theme, toneOf(verdict ?? r.status), verdict ? verdictText(verdict) : label(s.language, r.status))
        : badge(theme, toneOf(kind), phases[kind] ? t(phases[kind]) : label(s.language, r.status));
    const active = !closed && progress(r).active;
    const extra = detail ? [clean(d.spec?.objective), tint(theme, "info", clean(r.id || r.run_id)), clean(d.session?.workspace_path)].filter(Boolean) : [];
    return layout(theme, width, [
        studyRows(s, theme),
        [split(closed ? `${state}  ${name}` : name, "", width), tint(theme, "info", clean(facts)), ...extra],
        {
            left: w => [heading(theme, t(closed ? "Engineering results" : "Engineering")), ...measures(s, theme, w, closed),
                ...(closed ? [] : ["", state, ...(active ? [clean(`${active.id} ${active.title ?? ""}`)] : [])])],
            right: w => closed ? [heading(theme, t("Quality")), ...qualityRows(s, theme, w)] : session(s, theme, w),
        },
        closed ? { left: w => session(s, theme, w, true), right: w => modeRows(s, theme, w, detail) } : modeRows(s, theme, width, detail),
        tools(s, theme, width, detail),
        next,
    ]);
}
