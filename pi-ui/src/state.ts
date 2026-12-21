import type { Context, UsageTotals } from "./usage.ts";
import type { Label, Language } from "./i18n.ts";
import type { Activity } from "./activity.ts";

export type Mode = "off" | "compact" | "full";
export type Step = {
    id: string; title?: string; status: string; evidence_ids: string[]; kind?: string;
    last_evidence_result?: string | null; last_evidence_id?: string | null;
    description?: string; reason?: string; disposition?: string;
};
export type Run = {
    id?: string; run_id?: string; status: string; tasks: Step[]; gates: Step[];
    mode?: string; harness?: string; risk?: string; last_verdict?: string | null;
    test_strength?: { verdict: string; reason?: string; evidence_id?: string; accepted?: { reviewer?: string } | null;
        criteria?: { id: string; status: string; files: string[] }[]; warnings?: unknown[];
        weakened?: { path: string; kind: string; count: number }[]; uncovered_files?: string[] };
};
type Spec = {
    title: string; objective: string; acceptance_criteria: string[]; business_rules: string[];
    problem?: string;
    findings?: { id: string; title: string; severity: string; cwe?: string; cvss_v4_vector?: string;
        recommendation?: string }[];
    refactor?: { baseline_passed: number | null; latest_passed: number | null; command_mismatch: boolean };
    bugfix?: { root_cause: { location: string; explanation?: string }; reproduction_holds?: string | null;
        reproduction_accepted?: string | null; touches_root_cause?: boolean; warning?: string };
    deploy?: {
        plan: { profile?: string; platform?: string; ci?: string; environments?: string[]; rollback?: string; smoke_check?: string };
        who_deploys?: string; never?: string;
    };
};
export type Evidence = { id: string; kind: string; summary: string; result: string | null; task_ids?: string[];
    gate_ids?: string[]; passed?: number; failed?: number; skipped?: number };
export type Exploration = {
    id: string; hypothesis: string; testing?: string; code_changed?: boolean; workspace_path?: string;
    started_at?: string; ended_at?: string; deadline?: string; outcome?: string; conclusion?: string;
    observed_test_files?: string[]; testing_warnings?: string[];
};
type Journal = {
    session_id: string; total: number; counts: Record<string, number>; conclusion_id?: string | null;
    entries: { id: string; kind: string; author: string; text: string; created_at: string; files: string[] }[];
};
export type Snapshot = {
    schema_version: 1; version: string; language: Language;
    project: { name: string; initialized: boolean; archetype?: string; branch?: string | null };
    session: { workspace_path?: string } | null;
    run: Run | null; last_run: Run | null; spec: Spec | null;
    evidence: Evidence[];
    exploration: Exploration | null;
    last_exploration?: Exploration | null; last_activity?: "exploration" | "run" | null;
    exploration_journal?: Journal | null;
    exploration_workspace?: { branch: string; available: boolean } | null;
    next_action: {
        kind: string; task_id?: string; instructions?: string; gate_ids?: string[]; command?: string[] | null;
        commands?: { display: string; consequence: string }[];
        remaining?: string | null; testing_warnings?: string[]; expired?: boolean;
        unnoted_files?: string[]; architecture?: string[]; observed_test_files?: string[]; client_secrets?: string[];
    } | null;
    awaiting_human: string[]; person_actions: { command: string; why: string }[];
    notes?: string[]; outcome?: string | null;
    diagnostics: { code: string; message: string }[];
};

export type Dashboard = {
    study?: import("./comprehend.ts").Study;
    data?: Snapshot; language: Language; mode: Mode; failed: boolean; loading: boolean; problem?: Label;
    diagnostic?: Snapshot["diagnostics"][number];
    updated?: number; started: number; now: number; busy: boolean; parent?: string;
    usage: UsageTotals; context: Context; model: string; threshold: number; budget: number;
    runtime?: { pi: string; rapid: string; alternatives: string[]; version?: string };
    observed?: { runId: string; partial: boolean; usage: UsageTotals };
    activity?: Activity; shortcuts?: string[]; watching?: boolean; panel?: boolean;
};

const strings = (value: unknown) => Array.isArray(value) && value.every(x => typeof x === "string");
const records = (value: unknown) => Array.isArray(value) && value.every(x => x && typeof x === "object");

export function parseSnapshot(text: string): Snapshot {
    const s = JSON.parse(text) as Snapshot;
    const a = s?.next_action;
    if (s?.schema_version !== 1 || typeof s.version !== "string" ||
        !["en", "es"].includes(s.language) || typeof s.project?.name !== "string" ||
        typeof s.project.initialized !== "boolean" || !records(s.diagnostics) ||
        !records(s.person_actions) || !records(s.evidence) || !strings(s.awaiting_human) ||
        !strings(s.notes ?? []) ||
        s.evidence.some(e => typeof e.id !== "string" || typeof e.kind !== "string" ||
            !strings(e.gate_ids ?? []) || !strings(e.task_ids ?? []) ||
            [e.passed, e.failed, e.skipped].some(n => n !== undefined && (!Number.isSafeInteger(n) || n < 0))) ||
        (a !== null && (typeof a?.kind !== "string" || !records(a.commands ?? []) ||
            [a.command, a.gate_ids, a.testing_warnings, a.unnoted_files, a.architecture, a.observed_test_files,
                a.client_secrets].some(list => !strings(list ?? [])))) ||
        (s.exploration && typeof s.exploration.hypothesis !== "string"))
        throw new Error("Invalid rapid status --json --full");
    for (const e of [s.exploration, s.last_exploration]) {
        if (e && (typeof e.id !== "string" || typeof e.hypothesis !== "string" ||
            !strings(e.observed_test_files ?? []) || !strings(e.testing_warnings ?? []))) throw new Error("Invalid exploration");
    }
    const j = s.exploration_journal;
    if (j && (!records(j.entries) || !j.counts || j.session_id !== experiment(s)?.id ||
        !Number.isSafeInteger(j.total) || Object.values(j.counts).some(n => !Number.isSafeInteger(n) || n < 0) ||
        j.entries.some(n => !strings([n.id, n.kind, n.text, n.author, n.created_at]) || !strings(n.files))))
        throw new Error("Invalid journal");
    for (const run of [s.run, s.last_run]) {
        if (run === null) continue;
        const check = run?.test_strength;
        if (!Array.isArray(run?.tasks) || !Array.isArray(run?.gates) ||
            [...run.tasks, ...run.gates].some(t => typeof t?.id !== "string" || typeof t.status !== "string" ||
                !strings(t.evidence_ids)) ||
            (check && (typeof check.verdict !== "string" || !Array.isArray(check.warnings ?? []) ||
                !records(check.weakened ?? []) || !strings(check.uncovered_files ?? []) ||
                !records(check.criteria ?? []) || check.criteria?.some(c => typeof c.id !== "string" ||
                    typeof c.status !== "string" || !strings(c.files))))) throw new Error("Invalid run");
    }
    if (s.spec && (!strings(s.spec.acceptance_criteria) || !strings(s.spec.business_rules) ||
        !records(s.spec.findings ?? []) || (s.spec.bugfix && !s.spec.bugfix.root_cause) ||
        (s.spec.deploy && (!s.spec.deploy.plan || !strings(s.spec.deploy.plan.environments ?? [])))))
        throw new Error("Invalid spec");
    return s;
}

export function progress(r: Run) {
    const done = r.tasks.filter(t => t.status === "done" || t.status === "skipped").length;
    const active = r.tasks.find(t => t.status === "in_progress");
    return { done, total: r.tasks.length, active };
}

/** Only a complete, successful and settled read may enable an action. */
export function current(s: Dashboard) {
    return !!s.data && !s.failed && !s.loading && s.data.diagnostics.length === 0;
}

export type Sync = "live" | "updating" | "stale" | "error";
export function sync(s: Dashboard): Sync {
    if (s.data?.diagnostics.length) return "error";
    if (s.failed) return s.data ? "stale" : "error";
    return s.loading || !s.data ? "updating" : "live";
}

export const experiment = (d?: Snapshot) => d?.exploration ??
    (!d?.run && d?.last_activity === "exploration" ? d.last_exploration : undefined);
export const exploring = (data?: Snapshot) => !!experiment(data) || data?.next_action?.kind === "explore";
export const experimentId = (e: Exploration) => "explore:" + e.id + ":" + (e.started_at ?? "");
export function clock(s: Dashboard) {
    const e = experiment(s.data);
    const start = Date.parse(e?.started_at ?? ""), end = Date.parse(e?.ended_at ?? ""), limit = Date.parse(e?.deadline ?? "");
    const elapsed = (end || s.now) - start;
    const remaining = limit - s.now;
    return { elapsed, remaining, fraction: (limit > start ? elapsed / (limit - start) : 0),
        expired: !end && (remaining <= 0 || !!s.data?.next_action?.expired),
        warning: !end && remaining <= 600000 };
}

export function displayed(data?: Snapshot) {
    if (exploring(data)) return null;
    return data?.run ?? data?.last_run;
}
export function verdictOf(data?: Snapshot) {
    if (data?.run) return data.run.last_verdict;
    return data?.last_run?.last_verdict ?? (data?.next_action?.kind === "done" ? data.outcome : null);
}

export function testResult(data: Snapshot) {
    const gate = displayed(data)?.gates.find(g => g.id === "gate.tests");
    return data.evidence.findLast(e => e.kind === "test_result" &&
        (gate?.evidence_ids.includes(e.id) || e.gate_ids?.includes("gate.tests")));
}

// The evidence a person would open first: the run's own test record for tests, the latest for the rest.
export function gateEvidence(data: Snapshot, gate: Step) {
    return (gate.id === "gate.tests" && testResult(data)?.id) || gate.evidence_ids.at(-1) || gate.last_evidence_id || "";
}
