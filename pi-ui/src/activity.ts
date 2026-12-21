import { existsSync, readdirSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

function counter() {
    return { installed: false, detected: false, running: 0, ok: 0, failed: 0 };
}

function identify(name: string, args: Record<string, unknown> | undefined) {
    if (/^(?:mcp__codegraph__)?codegraph_\w+$/i.test(name)) return "CodeGraph MCP";
    if (["bash", "powershell"].includes(name) && typeof args?.command === "string" &&
        /(?:^|[;\n&|])\s*(?:&\s+)?codegraph(?:\.cmd|\.exe)?\s+(?:explore|query|impact|context|search|callers|callees)\b/i.test(args.command))
        return "CodeGraph CLI";
    if (name !== "read" || typeof args?.path !== "string") return;
    const skill = /(?:^|[\\/])skills[\\/](ponytail(?:-review|-audit|-gain|-help|-debt)?)[\\/]SKILL\.md$/i.exec(args.path);
    return skill?.[1].toLowerCase();
}

function prompts(dir: string) {
    try { return readdirSync(dir).filter(f => /^rapid-.+\.md$/.test(f)).map(f => f.slice(0, -3)); }
    catch { return []; }
}

export class Activity {
    items = new Map(["CodeGraph MCP", "CodeGraph CLI", "ponytail", "ponytail-review"].map(name => [name, counter()] as const));
    duplicates: string[] = [];
    localIndex = false;
    private pending = new Map<string, string>();

    inspect(pi: ExtensionAPI, cwd: string) {
        const commands = pi.getCommands();
        const home = homedir();
        const piHome = process.env.PI_CODING_AGENT_DIR || join(home, ".pi", "agent");
        const roots = [join(piHome, "skills"), join(home, ".agents", "skills"),
            join(cwd, ".pi", "skills"), join(cwd, ".agents", "skills")];
        this.duplicates = [];
        for (const name of ["ponytail", "ponytail-review", "ponytail-audit", "ponytail-help", "ponytail-gain", "ponytail-debt"]) {
            const copies = roots.filter(root => existsSync(join(root, name, "SKILL.md"))).length;
            if (copies > 1) this.duplicates.push(name);
            const item = this.items.get(name) ?? counter();
            item.installed = copies > 0;
            item.detected = commands.some(c => c.source === "skill" && c.name.replace(/^skill:/, "") === name);
            if (item.detected || this.items.has(name)) this.items.set(name, item);
        }
        this.localIndex = existsSync(join(cwd, ".codegraph", "codegraph.db"));
        this.items.get("CodeGraph MCP")!.detected = !!pi.getActiveTools?.().some(n => !!identify(n, undefined)) ||
            !!pi.getMcpServers?.().some(s => s.name === "codegraph");
        // Pi keeps one of two prompts with the same name and drops the other without telling the project.
        const own = prompts(join(cwd, ".pi", "prompts"));
        this.duplicates.push(...prompts(join(piHome, "prompts")).filter(n => own.includes(n)).map(n => "/" + n));
        return commands.filter(c => c.source === "prompt" && c.name.startsWith("rapid-")).map(c => c.name);
    }

    begin(id: string, name: string, args: Record<string, unknown>) {
        const item = identify(name, args);
        if (!item || this.pending.has(id)) return false;
        if (!this.items.has(item)) this.items.set(item, counter());
        this.items.get(item)!.running++;
        this.pending.set(id, item);
        return true;
    }

    end(id: string, failed: boolean) {
        const name = this.pending.get(id);
        if (!name) return false;
        this.pending.delete(id);
        const item = this.items.get(name)!;
        item.running--;
        item[failed ? "failed" : "ok"]++;
        return true;
    }
}
