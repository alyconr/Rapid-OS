import type { Theme } from "@earendil-works/pi-coding-agent";
import { gateKinds, label, translator } from "../i18n.ts";
import { displayed, exploring, gateEvidence, type Dashboard, type Step } from "../state.ts";
import { badge, clean, heading, layout, meter, split, tint, toneOf, type Block } from "../theme.ts";
import { guidance } from "./actions.ts";

const human = ["peer_review", "security_review", "migration_review", "manual_approval", "final_verification"];

export function gates(s: Dashboard, theme: Theme, width: number, detail: boolean) {
    const data = s.data, t = translator(s.language), run = displayed(data);
    if (!run) return layout(theme, width, [[exploring(data) ? t("Explore has no engineering gates.") : t("No active run")]]);
    if (!run.gates.length) return layout(theme, width, [[t("No gates")]]);
    const action = data!.run ? data!.next_action : null;
    const waiting = action?.kind === "await_human_approval" ? action.gate_ids ?? data!.awaiting_human : [];

    function row(g: Step): Block {
        const asked = waiting.includes(g.id), pending = g.status === "pending";
        const name = g.kind && gateKinds[g.kind] ? t(gateKinds[g.kind]) : clean(g.id);
        const id = gateEvidence(data!, g), record = data!.evidence.find(e => e.id === id);
        const lines = [split(badge(theme, asked ? "approval" : toneOf(g.status),
            asked ? t("Approval required") : g.status === "pass" ? "PASS" : label(s.language, g.status)) + "  " + theme.bold(name), clean(id), width)];
        // A passing check is not a closed gate. Say both facts.
        if (pending && g.last_evidence_result === "PASS")
            lines.push(tint(theme, "pass", `  ${t("Automatic check passed. Formal close pending.")} ${clean(g.last_evidence_id)}`));
        else if (pending && g.last_evidence_result)
            lines.push(tint(theme, "error", `  ${t("Automatic check failed")} · ${clean(g.last_evidence_result)} ${clean(g.last_evidence_id)}`));
        else if (pending && !asked)
            lines.push(tint(theme, "info", "  " + t(human.includes(g.kind ?? "") ? "A person decides this one" : "Waiting for its evidence")));
        if (detail) lines.push(tint(theme, "info", "  " + clean(g.id) + (g.evidence_ids.length ? " · " + clean(g.evidence_ids.join("  ")) : "")));
        if (record && (detail || g.status !== "pending")) lines.push(tint(theme, "info", "  " + clean(record.summary)));
        if (detail && g.reason) lines.push(tint(theme, "info", "  " + clean(g.reason)));
        return lines;
    }
    return layout(theme, width, [
        [meter(theme, t("Gates"), run.gates.filter(g => g.status === "pass").length, run.gates.length, Math.min(width, 64), true)],
        run.gates.flatMap((g, i) => [...(i ? [""] : []), ...row(g) as string[]]),
        waiting.length || action?.kind === "blocked" || action?.kind === "finish" ? [heading(theme, t("Next action")), ...guidance(s, theme, detail)]
            : detail ? [tint(theme, "info", t("Gates pass when Rapid OS verifies their evidence."))] : undefined,
    ]);
}
