import type { ExtensionAPI, ExtensionCommandContext } from "@earendil-works/pi-coding-agent";
import { label, translator } from "./i18n.ts";
import { start, type Session } from "./lifecycle.ts";
import { current, displayed, experiment, type Mode } from "./state.ts";
import { dashboard, pages, type Page } from "./views/dashboard.ts";

import { available } from "./views/actions.ts";

export async function command(pi: ExtensionAPI, ctx: ExtensionCommandContext, session: Session, args: string): Promise<void> {
    const s = session.state;
    const t = translator(s.language);
    const [name, value, extra] = args.trim().toLowerCase().split(/\s+/);
    const invalid = () => ctx.ui.notify(t("Invalid option") + " · /rapid settings", "warning");

    async function switchMode(mode: string) {
        if (mode !== "off" && mode !== "compact" && mode !== "full") return invalid();
        if (mode === s.mode) return;
        if (mode === "full" && !await ctx.ui.confirm(t("Continue?"),
            t("Full mode replaces the header and footer. Leaving it restores Pi defaults."))) return;
        session.mode(mode);
    }

    function limit(target: "context" | "budget", raw: string) {
        const n = raw === "off" ? 0 : /^\d+$/.test(raw) ? Number(raw) : NaN;
        if (!Number.isSafeInteger(n) || (target === "context" && n > 100)) return invalid();
        if (target === "context") s.threshold = n;
        else s.budget = n;
        session.update();
        const text = target === "context" ? t("Threshold") : t("Budget");
        ctx.ui.notify(`${text} · ${n ? n + (target === "context" ? "%" : " tokens") : t("Off")}`, "info");
    }

    if (extra) return invalid();
    if (name === "ui") return switchMode(value);
    if (s.mode === "off") return ctx.ui.notify("/rapid ui compact | full", "info");
    if (name === "budget" || name === "context") return limit(name, value);
    if (value) return invalid();
    if (name === "refresh") { session.refresh(0); return; }
    const first = pages.find(p => p.toLowerCase() === (name || "overview"));
    if (!first) return invalid();
    session.metrics(ctx);
    // With a live watch a recent answer still holds. Without one, ask again.
    if (first !== "Usage" && first !== "Settings" && !s.loading && Date.now() - (s.updated ?? 0) > (s.watching ? 60000 : 10000))
        session.refresh(0);
    s.shortcuts = s.activity?.inspect(pi, ctx.cwd);
    s.panel = true;
    let page: Page | undefined;
    try { page = await dashboard(ctx, s, first, () => session.refresh(0)); }
    finally { s.panel = false; session.update(); }
    if (!page) return;
    if (page === "Settings") {
        const setting = await ctx.ui.select(t("Settings"), [t("Mode"), t("Threshold"), t("Budget")]);
        if (!setting) return;
        if (setting === t("Mode")) {
            const modes: Mode[] = ["compact", "full", "off"];
            const choices = [t("Compact"), t("Full"), t("Off")];
            const chosen = await ctx.ui.select(t("Mode"), choices);
            if (chosen) await switchMode(modes[choices.indexOf(chosen)]);
        } else {
            const context = setting === t("Threshold");
            const answer = await ctx.ui.input(context ? t("Context % (0 = off)") : t("Token limit (0 = off)"));
            if (answer !== undefined) limit(context ? "context" : "budget", answer.trim());
        }
        return;
    }
    if (!current(s)) return ctx.ui.notify(t("Refresh before continuing"), "warning");
    const snapshot = s.data;
    const options = available(s);
    if (!options.length) return ctx.ui.notify(t("No Rapid shortcuts loaded"), "warning");
    const choice = await ctx.ui.select(t("Choose a shortcut"), options);
    if (!choice || !options.includes(choice) || !current(s)) return;
    if (choice.startsWith("/rapid ")) return command(pi, ctx, session, choice.slice(7));
    if (ctx.ui.getEditorText() && !await ctx.ui.confirm("Rapid OS", t("Replace the current draft?"))) return;
    if (!current(s) || snapshot !== s.data || !available(s).includes(choice)) return;
    // Only prepare a known prompt. The person sends it, never the extension.
    const note = ["learning", "decision", "debt", "question"].find(k =>
        choice === t("Record a note") + " · " + label(s.language, k));
    // Pin the displayed activity so a newer exploration cannot replace the
    // run being reviewed between drafting and sending. Never copy free text.
    const target = experiment(snapshot)?.id ?? displayed(snapshot)?.id ?? displayed(snapshot)?.run_id;
    const draft = choice.startsWith("/rapid-comprehend") && target && /^[a-z0-9_-]+$/i.test(target)
        ? choice + " " + target : choice;
    ctx.ui.setEditorText(note ? `${t("Record a note")} (rapid note ${note}) — ` : choice === "/new" ? choice : draft + " ");
    ctx.ui.notify(t("Press Enter to send"), "info");
}

export default function rapidUI(pi: ExtensionAPI) {
    let session: Session | undefined;
    pi.on("session_start", (_event, ctx) => {
        session?.close();
        session = ctx.mode === "tui" ? start(ctx, undefined, pi) : undefined;
    });
    pi.on("session_shutdown", () => { session?.close(); session = undefined; });
    pi.on("agent_start", () => session?.working(true));
    pi.on("message_end", (event, ctx) => {
        if (event.message.role === "assistant" || event.message.role === "toolResult") session?.metrics(ctx);
    });
    pi.on("model_select", (_event, ctx) => session?.metrics(ctx));
    pi.on("session_tree", (_event, ctx) => session?.metrics(ctx));
    pi.on("session_compact", (_event, ctx) => session?.metrics(ctx));
    pi.on("tool_execution_start", e => {
        if (session && session.state.mode !== "off" &&
            session.state.activity?.begin(e.toolCallId, e.toolName, e.args)) session.update();
    });
    pi.on("tool_execution_end", e => {
        if (session?.state.activity?.end(e.toolCallId, e.isError)) session.update();
    });
    pi.on("tool_result", event => {
        if ((event.toolName === "bash" || event.toolName === "powershell") &&
            typeof event.input.command === "string" && /\brapid(?:\.exe|\.py)?\s+(?:task|check|start|finish|config|setup|note|explore|attach|init|approve|abort|reject|waive)\b/i.test(event.input.command))
            session?.refresh();
    });
    pi.on("agent_settled", (_event, ctx) => {
        session?.working(false);
        session?.metrics(ctx);
        session?.refresh();
    });
    pi.registerCommand("rapid", {
        description: "Rapid OS · dashboard / panel",
        handler: async (args, ctx) => {
            if (ctx.mode === "tui" && session) await command(pi, ctx, session, args);
        },
    });
}
