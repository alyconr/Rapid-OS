import { studyChoices, studyRows } from "../comprehend.ts";
import { VERSION, type Theme } from "@earendil-works/pi-coding-agent";
import { visibleWidth } from "@earendil-works/pi-tui";
import { gateKinds, label, steps, translator } from "../i18n.ts";
import { clock, experiment, current, displayed, sync, verdictOf, type Dashboard } from "../state.ts";
import { ascii, atLeast, badge, clean, heading, layout, split, tint } from "../theme.ts";
import { budgetTone, contextLevel, contextTone } from "../usage.ts";

const modes = ["feature", "bugfix", "refactor", "hardening", "research", "deploy", "explore"];

/** Slash commands that fit the state Rapid OS reported, limited to the prompts Pi really loaded. */
export function available(s: Dashboard) {
    if (!current(s) || s.parent) return [];
    const data = s.data!, action = data.next_action;
    const e = experiment(data);
    if (e) {
        const t = translator(s.language);
        return e.ended_at ? [...studyChoices(s), "/rapid evidence", "/rapid settings", "/new"] :
            [...(s.shortcuts?.includes("rapid-next") ? ["/rapid-next"] : []),
             ...["learning", "decision", "debt", "question"].map(k => t("Record a note") + " · " + label(s.language, k)),
             "/rapid evidence", "/rapid gates"];
    }
    const prompts = !data.project.initialized ? ["init"]
        : action?.kind === "author_spec" ? [...modes, "next", "status"]
        : action?.kind === "explore" ? (data.exploration ? ["next", "explore", "status"] : ["explore", "status"])
        : action?.kind === "await_human_approval" ? ["approve", "status"]
        : action?.kind === "blocked" ? (action.command ? ["next", "status"] : ["status"])
        : !action || action.kind === "done" ? ["status"] : ["next", "status"];
    const own = action?.kind === "done" && verdictOf(data) === "pass" ? ["/new"]
        : ["verify", "await_human_approval"].includes(action?.kind ?? "") ? ["/rapid gates", "/rapid evidence"] : [];
    return [...prompts.map(n => "rapid-" + n).filter(n => s.shortcuts?.includes(n)).map(n => "/" + n), ...studyChoices(s), ...own];
}

export function guidance(s: Dashboard, theme: Theme, detail = false): string[] {
    const t = translator(s.language), data = s.data, a = data?.next_action;
    if (!data) return s.failed ? [badge(theme, "error", t(s.problem ?? "No data"))] : [badge(theme, "updating", t("Loading"))];
    if (data.diagnostics.length) return data.diagnostics.map(d => badge(theme, "error", `${d.code}  ${d.message}`));
    if (s.failed) {
        const reason = s.diagnostic ? clean(`${s.diagnostic.code}  ${s.diagnostic.message}`) : t(s.problem ?? "No data");
        return [badge(theme, "error", `${t("Outdated")}. ${reason}`), t("Refresh before continuing") + " · R"];
    }
    if (s.loading) return [badge(theme, "updating", t("Updating"))];
    if (!data.project.initialized) return [badge(theme, "pending", t("No project")), ...(s.parent
        ? [t("Pi is open in a subfolder. Open it in the project root:"), theme.bold(clean(s.parent))]
        : [theme.bold("/rapid-init"), tint(theme, "info", "rapid init --agents pi")])];
    const e = experiment(data);
    if (e?.ended_at) return [theme.bold(t("Review journal and workspace before cleanup")),
        ...(detail ? ["rapid note list --session " + clean(e.id), "rapid explore clean --help"] : [])];
    const rows: string[] = [];
    const gate = (id: string) => {
        const kind = displayed(data)?.gates.find(g => g.id === id)?.kind;
        return kind && gateKinds[kind] ? t(gateKinds[kind]) : clean(id);
    };
    switch (a?.kind) {
        case undefined: rows.push(t("No pending actions")); break;
        case "done":
            rows.push(theme.bold(t(verdictOf(data) === "pass" ? "Review changes → Commit → /new"
                : "Review the verdict and evidence before continuing.")));
            break;
        case "await_human_approval":
            rows.push(badge(theme, "approval", `${t("Approval required")} · ${(a.gate_ids ?? data.awaiting_human).map(gate).join(", ")}`),
                tint(theme, "info", `${t("Approval is manual")}. ${t("Run in your own terminal")}:`));
            for (const item of a.commands ?? []) {
                if (!detail && /--reject/.test(item.display)) continue;
                rows.push("  " + theme.bold(clean(item.display)));
                if (detail && /--reject/.test(item.display)) rows.push(tint(theme, "info", "  " + clean(item.consequence)));
            }
            break;
        case "blocked":
            rows.push(badge(theme, "error", t("Blocked")), `${t("Cause")}: ${clean(a.instructions)}`);
            if (a.command) rows.push(`${t("Recovery")}: ${theme.bold(clean(a.command.join(" ")))}`);
            break;
        case "explore":
            rows.push(theme.bold(t(!data.exploration ? "Start an exploration"
                : clock(s).expired ? "Summarize and close the exploration"
                : e?.code_changed && data.exploration_journal?.total && !a.unnoted_files?.length
                    ? "Review the journal and decide the outcome" : "Build and record what you learn")));
            if (detail && e) rows.push(clean(e.hypothesis), t("Review outcomes") + " · /rapid gates",
                t("Decide in your terminal") + " · rapid explore end --help");
            break;
        default: {
            const step = steps[a!.kind];
            const task = displayed(data)?.tasks.find(k => k.id === a!.task_id);
            const about = task ? `${clean(task.id)} ${clean(task.title)}` : (a!.gate_ids ?? []).map(gate).join(", ");
            rows.push(theme.bold([step ? t(step) : label(s.language, a!.kind), about].filter(Boolean).join(" · ")));
            if (a!.kind === "verify") rows.push(tint(theme, "info", `${t("Review the tests and evidence")} · 3 ${t("Gates")} · 6 ${t("Evidence")}`));
            if (detail && !step) rows.push(clean(a!.instructions));
        }
    }
    // The closing note repeats the commit and /new advice above.
    rows.push(...(data.notes ?? []).filter(note => a?.kind !== "done" || !/\/rapid-next|\/new/.test(note)).map(clean));
    for (const item of data.person_actions) rows.push(`${t("Run in your own terminal")}: ${theme.bold(clean(item.command))}`, clean(item.why));
    return rows;
}

export function actions(s: Dashboard, theme: Theme, width: number) {
    const t = translator(s.language), choices = available(s);
    return layout(theme, width, [studyRows(s, theme), {
        left: () => [heading(theme, t("Next action")), ...guidance(s, theme, true)],
        right: () => [heading(theme, t("Prepare a shortcut")), ...(choices.length
            ? [...choices.map((c, i) => i ? "  " + c : tint(theme, "running", ascii ? "> " : "› ") + theme.bold(c)), "",
                tint(theme, "info", t("Only prepares a draft. You decide when to send it."))]
            : !current(s) ? [t("Actions return when the data is current.")]
            : [t("No Rapid shortcuts loaded"), t("Review your configuration with /trust and /reload.")])],
    }]);
}

const pretty = (name: string) => name.replace(/^ponytail/, "Ponytail").replace(/-(\w)/g, (_, c: string) => " " + c.toUpperCase());

/** Installed, detected, used and failed are different facts. Only Pi's own events count as use. */
export function tools(s: Dashboard, theme: Theme, width: number, verbose = false) {
    const t = translator(s.language), rows: string[] = [], chips: string[] = [];
    const unused: string[] = [];
    for (const [name, item] of s.activity?.items ?? []) {
        const skill = name.startsWith("ponytail");
        const used = item.running || item.ok || item.failed;
        const tone = item.running ? "running" : item.ok ? "pass" : item.failed ? "error" : item.detected ? "pending" : "info";
        const facts = used ? [item.running ? t("Running") : "",
            item.ok ? skill ? t("Skill loaded") : `${item.ok} ${t(item.ok === 1 ? "successful call" : "successful calls")}` : "",
            item.failed ? tint(theme, "error", `${t("Failed")} ${item.failed}`) : ""].filter(Boolean).join(" · ")
            : t(item.detected ? "Detected" : !skill ? "Not detected" : item.installed ? "Installed" : "Not installed");
        if (!used && item.detected && skill) unused.push(pretty(name));
        else if (used || item.detected) chips.push(badge(theme, tone, pretty(name)) + (used ? tint(theme, "info", "  " + facts) : ""));
        if (used || name !== "CodeGraph CLI") rows.push(split(badge(theme, tone, pretty(name)), facts, width));
    }
    if (!verbose) {
        if (unused.length) chips.push(tint(theme, "info", "+" + unused.length + " " + t("additional tools") + " · Enter"));
        const line = chips.join("    ");
        return chips.length ? [heading(theme, t("Tools")), ...(visibleWidth(line) <= width ? [line] : chips)] : [];
    }
    return [heading(theme, t("Tools")), tint(theme, "info", t("Activity since the panel started")),
        ...(s.activity?.localIndex ? [split("CodeGraph", t("Local index"), width)] : []), ...rows,
        tint(theme, "info", t("Loading a skill does not prove it was followed."))];
}

export function settings(s: Dashboard, theme: Theme, width: number) {
    const t = translator(s.language), off = t("Off");
    const level = contextLevel(s.context?.percent, s.threshold), ratio = s.budget ? s.usage.tokens / s.budget : 0;
    const state = sync(s);
    const duplicates = s.activity?.duplicates ?? [];
    return layout(theme, width, [{
        left: w => [heading(theme, t("Interface")), tint(theme, "info", t("Session only")),
            split(t("Mode"), t(s.mode === "full" ? "Full" : "Compact"), w),
            tint(theme, "info", "/rapid ui compact | full | off"), "",
            heading(theme, t("Alerts")),
            split(t("Context"), s.threshold ? tint(theme, contextTone(level), `${atLeast} ${s.threshold}%`) : off, w),
            split(t("Budget"), s.budget ? tint(theme, budgetTone(ratio), `${s.budget} tokens`) : off, w),
            tint(theme, "info", "/rapid context 50 | off"), tint(theme, "info", "/rapid budget 100000 | off"), "",
            heading(theme, t("Language")), split(s.language === "es" ? "Español" : "English", s.language.toUpperCase(), w),
            tint(theme, "info", `rapid config language ${s.language === "es" ? "en" : "es"} --project`)],
        right: w => [heading(theme, t("Diagnostics")),
            split("Rapid OS", clean(s.runtime?.version || s.data?.version) || "—", w), split("Pi", clean(VERSION), w),
            split(t("Shortcuts"), String(new Set(s.shortcuts).size), w),
            split(t("Last update"), s.updated ? new Date(s.updated).toLocaleTimeString(s.language) : "—", w),
            state === "live" ? badge(theme, "pass", t("Updated")) : state === "updating" ? badge(theme, "updating", t("Updating"))
                : badge(theme, "error", t(state === "stale" ? "Outdated" : "Error") +
                    (s.diagnostic ? " · " + clean(s.diagnostic.code) : s.problem ? ". " + t(s.problem) : "")),
            s.watching ? badge(theme, "pass", t("Watching local changes"))
                : badge(theme, "pending", t("Manual. Press R or use /rapid refresh")),
            ...(s.runtime ? ["", heading(theme, t("Runtime paths")), "Pi · " + clean(s.runtime.pi),
                "Rapid · " + clean(s.runtime.rapid || "—"),
                ...(s.runtime.alternatives.length ? [t("Other installations"), ...s.runtime.alternatives.map(clean)] : []),
                ...(s.failed ? [t("Change PATH and restart Pi")] : [])] : []),
            ...(experiment(s.data) ? ["", heading(theme, t("Prototype workspace")),
                clean(experiment(s.data)?.workspace_path || s.data?.project.name),
                clean(s.data?.exploration_workspace?.branch || s.data?.project.branch),
                ...(s.data?.exploration_workspace?.available === false ? [t("Unavailable")] : [])] : []),
            ...(duplicates.length ? ["", badge(theme, "pending", t("Duplicated between folders")), clean(duplicates.join(", ")),
                tint(theme, "info", t("Nothing was removed. Keep the copy you want."))] : []),
            "", ...tools(s, theme, w, true)],
    }]);
}
