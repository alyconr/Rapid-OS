import type { ExtensionContext, SessionEntry } from "@earendil-works/pi-coding-agent";

export type Context = ReturnType<ExtensionContext["getContextUsage"]>;
type Usage = { input: number; output: number; cacheRead: number; cacheWrite: number; cost?: { total: number } };
type Bucket = { tokens: number; cost: number };
export const other = "Tools/summaries";

export function totals(entries: readonly SessionEntry[]) {
    const models = new Map<string, Bucket>();
    let input = 0, output = 0, read = 0, write = 0, cost = 0;
    for (const entry of entries) {
        let key = other;
        let usage: Usage | undefined;
        if (entry.type === "message" && entry.message.role === "assistant") {
            const m = entry.message;
            key = `${m.provider}/${m.responseModel ?? m.model}`;
            usage = m.usage;
        } else if (entry.type === "usage") {
            key = `${entry.provider}/${entry.model}`;
            usage = entry.usage;
        } else if (entry.type === "message" && entry.message.role === "toolResult") {
            usage = entry.message.usage;
        } else if (entry.type === "compaction" || entry.type === "branch_summary") {
            usage = entry.usage;
        }
        if (!usage) continue;
        const { input: uncached, output: generated, cacheRead, cacheWrite } = usage;
        const tokens = uncached + generated + cacheRead + cacheWrite;
        const price = usage.cost?.total ?? 0;
        if (!Number.isFinite(tokens) || (!tokens && !price)) continue;
        const bucket = models.get(key) ?? { tokens: 0, cost: 0 };
        bucket.tokens += tokens;
        bucket.cost += price;
        models.set(key, bucket);
        input += uncached + cacheRead + cacheWrite;
        output += generated;
        read += cacheRead;
        write += cacheWrite;
        cost += price;
    }
    return { models, input, output, read, write, cost, tokens: input + output };
}

export type UsageTotals = ReturnType<typeof totals>;

// A null reading during compaction is not a drop below the threshold.
export function contextLevel(percent: number | null | undefined, threshold: number) {
    if (!threshold || percent == null || !Number.isFinite(percent) || percent < threshold) return 0;
    return Math.max(threshold, percent >= 90 ? 90 : percent >= 75 ? 75 : 0);
}
export const contextTone = (level: number) => level >= 90 ? "error" as const : level ? "pending" as const : "pass" as const;
export const budgetTone = (ratio: number) => ratio >= 1 ? "error" as const : ratio >= .8 ? "pending" as const : "pass" as const;
export const cacheRate = (u: UsageTotals) => u.input ? 100 * u.read / u.input : undefined;

export class Alerts {
    private high = 0;
    private level = 0;
    /** The level just crossed, or 0. A drop rearms it. */
    context(percent: number | null | undefined, threshold: number) {
        if (percent == null || !Number.isFinite(percent)) return 0;
        const next = contextLevel(percent, threshold);
        const crossed = next > this.high;
        this.high = next;
        return crossed ? next : 0;
    }
    budget(tokens: number, limit: number) {
        const next = !limit ? 0 : tokens >= limit ? 100 : tokens >= limit * 0.8 ? 80 : 0;
        const crossed = next > this.level;
        this.level = next;
        return crossed ? next : 0;
    }
}
