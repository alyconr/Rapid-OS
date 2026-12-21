import test from "node:test";
import assert from "node:assert/strict";
import { stripVTControlCharacters } from "node:util";
import { visibleWidth } from "@earendil-works/pi-tui";
import { Activity } from "../src/activity.ts";
import { widget } from "../src/components/progress.ts";
import { available } from "../src/views/actions.ts";
import { frame, pages, type Page } from "../src/views/dashboard.ts";
import { bar } from "../src/theme.ts";
import type { Dashboard } from "../src/state.ts";
import { board, names, piTheme, plain, snapshot } from "./support.ts";

const text = (page: Page, s: Dashboard, width = 112, detail = false) =>
    frame(page, s, plain, width, 200, 0, detail).lines.join("\n");

test("every recorded state fits every width, language and theme in all eight views", () => {
    const themes = [piTheme("dark"), piTheme("light")];
    for (const name of names) for (const language of ["en", "es"] as const) {
        const s = board(snapshot(name, language));
        for (const theme of themes) for (const width of [60, 80, 100, 112, 120, 160]) {
            for (const page of pages) for (const detail of [false, true]) {
                const lines = frame(page, s, theme, width, 50, 0, detail).lines;
                assert.ok(lines.every(l => visibleWidth(l) === width), `${name} ${page} ${width}`);
                const raw = stripVTControlCharacters(lines.join("\n"));
                assert.doesNotMatch(raw, /undefined|NaN|\[object|\0/, `${name} ${page}`);
                assert.doesNotMatch(raw, /AC(\d) +(?:AC\1|\S+ +AC\1:)|T00(\d)  T00\2/, `${name} ${page} repeats an id`);
            }
        }
        for (const width of [60, 80, 100, 120, 200])
            assert.ok(widget(s, themes[0], width).every(l => visibleWidth(l) <= width), `${name} ${width}`);
    }
});

test("two columns start at 110 terminal columns and their divider meets both rules", () => {
    const s = board(snapshot("feature-verify"));
    assert.doesNotMatch(text("Overview", s, 109), /[┬┴┼]/);
    const lines = frame("Overview", s, plain, 110, 200, 0, false).lines;
    const top = lines.findIndex(l => l.includes("┬")), at = lines[top].indexOf("┬");
    assert.equal(lines[top + 1][at], "│");
    assert.equal(lines.find(l => l.includes("┴"))?.indexOf("┴"), at);
});

test("the closing view keeps results, quality, usage and one next step", () => {
    const s = board(snapshot("feature-done"));
    const view = text("Overview", s);
    for (const part of [/RUN COMPLETED/, /✓ PASS {2}Control de disponibilidad/, /Feature · Risk \w+ · pi/, /Tasks .*1\/1 +100%/, /Gates .*3\/3 +100%/,
        /Acceptance .*2\/2 +100%/, /Tests .*4\/4 +100%/, /✓ Baseline verification +E\d+/, /✓ Implementation tests +E\d+/,
        /✓ Test strength +E\d+/, /✓ Human approval +E\d+/, /10\.0K tokens +~\$0\.500 USD +37m/, /NEXT STEPS/]) assert.match(view, part);
    for (const page of ["Overview", "Actions"] as const) {
        const detail = text(page, s, 112, true);
        assert.equal(detail.match(/Commit/g)?.length, 1, page);
        assert.equal(detail.match(/\/new/g)?.length, page === "Actions" ? 2 : 1, page);
        assert.doesNotMatch(detail, /Before the next story/);
    }
    const quality = text("Quality", s);
    for (const part of [/✓ PASS/, /✓ AC1 {2}proved/, /✓ AC2 {2}proved/, /BUSINESS RULES/, /Las horas se comparan/]) assert.match(quality, part);
    // The same data that approval showed, now with a verdict.
    const waiting = text("Quality", board(snapshot("feature-approval")));
    assert.match(waiting, /✓ AC2 {2}proved/);
    assert.match(waiting, /No verdict yet/);
});

test("a passing check never looks like a closed gate and a person's gate says who decides", () => {
    const waiting = text("Gates", board(snapshot("feature-approval")));
    assert.match(waiting, /○ pending {2}Implementation tests/);
    assert.match(waiting, /Automatic check passed\. Formal close pending\. E\d+/);
    assert.match(waiting, /◈ Approval required {2}Human approval/);
    assert.match(waiting, /rapid approve gate\.final-verification/);
    const early = text("Gates", board(snapshot("feature-start")));
    assert.match(early, /○ pending {2}Human approval[^◈]*A person decides this one/);
    assert.doesNotMatch(early, /rapid approve/);
});

test("each mode shows its own data and no other mode's", () => {
    const own: Record<string, [string, RegExp[]]> = {
        "feature-done": ["ACCEPTANCE CRITERIA", [/✓ AC1/, /Business rules +1/]],
        "bugfix-done": ["ROOT CAUSE", [/pricer\.py · OrderPricer/, /✓ Reproduction +E\d+/, /✓ Regression test +E\d+/]],
        "refactor-blocked": ["BEHAVIOR PRESERVED", [/✗ Passing tests +Baseline 2 → Latest 1/, /Fewer passing tests/, /✗ Blocked/]],
        "hardening-approval": ["FINDINGS", [/MEDIUM {2}H001 · CWE-20/]],
        "research-done": ["RESEARCH QUESTION", [/Unknown trade-offs/, /Attachments +2/]],
        "deploy-start": ["DEPLOYMENT PLAN", [/Platform {2}gcp/, /staging, production/, /Rollback/]],
        "explore-active": ["PROTOTYPE", [/TESTING STRATEGY/, /TDD/, /● Exploring/]],
    };
    const titles = Object.values(own).map(([title]) => title);
    for (const [name, [title, parts]] of Object.entries(own)) {
        const view = text("Overview", board(snapshot(name)));
        for (const part of parts) assert.match(view, part, name);
        assert.deepEqual(titles.filter(t => view.includes(t)), [title], name);
    }
    assert.match(text("Overview", board(snapshot("hardening-approval")), 112, true), /CVSS:4\.0/);
    const active = board(snapshot("explore-active"));
    assert.match(text("Tasks", active), /EXPLORATION PROGRESS/);
    assert.match(text("Gates", active), /Explore has no engineering gates/);
});

test("evidence is grouped by category and folding keeps every id", () => {
    const data = snapshot("feature-done"), s = board(data);
    const folded = text("Evidence", s);
    for (const e of data.evidence) assert.match(folded, new RegExp(`\\b${e.id}\\b`));
    assert.ok(folded.indexOf("TEST RESULTS") < folded.indexOf("REVIEWS") && folded.indexOf("REVIEWS") < folded.indexOf("WORKSPACE"));
    assert.match(text("Evidence", s, 112, true), /Related to .*gate\.tests/);
});

test("actions follow the state Rapid reported and need a current read", () => {
    const shortcuts = ["init", "feature", "bugfix", "refactor", "hardening", "research", "deploy", "explore", "next", "status", "approve", "comprehend"].map(n => "rapid-" + n);
    const of = (name: string, extra: Partial<Dashboard> = {}) => available(board(snapshot(name), { shortcuts, ...extra }));
    assert.equal(of("uninitialized")[0], "/rapid-init");
    assert.deepEqual(of("no-run").slice(0, 7), ["feature", "bugfix", "refactor", "hardening", "research", "deploy", "explore"].map(n => "/rapid-" + n));
    assert.deepEqual(of("feature-start"), ["/rapid-next", "/rapid-status"]);
    assert.deepEqual(of("feature-verify"), ["/rapid-next", "/rapid-status", "/rapid gates", "/rapid evidence"]);
    assert.equal(of("feature-approval")[0], "/rapid-approve");
    assert.ok(!of("feature-approval").includes("/rapid-next"));
    assert.deepEqual(of("refactor-blocked"), ["/rapid-status"]);
    assert.deepEqual(of("hardening-rejected"), ["/rapid-next", "/rapid-status"]);
    assert.deepEqual(of("feature-done"), ["/rapid-status", "/rapid-comprehend", "/rapid-comprehend interview", "/new"]);
    assert.ok(of("feature-approval").includes("/rapid-comprehend interview"));
    assert.deepEqual(of("feature-done", { shortcuts: ["rapid-status"] }), ["/rapid-status", "/new"]);
    assert.equal(of("cancelled")[0], "/rapid-feature");
    assert.equal(of("explore-idle")[0], "/rapid-explore");
    for (const extra of [{ loading: true }, { failed: true }]) assert.deepEqual(of("feature-start", extra), []);
    const broken = snapshot("feature-start");
    broken.diagnostics = [{ code: "RAPID1304", message: "Cannot read" }];
    assert.deepEqual(available(board(broken, { shortcuts })), []);
    assert.deepEqual(of("feature-start", { shortcuts: [] }), []);
    assert.match(text("Actions", board(snapshot("hardening-rejected"))), /Cause: .*validation is[\s│]+incomplete[^]*Recovery: rapid abort|Recovery: rapid abort/);
});

test("updating, outdated and failed are different and keep the last valid state", () => {
    const data = snapshot("feature-start");
    const updating = text("Overview", board(data, { loading: true }));
    assert.match(updating, /↻ Updating/);
    assert.match(updating, /Control de disponibilidad/);
    const stale = board(data, { failed: true, problem: "rapid was not found. Check PATH in this terminal." });
    assert.match(text("Overview", stale), /✗ Outdated\. rapid was not found/);
    assert.match(text("Overview", stale), /Control de disponibilidad/);
    assert.match(widget(stale, plain, 100)[0], /Control de disponibilidad.*✗ Outdated 1m/);
    assert.match(text("Actions", stale), /Actions return when the data is current/);
    assert.match(widget(board(undefined, { failed: true, problem: "rapid was not found. Check PATH in this terminal." }), plain, 100)[0], /✗ rapid was not found/);
    const broken = snapshot("feature-start");
    broken.diagnostics = [{ code: "RAPID1304", message: "Cannot read the active session." }];
    assert.match(text("Overview", board(broken)), /✗ Error[^]*✗ RAPID1304/);
});

test("an old approval cannot instruct the person to approve or reject", () => {
    for (const status of [{ loading: true }, { failed: true }]) {
        const s = board(snapshot("feature-approval"), status);
        for (const page of ["Overview", "Gates", "Actions"] as const) {
            assert.doesNotMatch(text(page, s), /rapid approve|Run in your own terminal/);
        }
        assert.deepEqual(available(s), []);
    }
});

test("unverified, cancelled and missing data are never drawn as success", () => {
    const data = snapshot("feature-done");
    data.outcome = "unverified";
    data.last_run!.last_verdict = "unverified";
    const view = text("Overview", board(data));
    assert.match(view, /○ UNVERIFIED/);
    assert.match(view, /Review the verdict and evidence/);
    assert.doesNotMatch(view, /Commit/);
    data.next_action!.kind = "author_spec";
    data.outcome = null;
    assert.match(text("Overview", board(data)), /○ UNVERIFIED/);
    data.last_run!.last_verdict = null;
    assert.doesNotMatch(text("Overview", board(data)), /✓ (finished|PASS)/);
    const cancelled = text("Overview", board(snapshot("cancelled")));
    assert.match(cancelled, /LAST RUN/);
    assert.match(cancelled, /· cancelled {2}Control de disponibilidad/);
    assert.match(cancelled, /Feature · Risk/);
    assert.doesNotMatch(cancelled, /✓ PASS/);
    assert.equal(bar(0.999, 10), "█████████░");
    assert.equal(bar(0.001, 10), "█░░░░░░░░░");
    assert.equal(bar(1, 10), "██████████");
    const above = snapshot("uninitialized");
    assert.match(text("Overview", board(above)), /\/rapid-init/);
    const nested = text("Overview", board(above, { parent: "C:/work/reservas" }));
    assert.match(nested, /Open it in the project root:[^]*C:\/work\/reservas/);
    assert.doesNotMatch(nested, /\/rapid-init/);
    assert.deepEqual(available(board(above, { parent: "C:/work/reservas", shortcuts: ["rapid-init"] })), []);
});

test("usage separates session, run and context, and says when a run was only partly observed", () => {
    const data = snapshot("feature-done"), runId = data.last_run!.id!, s = board(data);
    assert.match(text("Usage", s), /LAST RUN[^]*Unavailable/);
    s.observed = { runId, partial: true, usage: s.usage };
    assert.match(text("Usage", s), /○ Partial measurement/);
    s.observed.partial = false;
    const full = text("Usage", s);
    for (const part of [/10,000 tokens/, /✓ Complete measurement/, /CACHE EFFICIENCY/, /90\.0%/, /28,159 \/ 272,000 +Threshold 50%/]) assert.match(full, part);
    s.observed.runId = "another-run";
    assert.match(text("Usage", s), /Unavailable/);
    Object.assign(s, { budget: 8000, context: { tokens: 250000, percent: 92, contextWindow: 272000 } });
    const high = text("Usage", s);
    for (const part of [/Excess 2,000/, /✗ Budget exhausted/, /✗ Context almost full/]) assert.match(high, part);
    s.usage = { ...s.usage, cost: 0 };
    assert.match(text("Usage", s), /No price reported/);
});

test("tools say installed, detected, used or failed, and never claim a skill was followed", () => {
    const activity = new Activity(), s = board(snapshot("feature-start"), { activity });
    assert.doesNotMatch(text("Overview", s), /TOOLS/);
    activity.localIndex = true;
    assert.match(text("Settings", s), /CodeGraph +Local index[^]*CodeGraph MCP +Not detected/);
    activity.items.get("ponytail")!.detected = true;
    activity.items.get("ponytail-review")!.installed = true;
    for (let i = 0; i < 3; i++) { activity.begin("c" + i, "mcp__codegraph__codegraph_explore", {}); activity.end("c" + i, false); }
    activity.begin("f", "bash", { command: "codegraph explore x" });
    activity.end("f", true);
    assert.match(text("Overview", s), /✓ CodeGraph MCP {2}3 successful calls +✗ CodeGraph CLI {2}Failed 1 +\+\d+ additional tools/);
    const settings = text("Settings", s);
    for (const part of [/○ Ponytail +Detected/, /· Ponytail Review +Installed/, /Loading a skill does not prove/]) assert.match(settings, part);
    activity.begin("s", "read", { path: "C:\\Users\\x\\.pi\\agent\\skills\\ponytail\\SKILL.md" });
    assert.match(text("Overview", s), /● Ponytail {2}Running/);
    activity.end("s", false);
    assert.match(text("Overview", s), /✓ Ponytail {2}Skill loaded/);
    activity.duplicates = ["ponytail"];
    assert.match(text("Settings", s), /Duplicated between folders[^]*ponytail[^]*Nothing was removed/);
});

test("Pi's dark and light themes give each state its own colour", () => {
    const s = board(snapshot("feature-verify"));
    const seen = ["dark", "light"].map(name => widget(s, piTheme(name as "dark"), 100).join(""));
    assert.notEqual(seen[0], seen[1]);
    assert.equal(stripVTControlCharacters(seen[0]), stripVTControlCharacters(seen[1]));
});

test("display strength counts without changing a historical verdict", () => {
    const data = snapshot("feature-done");
    const reason = "The 1 test files of the run fail without the implementation and cover the 1 acceptance criteria.";
    data.last_run!.test_strength = { verdict: "pass", reason };
    const s = board(data);
    assert.match(text("Quality", s, 160), /1 test file fails without the implementation/);
    s.language = "es";
    assert.match(text("Quality", s, 160), /1 archivo de pruebas falla sin la implementación/);
    assert.equal(data.last_run!.test_strength.reason, reason);
});

test("a closed exploration owns every page until superseded", () => {
    const data = snapshot("feature-done"), s = board(data);
    data.last_activity = "exploration";
    data.last_exploration = { id: "E001", hypothesis: "Waitlist", ended_at: "2026-12-19T12:01:00Z",
        started_at: "2026-12-19T12:00:00Z", outcome: "validated", conclusion: "Luis was notified" };
    data.exploration_journal = { session_id: "E001", total: 1, counts: { conclusion: 1 }, conclusion_id: "N009",
        entries: [{ id: "N009", kind: "learning", author: "person", text: "Luis was notified", created_at: "12:01", files: [] }] };
    for (const page of pages) {
        const result = text(page, s);
        assert.match(result, /EXPLORE COMPLETED/);
        assert.doesNotMatch(result, /Control de disponibilidad|E005|Implementation tests/);
    }
    assert.match(text("Overview", s), /VALIDATED[^]*Luis was notified/);
    const entry = data.exploration_journal.entries[0];
    entry.text = "Hypothesis validated: Waitlist Conclusion: Luis was notified";
    assert.match(text("Evidence", s, 80), /N009 +conclusion +Luis was notified/);
    assert.match(text("Evidence", s, 112, true), /Hypothesis validated: Waitlist/);
    const spanish = board(data, { language: "es" });
    assert.match(text("Evidence", spanish, 80), /N009 +conclusión +Luis was notified/);
    assert.doesNotMatch(text("Evidence", spanish, 80), /Hypothesis validated/);
    assert.match(text("Usage", s), /LAST EXPLORATION E001/);
    assert.match(text("Usage", board(undefined, { failed: true })), /Activity unavailable/);
});
