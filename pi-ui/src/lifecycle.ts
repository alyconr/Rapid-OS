import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { studyFrom } from "./comprehend.ts";
import { Activity } from "./activity.ts";
import { Observation } from "./observation.ts";
import { footer } from "./components/footer.ts";
import { header } from "./components/header.ts";
import { widget } from "./components/progress.ts";
import { translator } from "./i18n.ts";
import { runtimePaths, probeVersion, explain, LedgerWatch, projectAbove, Refresh, readStatus } from "./refresh.ts";
import { clock, type Dashboard, type Mode } from "./state.ts";
import { atLeast, clean, count, output, tint, type Tone } from "./theme.ts";
import { Alerts, budgetTone, contextLevel, contextTone, totals } from "./usage.ts";

const id = "rapid-os-ui";

export function start(ctx: ExtensionContext, read = readStatus, pi?: ExtensionAPI) {
    const started = Date.parse(ctx.sessionManager.getHeader()?.timestamp ?? "") || Date.now();
    const state: Dashboard = {
        language: /^es(?:$|[-_.])/i.test(process.env.RAPID_LANG ?? "") ? "es" : "en",
        mode: "compact", loading: true, failed: false, started, now: Date.now(), busy: false,
        runtime: runtimePaths(), usage: totals([]), context: undefined, model: "", threshold: 50, budget: 0, activity: new Activity(),
    };
    const observe = pi && typeof ctx.sessionManager.getSessionId === "function" ? new Observation(ctx, pi) : undefined;
    const watch = new LedgerWatch();
    const alerts = new Alerts();
    let timer: ReturnType<typeof setInterval> | undefined;
    let warned = "", probed = false;
    let closed = false, ready = false;
    let ownsHeader = false, ownsFooter = false;
    let draw = () => {};

    const color = (tone: Tone, text: string) => ctx.ui.theme ? tint(ctx.ui.theme, tone, text) : text;
    const warn = (tone: Tone, text: string) => ctx.ui.notify(color(tone, output([`Rapid OS · ${text}`])[0]), "warning");

    function update() {
        if (closed || state.mode === "off") return;
        state.now = Date.now();
        const t = translator(state.language);
        const percent = state.context?.percent;
        if (ready) {
            const time = clock(state);
            const alert = state.data?.exploration && (time.expired || time.warning) ? state.data.exploration.id + ":" + time.expired : "";
            if (alert && alert !== warned && !state.failed) warn("pending", t(time.expired ? "Time expired" : "10 minutes or less"));
            warned = alert;
            // One notice per crossing. Nothing here stops the agent or compacts the conversation.
            const reached = alerts.context(percent, state.threshold);
            if (reached) warn(contextTone(reached), `${t("Context")} ${percent!.toFixed(1)}% ${atLeast} ${reached}% · ${
                reached >= 90 ? t("Context almost full") + ". " : ""}${t("Consider /compact")}`);
            const spent = alerts.budget(state.usage.tokens, state.budget);
            if (spent) warn(spent >= 100 ? "error" : "pending", `${spent >= 100 ? t("Budget exhausted") : t("Budget")} ${spent}% · ${
                count(state.usage.tokens)} / ${count(state.budget)}${state.usage.tokens > state.budget
                    ? ` · ${t("Excess")} ${count(state.usage.tokens - state.budget)}` : ""}`);
        }
        const level = contextLevel(percent, state.threshold), ratio = state.budget ? state.usage.tokens / state.budget : 0;
        const status = (level ? " · " + color(contextTone(level), `${t("Context")} ${percent!.toFixed(1)}%`) : "") +
            (ratio >= .8 ? " · " + color(budgetTone(ratio), `${t("Budget")} ${Math.min(100, Math.floor(100 * ratio))}%`) : "");
        ctx.ui.setStatus(id, state.mode === "compact" ? output([`Rapid · Σ ${count(state.usage.tokens)}${status}`])[0] : undefined);
        draw();
    }

    const queue = new Refresh(signal => read(ctx.cwd, signal), (data, error) => {
        if (closed || state.mode === "off") return;
        state.loading = false;
        // A well-formed response can still describe a broken ledger. Never advance
        // the timestamp or discard the last good run on such a response.
        state.diagnostic = data?.diagnostics[0];
        state.failed = !data || !!state.diagnostic;
        state.problem = data ? undefined : explain(error);
        if (!data && !probed && read === readStatus) {
            probed = true;
            probeVersion(ctx.cwd, version => {
                if (!closed && state.failed && state.runtime) { state.runtime.version = version; draw(); }
            });
        }
        if (data && state.runtime) state.runtime.version = data.version;
        ready = true;
        if (data && (!state.failed || !state.data || state.data.diagnostics.length)) {
            state.data = data;
            state.language = data.language;
            if (!state.failed) state.updated = Date.now();
            state.parent = data.project.initialized ? undefined : projectAbove(ctx.cwd);
        }
        schedule();
        observe?.sync(data);
        state.observed = observe?.read(ctx.sessionManager.getEntries(), state.data);
        state.watching = watch.bind(ctx.cwd, state.data?.run?.id, () => refresh(), () => {
            state.watching = false;
            draw();
        });
        update();
    });

    function refresh(delay = 300) {
        if (closed || state.mode === "off") return;
        state.loading = true;
        queue.request(delay);
        draw();
    }

    function metrics(context: ExtensionContext = ctx) {
        if (closed || state.mode === "off") return;
        // getEntries includes earlier branches, unlike the projected model context.
        const entries = context.sessionManager.getEntries();
        state.usage = totals(entries);
        state.study = studyFrom(context.sessionManager.getBranch?.() ?? entries);
        state.observed = observe?.read(entries, state.data);
        state.context = context.getContextUsage();
        const model = context.model;
        state.model = model && (model.provider !== "unknown" || model.id !== "unknown")
            ? clean(`${model.provider}/${model.id}`) : "";
        update();
    }

    function schedule() {
        const ticking = state.mode !== "off" && (state.busy || !!state.data?.exploration);
        if (!ticking) { clearInterval(timer); timer = undefined; }
        else if (!timer) timer = setInterval(update, 30000);
    }

    function working(busy: boolean) {
        state.busy = busy;
        schedule();
        update();
    }

    function releaseSlots() {
        // Pi calls dispose when another extension takes over one of these slots.
        if (ownsFooter) ctx.ui.setFooter(undefined);
        if (ownsHeader) ctx.ui.setHeader(undefined);
        ownsHeader = ownsFooter = false;
    }

    function mode(next: Mode) {
        if (state.mode === "full" && next !== "full") releaseSlots();
        state.mode = next;
        if (next === "off") {
            watch.close();
            queue.cancel();
            observe?.sync();
            state.activity = new Activity();
            schedule();
            ctx.ui.setWidget(id, undefined);
            ctx.ui.setStatus(id, undefined);
            draw = () => {};
            return;
        }
        ctx.ui.setWidget(id, (tui, theme) => {
            draw = () => tui.requestRender();
            return { invalidate() {}, render: width => state.panel ? [] : output(widget(state, theme, width)) };
        });
        if (next === "full") {
            ownsHeader = ownsFooter = true;
            ctx.ui.setHeader((_tui, theme) => ({
                dispose() { ownsHeader = false; },
                invalidate() {}, render: w => output(header(state, theme, w)),
            }));
            ctx.ui.setFooter((tui, theme, data) => {
                const unsubscribe = data.onBranchChange(() => tui.requestRender());
                return {
                    dispose() { ownsFooter = false; unsubscribe(); },
                    invalidate() {}, render: w => output(footer(state, theme, data, w)),
                };
            });
        }
        metrics();
        working(!ctx.isIdle());
        refresh(0);
    }

    mode("compact");
    return {
        state, mode, refresh, metrics, working, update,
        close() {
            closed = true;
            watch.close();
            observe?.sync();
            queue.close();
            clearInterval(timer);
            ctx.ui.setWidget(id, undefined);
            ctx.ui.setStatus(id, undefined);
            releaseSlots();
        },
    };
}
export type Session = ReturnType<typeof start>;
