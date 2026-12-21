// Integration test. Run separately with this checkout's Rapid CLI on PATH.
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { setTimeout as wait } from "node:timers/promises";
import { discoverAndLoadExtensions, type ExtensionCommandContext } from "@earendil-works/pi-coding-agent";
import { readStatus } from "../src/refresh.ts";

test("Pi discovers the installed bundle and renders the real CLI snapshot in both languages", async t => {
    const base = mkdtempSync(join(tmpdir(), "rapid-pi-test-")), cwd = join(base, "project");
    mkdirSync(cwd);
    t.after(() => {
        if (resolve(base).startsWith(resolve(tmpdir(), "rapid-pi-test-"))) rmSync(base, { recursive: true, force: true });
    });
    const rapid = (...args: string[]) => execFileSync("rapid", args, { cwd, encoding: "utf8" });
    const git = (...args: string[]) => execFileSync("git", ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "-c", "commit.gpgsign=false", ...args], { cwd, encoding: "utf8", stdio: "pipe" });
    delete process.env.RAPID_LANG;
    rapid("pi", "ui", "install");
    const { extensions, errors } = await discoverAndLoadExtensions([], cwd, join(cwd, "empty-agent"));
    assert.deepEqual(errors, []);
    assert.equal(extensions.length, 1);
    const ext = extensions[0];
    const command = ext.commands.get("rapid");
    assert.ok(command);
    const theme = { fg: (_: string, text: string) => text, style: (text: string) => text };
    let render: (width: number) => string[] = () => [];
    const ctx = {
        mode: "tui", cwd, isIdle: () => true,
        sessionManager: { getHeader: () => null, getEntries: () => [] },
        getContextUsage: () => undefined,
        ui: {
            setWidget(_id: string, factory?: Function) {
                if (factory) render = factory({ requestRender() {} }, theme).render;
            },
            setStatus() {},
        },
    } as unknown as ExtensionCommandContext;
    const checkWidget = async (expected: RegExp) => {
        // An external write can queue a second read behind one already in progress (15s each).
        const deadline = Date.now() + 35000;
        while (!expected.test(render(100).join(" ")) && Date.now() < deadline) await wait(100);
        assert.match(render(100).join(" "), expected);
    };
    try {
        process.env.RAPID_LANG = "en";
        for (const fn of ext.handlers.get("session_start") ?? []) await fn({ reason: "startup" }, ctx);
        await checkWidget(/No project/);
        delete process.env.RAPID_LANG;
        rapid("init", "--yes", "--skip-docs");
        rapid("config", "language", "es", "--project");
        const snapshot = await readStatus(cwd, new AbortController().signal);
        assert.equal(snapshot.language, "es");
        assert.equal(snapshot.project.initialized, true);
        assert.deepEqual(snapshot.diagnostics, []);
        await command.handler("refresh", ctx);
        await checkWidget(/Sin ejecución activa/);
        // From here nobody refreshes: another terminal works on the project and the panel notices.
        git("init", "-q");
        git("add", "-A");
        git("commit", "-q", "-m", "Start");
        rapid("explore", "start", "Redis reduce la latencia");
        await checkWidget(/EXPLORE +Redis reduce la latencia/);
        rapid("explore", "end", "--outcome", "open");
        await checkWidget(/EXPLORE .*SIN RESOLVER/);
        rapid("config", "language", "en", "--project");
        await checkWidget(/EXPLORE .*OPEN/);
    } finally {
        for (const fn of ext.handlers.get("session_shutdown") ?? []) await fn({}, ctx);
    }
    rapid("pi", "ui", "remove");
});

test("a real Pi shortcut recovers an interrupted interview without continuing an engineering task", async t => {
    const cwd = mkdtempSync(join(tmpdir(), "rapid-pi-study-"));
    t.after(() => rmSync(cwd, { recursive: true, force: true }));
    const agentDir = join(cwd, "empty-agent");
    const rapid = (...args: string[]) => execFileSync("rapid", args, {
        cwd, encoding: "utf8", env: { ...process.env, RAPID_LANG: "en" },
    });
    rapid("shortcuts", "install", "--harness", "pi", "--hooks", "--only", "rapid-comprehend");
    const prompts = await import(new URL("../node_modules/@earendil-works/pi-coding-agent/dist/core/prompt-templates.js",
        import.meta.url).href);
    const { templates } = prompts.loadPromptTemplates({ cwd, agentDir, promptPaths: [join(cwd, ".pi", "prompts")], includeDefaults: false });
    const prompt = prompts.expandPromptTemplate("/rapid-comprehend entrevista commit 0713357", templates);
    assert.match(prompt, /rapid-comprehend:v1/);
    assert.match(prompt, /Rapid Comprehend · entrevista commit 0713357/);
    const { extensions, errors } = await discoverAndLoadExtensions([], cwd, agentDir);
    assert.deepEqual(errors, []);
    const hooks = extensions[0].handlers;
    const start = hooks.get("before_agent_start")![0];
    const settle = hooks.get("agent_settled")![0];
    const tool = hooks.get("tool_call")![0] as (...args: unknown[]) => Promise<{block: boolean} | undefined>;
    const branch = [{ message: { role: "user", content: [{ type: "text", text: prompt }] } },
        { message: { role: "assistant", content: [], stopReason: "error" } }];
    const context = { cwd, sessionManager: { getBranch: () => branch, getSessionId: () => "review" } };
    assert.equal(await start({ prompt }, context), undefined);
    assert.equal((await tool({ toolName: "bash", input: { command: "rapid finish" } }, context))?.block, true);
    assert.equal(await tool({ toolName: "bash", input: { command: "rapid note list --session E001 --json" } }, context), undefined);
    assert.equal((await tool({ toolName: "edit", input: { path: "booking.py" } }, context))?.block, true);
    await settle({}, context);
    const retry = await start({ prompt: "continúa" }, context) as {message: {display: boolean; content: string}};
    assert.equal(retry.message.display, false);
    assert.match(retry.message.content, /Interview.*0713357/);
    await settle({}, context);
    branch.push({ message: { role: "assistant", content: [{ type: "text", text: "Question?\nComprehend · 1/4" }] } });
    assert.equal(await start({ prompt: "I would compare the slot first" }, context), undefined);
    assert.equal((await tool({ toolName: "edit", input: { path: "booking.py" } }, context))?.block, true);
    assert.equal((await tool({ toolName: "write", input: { path: ".rapid-os/context.md" } }, context))?.block, true);
    await settle({}, context);
    assert.equal(await start({ prompt: "/rapid-next" }, context), undefined);
    assert.equal(await tool({ toolName: "edit", input: { path: "booking.py" } }, context), undefined);
    branch.push({ message: { role: "assistant", content: [{ type: "text", text: "Comprehend · end" }] } });
    assert.equal(await start({ prompt: "continue" }, context), undefined);
    assert.equal(await start({ prompt: "ordinary engineering request" }, context), undefined);
    assert.equal(await tool({ toolName: "edit", input: { path: "booking.py" } }, context), undefined);
});
