// Its own file: the setting is read once, when the theme module loads.
process.env.RAPID_PI_ASCII = "1";
import test from "node:test";
import assert from "node:assert/strict";
import { stripVTControlCharacters as bare } from "node:util";
import { visibleWidth } from "@earendil-works/pi-tui";
const { frame, pages } = await import("../src/views/dashboard.ts");
const { widget } = await import("../src/components/progress.ts");
const { output } = await import("../src/theme.ts");
const { board, names, plain, snapshot } = await import("./support.ts");

test("ASCII mode draws frames, bars and states without a single special symbol", () => {
    for (const name of names) {
        const s = board(snapshot(name));
        for (const width of [60, 80, 112]) {
            for (const page of pages) for (const detail of [false, true]) {
                const lines = frame(page, s, plain, width, 200, 0, detail).lines;
                assert.ok(lines.every(l => visibleWidth(l) === width), `${name} ${page}`);
                // Project text may have accents. Everything the panel draws is plain.
                assert.doesNotMatch(bare(lines.join("")), /[^\x20-\x7e\u00a0-\u00b6\u00b8-\u017f]/, `${name} ${page}`);
            }
            assert.doesNotMatch(bare(output(widget(s, plain, width)).join("")), /[^\x20-\x7e\u00a0-\u00b6\u00b8-\u017f]/);
        }
    }
    const done = frame("Overview", board(snapshot("feature-done")), plain, 112, 200, 0, false).lines.join("\n");
    assert.match(done, /\[ok\] PASS/);
    assert.match(done, /Review changes > Commit > \/new/);
    const settings = frame("Settings", board(snapshot("feature-start")), plain, 112, 60, 0, false);
    assert.match(settings.lines.join("\n"), />= 50%/);
});
