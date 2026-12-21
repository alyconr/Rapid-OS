import test from "node:test";
import assert from "node:assert/strict";
import { setTimeout as wait } from "node:timers/promises";
import { resolve } from "node:path";
import { tmpdir } from "node:os";
import { discoverAndLoadExtensions, type ExtensionAPI, type ExtensionCommandContext,
    type ExtensionContext, type SessionEntry, type Theme,
    type ReadonlyFooterDataProvider } from "@earendil-works/pi-coding-agent";
import { visibleWidth } from "@earendil-works/pi-tui";
import { Alerts, totals } from "../src/usage.ts";
import { current, parseSnapshot, type Dashboard, type Snapshot } from "../src/state.ts";
import { Refresh } from "../src/refresh.ts";
import { widget } from "../src/components/progress.ts";
import { footer } from "../src/components/footer.ts";
import { header } from "../src/components/header.ts";
import { start } from "../src/lifecycle.ts";
import { command } from "../src/index.ts";
import { pages, pageRows } from "../src/views/dashboard.ts";
import { clean } from "../src/theme.ts";

function usage(input: number) {
    return { input, output: 2, cacheRead: 3, cacheWrite: 4, cost: { total: 0.25 } };
}
const entries = [
    { type: "message", message: { role: "assistant", provider: "p", model: "router", responseModel: "actual", usage: usage(1) } },
    { type: "message", message: { role: "assistant", provider: "p", model: "second", usage: usage(2) } },
    { type: "usage", provider: "p", model: "actual", usage: usage(3) },
    { type: "message", message: { role: "toolResult", usage: usage(4) } },
    { type: "branch_summary", usage: usage(5) },
    { type: "compaction", usage: usage(6) },
    { type: "message", message: { role: "user" } },
] as unknown as SessionEntry[];

const sample: Snapshot = {
    schema_version: 1, version: "3.14.0", language: "es", project: { name: "demo", initialized: true },
    run: { id: "r1", status: "active", mode: "feature",
        tasks: [{ id: "T001", status: "in_progress", title: "Prueba · " + "広".repeat(90), evidence_ids: [] }],
        gates: [{ id: "gate.tests", status: "pending", last_evidence_result: "PASS", evidence_ids: ["E001"] }] },
    last_run: null, spec: null, session: {}, evidence: [], exploration: null, diagnostics: [],
    awaiting_human: [], person_actions: [], next_action: { kind: "implement_task", instructions: "Run" },
};
const theme = {
    appearance: "dark", fg: (_: string, s: string) => s, style: (s: string) => s, bold: (s: string) => s,
} as unknown as Theme;

test("Pi session usage includes cached input, actual routed models and non-message entries once", () => {
    const u = totals(entries);
    assert.equal(u.input, 63);
    assert.equal(u.tokens, 75);
    assert.equal(u.cost, 1.5);
    assert.deepEqual([...u.models].map(([name, v]) => [name, v.tokens]),
        [["p/actual", 22], ["p/second", 11], ["Tools/summaries", 42]]);
    assert.equal(totals([]).tokens, 0);
});

test("unknown usage does not rearm alerts, budget and context are independent", () => {
    const alerts = new Alerts();
    assert.deepEqual([49, 50, 60, null, 60, 20, 70].map(p => alerts.context(p, 50)),
        [0, 50, 0, 0, 0, 0, 50]);
    assert.equal(alerts.context(95, 0), 0);
    assert.deepEqual([0, 79, 80, 82, 100, 150].map(n => alerts.budget(n, 100)), [0, 0, 80, 0, 100, 0]);
});

test("bad JSON and old Rapid versions fail safely", () => {
    for (const text of ["{", "null", "{}", '{"session":null,"run":null}', JSON.stringify({ ...sample, run: {} }),
        JSON.stringify({ ...sample, evidence: [null] }), JSON.stringify({ ...sample, next_action: { kind: "test", commands: {} } })])
        assert.throws(() => parseSnapshot(text));
    assert.deepEqual(parseSnapshot(JSON.stringify(sample)), sample);
    assert.equal(clean("\x1b[31mX\x1b[0m\nY\u202e"), "X Y");
});

test("one query, one trailing update, stale answers discarded and shutdown aborts", async () => {
    const pending: ((s: Snapshot) => void)[] = [];
    const signals: AbortSignal[] = [];
    const seen: (Snapshot | undefined)[] = [];
    const worker = new Refresh(signal => new Promise(resolve => { signals.push(signal); pending.push(resolve); }),
        result => seen.push(result));
    worker.request(0);
    await wait(15);
    for (let i = 0; i < 20; i++) worker.request(0);
    assert.equal(pending.length, 1);
    pending[0](sample);
    await wait(15);
    assert.equal(pending.length, 2);
    assert.equal(seen.length, 0);
    pending[1](sample);
    await wait(1);
    assert.equal(seen.length, 1);
    worker.request(0);
    await wait(15);
    worker.close();
    assert.equal(signals[2].aborted, true);
    pending[2](sample);
    await wait(1);
    assert.equal(seen.length, 1);
});

test("compact and full layouts fit 60/80/120 columns, preserve statuses and show stale data", () => {
    const d: Dashboard = { data: sample, failed: false, loading: false, language: "es", mode: "compact",
        started: 0, now: 65000, busy: false, threshold: 50, budget: 100, model: "p/actual",
        usage: totals(entries), context: { tokens: null, percent: null, contextWindow: 1000 } };
    const provider: ReadonlyFooterDataProvider = {
        getGitBranch: () => "main", getExtensionStatuses: () => new Map([["ext","hello"]]),
        getAvailableProviderCount: () => 1, onBranchChange: () => () => {},
    };
    for (const width of [60, 80, 120]) {
        const lines = [...widget(d, theme, width), ...footer(d, theme, provider, width), ...header(d, theme, width)];
        assert.ok(lines.every(l => visibleWidth(l) <= width));
        assert.match(lines.join(" "), /hello/);
        assert.match(lines.join(" "), /Desconocido/);
        for (const page of pages) assert.ok(Array.isArray(pageRows(page, d, theme, width)));
    }
    assert.match(pageRows("Gates", d, theme, 80).join(" "), /○ pendiente.*Comprobación automática aprobada\. Falta formalizar el cierre/);
    d.failed = true;
    assert.equal(current(d), false);
    assert.match(widget(d, theme, 80)[0], /Desactualizado/);
});

test("Pi's own loader registers /rapid and headless sessions publish no UI", async () => {
    const base = resolve(tmpdir(), "rapid-ui-isolated-" + process.pid);
    const result = await discoverAndLoadExtensions([resolve("src")], base, base);
    assert.deepEqual(result.errors, []);
    assert.equal(result.extensions.length, 1);
    const ext = result.extensions[0];
    assert.ok(ext.commands.has("rapid"));
    for (const mode of ["rpc", "print", "json"]) {
        const ctx = { mode, hasUI: mode === "rpc" };
        for (const handler of ext.handlers.get("session_start") ?? []) await handler({ reason: "startup" }, ctx);
        for (const handler of ext.handlers.get("agent_settled") ?? []) await handler({}, ctx);
    }
});

test("UI starts compact, changes models, alerts once and restores built-ins", async () => {
    const notices: string[] = [], slots: boolean[] = [];
    let percent: number | null = 25;
    const ctx = {
        cwd: ".", isIdle: () => true, model: { id: "a", provider: "p" },
        sessionManager: { getHeader: () => null, getEntries: () => entries },
        getContextUsage: () => ({ percent, tokens: percent === null ? null : 200, contextWindow: 800 }),
        ui: { setWidget() {}, setStatus() {}, setHeader(f: unknown) { slots.push(!!f); },
            setFooter(f: unknown) { slots.push(!!f); }, notify(message: string) { notices.push(message); } },
    };
    let fail = false;
    const api = ctx as unknown as ExtensionContext;
    const ui = start(api, async () => { if (fail) throw Error(); return sample; });
    await wait(15);
    assert.equal(ui.state.language, "es");
    assert.deepEqual(slots, []);
    ctx.model.id = "small";
    percent = 65;
    ui.metrics();
    ui.metrics();
    assert.equal(ui.state.model, "p/small");
    assert.equal(notices.length, 1);
    assert.match(notices[0], /Contexto/);
    percent = null;
    ui.metrics();
    assert.equal(ui.state.context?.percent, null);
    ui.mode("full");
    assert.deepEqual(slots, [true, true]);
    fail = true;
    ui.mode("compact");
    await wait(15);
    assert.deepEqual(slots, [true, true, false, false]);
    assert.equal(ui.state.failed, true);
    assert.equal(ui.state.data, sample);
    ui.close();
});

test("English panel navigates, confirms drafts, offers only known prompts and respects new footer owners", async () => {
    const edits: string[] = [], notices: string[] = [];
    let confirm = false, footerCleared = false, headerCleared = false, unsubscribe = 0;
    let replaceFooter = () => {};
    let keys = ["\t", "q"];
    let rendered = "";
    const pi = { getCommands: () => [{ name: "rapid-next", source: "prompt" },
        { name: "rapid-approve", source: "extension" }, { name: "unrelated", source: "prompt" }] } as ExtensionAPI;
    const tui = { requestRender() {}, terminal: { rows: 22 } };
    const ctx = {
        cwd: ".", isIdle: () => true, sessionManager: { getHeader: () => null, getEntries: () => entries },
        getContextUsage: () => ({ percent: 53, tokens: 530, contextWindow: 1000 }),
        ui: {
            setWidget() {}, setStatus() {}, getEditorText: () => "draft", setEditorText: (v: string) => edits.push(v),
            confirm: async () => confirm, notify: (text: string) => notices.push(text),
            select: async (_title: string, items: string[]) => {
                assert.deepEqual(items, ["/rapid-next"]);
                return items[0];
            },
            setHeader(factory?: unknown) { headerCleared = !factory; },
            setFooter(factory?: Function) {
                if (!factory) { footerCleared = true; return; }
                replaceFooter = factory(tui, theme, { onBranchChange: () => () => unsubscribe++ }).dispose;
            },
            custom: (factory: Function) => new Promise(resolve => {
                const panel = factory(tui, theme, {}, resolve);
                for (const key of keys) {
                    for (const width of [60, 80, 120]) {
                        const lines: string[] = panel.render(width);
                        assert.ok(lines.every(l => visibleWidth(l) === width));
                        rendered += lines.join(" ");
                    }
                    panel.handleInput(key);
                }
            }),
        },
    } as unknown as ExtensionCommandContext;
    const session = start(ctx, async () => ({ ...sample, language: "en" }));
    try {
        await wait(15);
        const run = (args: string) => command(pi, ctx, session, args);
        await run("");
        assert.match(rendered, /Overview.*Tasks/);
        assert.match(notices[0], /Context 53.0%/);
        await run("context 75");
        await run("budget 90");
        assert.equal(session.state.threshold, 75);
        assert.ok(notices.some(n => n.includes("Budget 80%")));
        keys = ["\r"];
        await run("actions");
        assert.deepEqual(edits, []);
        await run("ui full");
        assert.equal(session.state.mode, "compact");
        confirm = true;
        await run("actions");
        assert.deepEqual(edits, ["/rapid-next "]);
        await run("ui full");
        replaceFooter();
        await run("ui off");
        assert.equal(unsubscribe, 1);
        assert.equal(footerCleared, false);
        assert.equal(headerCleared, true);
    } finally { session.close(); }
});
