import { execFile } from "node:child_process";
import { existsSync, watch, lstatSync, readdirSync, type FSWatcher } from "node:fs";
import { homedir } from "node:os";
import { delimiter, dirname, isAbsolute, join } from "node:path";
import type { Label } from "./i18n.ts";
import { parseSnapshot, type Snapshot } from "./state.ts";

// Report executable candidates without invoking shell aliases or changing the user's PATH.
export function runtimePaths() {
    const dirs = [...new Set((process.env.PATH ?? "").split(delimiter).filter(p => isAbsolute(p)))];
    const locate = (name: string) => dirs.map(p => join(p, name)).filter(p => existsSync(p));
    const [rapid, ...others] = locate(process.platform === "win32" ? "rapid.exe" : "rapid");
    const pi = locate(process.platform === "win32" ? "pi.cmd" : "pi");
    return { rapid, pi: process.argv[1] || process.execPath, alternatives: [...others, ...pi.slice(1)] };
}

export function probeVersion(cwd: string, done: (version: string) => void) {
    execFile("rapid", ["--version"], { cwd, timeout: 5000, windowsHide: true }, (error, out) => {
        const version = /^Rapid OS ([\w.+-]+)/.exec(out)?.[1];
        if (!error && version) done(version);
    });
}

export function readStatus(cwd: string, signal: AbortSignal): Promise<Snapshot> {
    return new Promise((resolve, reject) => {
        execFile("rapid", ["status", "--json", "--full"], {
            cwd, signal, timeout: 15000, windowsHide: true, encoding: "utf8", maxBuffer: 4 * 1024 * 1024,
        }, (error, stdout) => {
            if (error) return reject(error);
            try { resolve(parseSnapshot(stdout)); } catch (e) { reject(e); }
        });
    });
}

/** What a person can do about a failed read. The message of the process itself is never shown. */
export function explain(error: unknown): Label {
    const e = error as { code?: unknown; killed?: boolean } | undefined;
    if (e?.code === "ENOENT") return "rapid was not found. Check PATH in this terminal.";
    if (e?.killed) return "rapid status took too long. Press R to retry.";
    if (e?.code === 2) return "This Rapid OS version lacks status --full. Update it.";
    return e?.code === undefined ? "Unexpected answer from rapid status. Run rapid doctor."
        : "rapid status failed. Run it in a terminal to see why.";
}

/** Pi opened below the project: Rapid OS only reads its own folder. `~/.rapid-os` is the user's, not a project. */
export function projectAbove(cwd: string) {
    for (let dir = dirname(cwd), last = cwd; dir !== last; last = dir, dir = dirname(dir)) {
        if (dir === homedir()) return;
        if (existsSync(join(dir, ".rapid-os", "config.json"))) return dir;
    }
}

// One in-flight request and one coalesced trailing request per Pi session.
export class Refresh {
    private timer?: ReturnType<typeof setTimeout>;
    private active?: AbortController;
    private pending = false;
    private closed = false;
    private read: (signal: AbortSignal) => Promise<Snapshot>;
    private publish: (data?: Snapshot, error?: unknown) => void;

    constructor(read: (signal: AbortSignal) => Promise<Snapshot>, publish: (data?: Snapshot, error?: unknown) => void) {
        this.read = read;
        this.publish = publish;
    }
    request(delay = 300) {
        if (this.closed) return;
        if (this.active) { this.pending = true; return; }
        clearTimeout(this.timer);
        this.timer = setTimeout(() => void this.run(), delay);
    }
    private async run() {
        if (this.closed) return;
        this.active = new AbortController();
        let result: Snapshot | undefined, failure: unknown;
        try { result = await this.read(this.active.signal); }
        catch (error) { failure = error; } // The last good snapshot stays, marked stale.
        this.active = undefined;
        if (this.closed) return;
        if (!this.pending) this.publish(result, failure);
        else {
            this.pending = false;
            this.request(0);
        }
    }
    cancel() {
        clearTimeout(this.timer);
        this.pending = false;
        this.active?.abort();
    }
    close() {
        this.closed = true;
        this.cancel();
    }
}

// Watch only the ledger, never the checkout recursively. Directory watches survive atomic renames.
// Windows also reports a new access time, so reading the ledger would refresh again: only size and write time count.
export class LedgerWatch {
    private handles = new Map<string, FSWatcher>();
    private marks = new Map<string, string>();

    private changed(path: string) {
        const stat = lstatSync(path, { throwIfNoEntry: false });
        const mark = stat ? `${stat.mtimeMs}:${stat.size}` : "";
        if (this.marks.get(path) === mark) return false;
        this.marks.set(path, mark);
        return true;
    }

    bind(cwd: string, run: string | undefined, change: () => void, error: () => void) {
        const root = join(cwd, ".rapid-os");
        const paths = new Map<string, RegExp>([[cwd, /^\.rapid-os$/i]]);
        const directory = (path: string) => lstatSync(path, { throwIfNoEntry: false })?.isDirectory();
        try {
            if (directory(root)) {
                paths.set(root, /^(?:.+\.json|explore|journal|runs|evidence|evals)$/i);
                if (directory(join(root, "journal"))) paths.set(join(root, "journal"), /^entries\.jsonl$/i);
                if (directory(join(root, "explore"))) paths.set(join(root, "explore"), /\.json$/i);
                if (run && /^[\w-][\w.-]*$/.test(run)) {
                    for (const [area, leaf] of [["runs", "states"], ["evidence", "records"], ["evals", "reports"]]) {
                        const base = join(root, area), dir = join(base, run), files = join(dir, leaf);
                        if (!directory(base)) continue;
                        if (!directory(dir)) paths.set(base, /^[\w.-]+$/);
                        else if (!directory(files)) paths.set(dir, /^(?:states|records|reports)$/);
                        else paths.set(files, /\.json$/i);
                    }
                }
            }
            for (const [path, handle] of this.handles) {
                if (!paths.has(path)) { handle.close(); this.handles.delete(path); }
            }
            for (const [path, pattern] of paths) {
                if (this.handles.has(path)) continue;
                for (const file of readdirSync(path)) if (pattern.test(file)) this.changed(join(path, file));
                const handle = watch(path, { persistent: false }, (_, file) => {
                    if (!file || (pattern.test(file) && this.changed(join(path, file)))) change();
                });
                handle.on("error", () => { handle.close(); this.handles.delete(path); error(); });
                this.handles.set(path, handle);
            }
            return true;
        } catch { this.close(); return false; }
    }
    close() {
        for (const handle of this.handles.values()) handle.close();
        this.handles.clear();
        this.marks.clear();
    }
}
