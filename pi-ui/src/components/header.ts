import type { Theme } from "@earendil-works/pi-coding-agent";
import { displayed, exploring, type Dashboard } from "../state.ts";
import { clean, fit, split, tint, title } from "../theme.ts";

const logo = [
    "  ___    _   ___ ___ ___      ___  ___ ",
    " | _ \\  /_\\ | _ \\_ _|   \\    / _ \\/ __|",
    " |   / / _ \\|  _/| || |) |  | (_) \\__ \\",
    " |_|_\\/_/ \\_\\_| |___|___/    \\___/|___/",
];

export function header(s: Dashboard, theme: Theme, width: number) {
    const lines = width >= 60 ? logo : ["RAPID OS"], p = s.data?.project;
    const mode = exploring(s.data) ? "explore" : s.data?.run ? displayed(s.data)?.mode : "";
    const info = [p?.name, mode && clean(mode).toUpperCase(), p?.archetype && clean(p.archetype).toUpperCase(), s.language.toUpperCase()]
        .filter(Boolean).map(clean).join("  ·  ");
    return [...lines.map(line => fit(title(theme, line), width)),
        tint(theme, "info", split(" " + info, `${clean(s.data?.version)}  /rapid`, width))];
}
