import type { ExtensionAPI, ExtensionContext, SessionEntry } from "@earendil-works/pi-coding-agent";
import { displayed, experiment, experimentId, type Snapshot } from "./state.ts";
import { totals } from "./usage.ts";

const key = "rapid-os:usage-v1";
type Mark = { session: string; run: string; edge: "start" | "stop" | "pause"; partial: boolean };

// Custom entries are local Pi metadata. Never put a transcript, tool input or project path here.
export class Observation {
    private active?: string;
    private known = false;
    private session: string;
    private append: (mark: Mark) => void;
    private unavailable = false;

    constructor(ctx: ExtensionContext, pi: Pick<ExtensionAPI, "appendEntry">) {
        this.session = ctx.sessionManager.getSessionId();
        this.append = mark => pi.appendEntry(key, mark);
    }

    private mark(run: string, edge: Mark["edge"], partial: boolean) {
        try { this.append({ session: this.session, run, edge, partial }); }
        catch { this.unavailable = true; }
    }

    sync(snapshot?: Snapshot) {
        const valid = !!snapshot && snapshot.diagnostics.length === 0;
        const next = valid ? (snapshot.exploration ? experimentId(snapshot.exploration) : snapshot.run?.id) : undefined;
        if (this.active && this.active !== next) {
            const ended = valid && (snapshot.last_run?.run_id === this.active ||
                !!snapshot.last_exploration && experimentId(snapshot.last_exploration) === this.active);
            this.mark(this.active, ended ? "stop" : "pause", !ended);
        }
        if (next && next !== this.active) this.mark(next, "start", !this.known || !!this.active);
        this.active = next;
        this.known = valid;
    }

    read(entries: readonly SessionEntry[], snapshot?: Snapshot) {
        const run = displayed(snapshot);
        const e = experiment(snapshot);
        const runId = e ? experimentId(e) : run?.id ?? run?.run_id;
        if (!runId || this.unavailable) return;
        let start = -1, partial = false, seen = false;
        const observed: SessionEntry[] = [];
        for (const [i, e] of entries.entries()) {
            if (e.type !== "custom" || e.customType !== key) continue;
            const mark = e.data as Mark | undefined;
            if (!mark || mark.session !== this.session || mark.run !== runId) continue;
            partial ||= mark.partial;
            if (mark.edge === "start") {
                // After an unclean exit there is no safe end for the old interval.
                partial ||= seen;
                start = i + 1;
                seen = true;
            } else if (start >= 0) {
                for (let j = start; j < i; j++) observed.push(entries[j]);
                start = -1;
            }
        }
        if (start >= 0) {
            if (this.active !== runId) return;
            for (let j = start; j < entries.length; j++) observed.push(entries[j]);
        }
        if (seen) return { runId, partial, usage: totals(observed) };
    }
}
