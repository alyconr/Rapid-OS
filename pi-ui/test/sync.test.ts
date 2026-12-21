import test, { type TestContext } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, renameSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as wait } from "node:timers/promises";
import type { ExtensionAPI, ExtensionContext, SessionEntry } from "@earendil-works/pi-coding-agent";
import { Activity } from "../src/activity.ts";
import { start } from "../src/lifecycle.ts";
import { Observation } from "../src/observation.ts";
import { explain, LedgerWatch, projectAbove } from "../src/refresh.ts";
import { parseSnapshot, type Snapshot } from "../src/state.ts";
import { answer, snapshot } from "./support.ts";

function project(t: TestContext) {
    const cwd = realpathSync.native(mkdtempSync(join(tmpdir(), "rapid-ui-sync-")));
    t.after(() => rmSync(cwd, { recursive: true, force: true }));
    for (const dir of ["runs/r1/states", "evidence/r1/records", "evals", "journal"]) mkdirSync(join(cwd, ".rapid-os", dir), { recursive: true });
    writeFileSync(join(cwd, ".rapid-os", "config.json"), "{}");
    writeFileSync(join(cwd, ".rapid-os", "runs/r1/states/0001.json"), "{}");
    return cwd;
}
// Rapid writes a temporary file and renames it over the target.
function record(cwd: string, path: string) {
    const target = join(cwd, ".rapid-os", path);
    writeFileSync(target + ".tmp", "{}");
    renameSync(target + ".tmp", target);
}
async function until(check: () => boolean, ms = 5000) {
    for (const end = Date.now() + ms; !check() && Date.now() < end;) await wait(20);
    assert.ok(check());
}
const context = (cwd: string, entries: SessionEntry[] = [], notices: string[] = []) => ({
    cwd, isIdle: () => true, model: { id: "astra", provider: "p" },
    sessionManager: { getHeader: () => null, getEntries: () => entries, getSessionId: () => "s1" },
    getContextUsage: () => undefined,
    ui: { setWidget() {}, setStatus() {}, setHeader() {}, setFooter() {}, notify: (m: string) => notices.push(m) },
}) as unknown as ExtensionContext;

test("an approval or new evidence from another terminal is noticed, reading the ledger is not a change", async t => {
    const cwd = project(t), watch = new LedgerWatch();
    const ledger = join(cwd, ".rapid-os");
    const read = [ledger, join(ledger, "runs"), join(ledger, "evidence"), join(ledger, "config.json"), join(ledger, "runs/r1/states/0001.json")];
    for (const path of read) utimesSync(path, 1_700_000_000, 1_700_000_000);
    let changes = 0;
    t.after(() => watch.close());
    assert.equal(watch.bind(cwd, "r1", () => changes++, () => {}), true);
    // Windows reports the folders this setup created late, past 200 ms on a slow runner: wait for a quiet window.
    for (const end = Date.now() + 5000; Date.now() < end;) {
        changes = 0;
        await wait(300);
        if (!changes) break;
    }
    changes = 0;
    for (let i = 0; i < 20; i++) for (const dir of ["", "runs/r1/states", "evidence/r1/records"])
        for (const file of readdirSync(join(cwd, ".rapid-os", dir), { withFileTypes: true }))
            if (file.isFile()) readFileSync(join(cwd, ".rapid-os", dir, file.name));
    // Windows reports a read as a new access time, on a GitHub runner too: the same write time is no change.
    for (const path of read) utimesSync(path, 1_700_000_100, 1_700_000_000);
    await wait(400);
    assert.equal(changes, 0, "a refresh would trigger itself");
    for (const path of ["journal/entries.jsonl", "runs/r1/states/0002.json", "evidence/r1/records/E002.json", "session.json"]) {
        changes = 0;
        record(cwd, path);
        await until(() => changes > 0);
    }
    watch.close();
    await wait(100);
    changes = 0;
    record(cwd, "runs/r1/states/0003.json");
    await wait(200);
    assert.equal(changes, 0);
});

test("a burst of outside changes asks Rapid once and the panel shows the new state", async t => {
    const cwd = project(t);
    let data = snapshot("feature-approval"), reads = 0;
    data.run!.id = "r1";
    const ui = start(context(cwd), async () => { reads++; return data; });
    t.after(() => ui.close());
    await until(() => !ui.state.loading);
    assert.equal(ui.state.watching, true);
    await wait(500);
    const before = reads;
    data = snapshot("feature-finish");
    data.run!.id = "r1";
    for (let i = 2; i < 8; i++) record(cwd, `runs/r1/states/000${i}.json`);
    await until(() => ui.state.data?.next_action?.kind === "finish" && !ui.state.loading);
    await wait(700);
    assert.ok(reads - before <= 2, `${reads - before} reads`);
    const settled = reads;
    ui.mode("off");
    record(cwd, "runs/r1/states/0009.json");
    await wait(600);
    assert.equal(reads, settled, "off releases watchers and timers");
});

test("a failed read keeps the last state, says what to do and recovers", async t => {
    const cwd = project(t);
    let failure: unknown;
    const ui = start(context(cwd), async () => { if (failure) throw failure; return snapshot("feature-start"); });
    t.after(() => ui.close());
    await until(() => !ui.state.loading);
    for (const [error, problem] of [
        [Object.assign(Error(), { code: "ENOENT" }), /not found/], [Object.assign(Error(), { code: null, killed: true }), /too long/],
        [Object.assign(Error(), { code: 2 }), /lacks status --full/], [Object.assign(Error(), { code: 1 }), /status failed/],
    ] as const) {
        failure = error;
        ui.refresh(0);
        await until(() => ui.state.failed && problem.test(ui.state.problem ?? ""));
        assert.ok(ui.state.data);
    }
    failure = undefined;
    ui.refresh(0);
    await until(() => !ui.state.failed && !ui.state.loading);
    assert.equal(ui.state.problem, undefined);
    for (const text of ["{", "null", "Traceback (most recent call last)"]) {
        try { parseSnapshot(text); assert.fail(); } catch (e) { assert.match(explain(e), /Unexpected answer/); }
    }
});

test("a diagnostic JSON response keeps the previous title and timestamp until recovery", async t => {
    const cwd = project(t);
    let result = snapshot("feature-approval");
    const ui = start(context(cwd), async () => result);
    t.after(() => ui.close());
    await until(() => !ui.state.loading);
    const { data, updated } = ui.state;
    result = snapshot("no-run");
    result.diagnostics = [{ code: "RAPID1304", message: "Cannot read the active session." }];
    result.next_action = null;
    ui.refresh(0);
    await until(() => !ui.state.loading);
    assert.equal(ui.state.failed, true);
    assert.equal(ui.state.data?.spec?.title, data?.spec?.title);
    assert.equal(ui.state.updated, updated);
    result = snapshot("feature-finish");
    ui.refresh(0);
    await until(() => !ui.state.loading);
    assert.equal(ui.state.failed, false);
    assert.equal(ui.state.data, result);
});

test("Pi opened below the project points to its root, never to the user's own ~/.rapid-os", t => {
    const cwd = project(t), deep = join(cwd, "src", "app");
    mkdirSync(deep, { recursive: true });
    assert.equal(projectAbove(deep), cwd);
    assert.equal(projectAbove(join(homedir(), "a-folder")), undefined);
});

function observer(session = "s1", entries: SessionEntry[] = []) {
    const ctx = { sessionManager: { getSessionId: () => session } } as unknown as ExtensionContext;
    const add = (data: unknown) => { entries.push({ type: "custom", customType: "rapid-os:usage-v1", data } as unknown as SessionEntry); };
    return { entries, watch: new Observation(ctx, { appendEntry: (_: string, data?: unknown) => add(data) } as Pick<ExtensionAPI, "appendEntry">) };
}
const idle = () => snapshot("no-run"), active = () => snapshot("feature-start");
function ended(): Snapshot {
    const data = snapshot("feature-done");
    data.last_run!.id = data.last_run!.run_id = active().run!.id;
    return data;
}

test("a run seen from start to end is a complete measurement, by model and without the rest of the session", () => {
    const { entries, watch } = observer();
    watch.sync(idle());
    entries.push(answer("before", 500));
    watch.sync(active());
    entries.push(answer("astra", 100, 0, 0.1), answer("mini", 40));
    const running = watch.read(entries, active())!;
    assert.deepEqual([running.partial, running.usage.tokens], [false, 140]);
    watch.sync(ended());
    entries.push(answer("after", 900));
    const closed = watch.read(entries, ended())!;
    assert.deepEqual([closed.partial, closed.usage.tokens, [...closed.usage.models.keys()]], [false, 140, ["p/astra", "p/mini"]]);
    // Only ids and flags are stored in the session.
    const marks = entries.filter(e => e.type === "custom").map(e => e.data as object);
    assert.equal(marks.length, 2);
    for (const mark of marks) assert.deepEqual(Object.keys(mark).sort(), ["edge", "partial", "run", "session"]);
});

test("late activation, a pause, a reload or another session make it partial, and old runs stay unavailable", () => {
    const late = observer();
    late.watch.sync(active());
    late.entries.push(answer("astra", 10));
    assert.equal(late.watch.read(late.entries, active())!.partial, true);

    const paused = observer();
    paused.watch.sync(idle());
    paused.watch.sync(active());
    paused.entries.push(answer("astra", 10));
    paused.watch.sync(); // unreadable status, /rapid ui off or shutdown
    paused.entries.push(answer("astra", 1000));
    const reloaded = observer("s1", paused.entries);
    reloaded.watch.sync(active());
    paused.entries.push(answer("astra", 5));
    const seen = reloaded.watch.read(paused.entries, active())!;
    assert.deepEqual([seen.partial, seen.usage.tokens], [true, 15]);

    const other = observer("s2", paused.entries);
    assert.equal(other.watch.read(paused.entries, active()), undefined);
    assert.equal(observer().watch.read([answer("astra", 10)], ended()), undefined);
});

test("progressive alerts fire once per crossing, name the excess and never act", async t => {
    const cwd = project(t), notices: string[] = [], entries: SessionEntry[] = [];
    let percent: number | null = 20;
    const ctx = context(cwd, entries, notices) as any;
    ctx.getContextUsage = () => ({ percent, tokens: 1, contextWindow: 100 });
    const ui = start(ctx, async () => snapshot("feature-start"));
    t.after(() => ui.close());
    await until(() => !ui.state.loading);
    const after = (p: number | null) => { percent = p; notices.length = 0; ui.metrics(); return notices.slice(); };
    assert.equal(after(51).length, 1);
    assert.equal(after(60).length, 0);
    assert.match(after(76)[0], /≥ 75%/);
    assert.equal(after(null).length, 0);
    assert.equal(after(80).length, 0);
    assert.match(after(91)[0], /Context almost full\. Consider \/compact/);
    assert.equal(after(10).length, 0);
    assert.match(after(95)[0], /≥ 90%/);
    ui.state.threshold = 80;
    after(10);
    assert.equal(after(76).length, 0, "higher levels wait for the configured threshold");
    assert.match(after(82)[0], /≥ 80%/);
    ui.state.threshold = 0;
    assert.equal(after(99).length, 0);
    ui.state.budget = 1000;
    entries.push(answer("astra", 800));
    assert.match(after(10)[0], /Budget 80% · 800 \/ 1\.0K/);
    entries.push(answer("astra", 700));
    assert.match(after(10)[0], /Budget exhausted 100% · 1\.5K \/ 1\.0K · Excess 500/);
    assert.equal(after(10).length, 0);
});

test("duplicate skills and prompts are reported from disk and nothing is deleted", t => {
    const cwd = project(t), home = join(cwd, "pi-home"), old = process.env.PI_CODING_AGENT_DIR;
    process.env.PI_CODING_AGENT_DIR = home;
    t.after(() => { if (old === undefined) delete process.env.PI_CODING_AGENT_DIR; else process.env.PI_CODING_AGENT_DIR = old; });
    const files = [join(home, "skills/ponytail-audit/SKILL.md"), join(cwd, ".pi/skills/ponytail-audit/SKILL.md"),
        join(home, "prompts/rapid-next.md"), join(cwd, ".pi/prompts/rapid-next.md"), join(cwd, ".pi/prompts/rapid-feature.md")];
    for (const file of files) { mkdirSync(join(file, ".."), { recursive: true }); writeFileSync(file, "x"); }
    const pi = { getCommands: () => [{ name: "rapid-next", source: "prompt" }, { name: "skill:ponytail-audit", source: "skill" }] } as unknown as ExtensionAPI;
    const activity = new Activity();
    assert.deepEqual(activity.inspect(pi, cwd), ["rapid-next"]);
    assert.ok(activity.duplicates.includes("ponytail-audit") && activity.duplicates.includes("/rapid-next"));
    assert.ok(!activity.duplicates.includes("/rapid-feature"));
    assert.equal(activity.items.get("ponytail-audit")!.detected, true);
    for (const file of files) assert.equal(readFileSync(file, "utf8"), "x");
});

test("exploration markers exclude earlier and later usage, even over a finished feature", () => {
    const { entries, watch } = observer();
    const start = snapshot("explore-active"), end = ended();
    end.last_activity = "exploration";
    end.last_exploration = { ...start.exploration!, ended_at: "2026-12-19T13:00:00Z", outcome: "validated" };
    watch.sync(idle());
    entries.push(answer("before", 500));
    watch.sync(start);
    entries.push(answer("pi", 25));
    watch.sync(end);
    entries.push(answer("after", 300));
    assert.equal(watch.read(entries, end)?.usage.tokens, 25);
    assert.equal(watch.read(entries, end)?.partial, false);
    assert.equal(observer("fresh").watch.read(entries, end), undefined);
    const late = observer();
    late.watch.sync(start);
    assert.equal(late.watch.read(late.entries, start)?.partial, true);
});
