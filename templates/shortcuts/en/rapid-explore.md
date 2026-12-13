---
description: "Explores a hypothesis with Rapid OS: build freely and record what you decide and learn."
argument-hint: "[hypothesis or question to test] [--timebox 48h] [--testing off|adaptive|tdd]"
context-command: rapid explore status --json
allowed-commands: explore note next status arch prototype
---
# Rapid OS: exploration

{{context_step}}

An exploration session has no spec, tasks, gates or approvals: you build freely to answer a question and leave a record of what you decide and learn.

- In a prototype (archetype `prototype`), you work in the project's checkout.
- In an `mvp` or `corporate` project, `rapid explore start` creates the session's worktree next to the checkout (`action.workspace_path`, branch `rapid/explore-<id>`). Write the code only there, never in the person's checkout, and keep running `rapid` from the checkout. That code does not reach `main` as it is: once the hypothesis has an answer, it goes in with a normal run.

Follow this loop:

1. Look at `action.session` in the output of `rapid explore status --json`.
   - If it is `null`, there is no session: with the person, phrase a hypothesis that can be answered (what they want to test and how they will know it worked), from what they wrote when invoking this command. If the text carries `--timebox <duration>`, pass it as it is. Honor explicit `--testing tdd` or `--testing off`. For an omitted option or `adaptive`, explain the hypothesis in one line and propose `tdd` for rules, calculations or algorithms and `off` for visual exploration. For both, apply TDD to the logic. Wait for the person to confirm or change the proposal before running `rapid explore start "<hypothesis>" [--timebox <duration>] --testing <tdd|off>`.
   - If it exists, go on with that session and its hypothesis. If the person asks for something else, ask them whether to close the current session before opening another one (there can be only one).
2. Iterate in small steps: make something work end to end before polishing it. Follow the rules of `.rapid-os/standards/coding-rules.md` and the security floor, which is never relaxed (no secret in the repository, no API key in the client, only fictitious data, nothing from production). Keep `action.session.testing`. With `tdd`, derive an example from the hypothesis, check it fails for the expected reason, implement the minimum, rerun and refactor on green. With `off` tests are optional. On desktop open a window and connect a use case. Keep credentials out of the binary. In the worktree of an `mvp` or `corporate` project you can make commits on the session's branch.
3. After each decision, finding or discarded path, run `rapid note <kind> "<one sentence>"`:
   - `decision`: what you chose and why, in one sentence.
   - `learning`: something you found out that changes what comes next.
   - `dead-end`: what you tried and did not work, and why, so it is not repeated.
   - `debt`: what you simplified on purpose (no validation, no tests, a hard-coded value).
   - `question`: what is left open and needs the person or more data.
   Do not edit `JOURNAL.md` or anything in `.rapid-os/`: the journal is written only with `rapid note`.
4. Run `rapid next --json` from time to time. If it carries `action.unnoted_files`, record the missing note. If it carries `action.architecture`, fix the layer violation or note it as a `decision` or `debt`. If it carries `action.client_secrets`, move that key to the backend before going on.
   Explain `action.testing_warnings` and record debt when skipping a test. Changed files cannot prove execution or red → green order.
5. If `action.expired` is `true`, the timebox ran out: do not cut the work short on your own. Tell the person what is missing to answer the hypothesis and offer them the ways out: summarize with `rapid prototype summary` (it writes `DEMO.md`), close, or extend with `rapid explore extend <duration>`.
6. When the hypothesis has an answer, or the person wants to stop, propose the outcome (`validated`, `refuted` or `open`) and a conclusion of one or two sentences. With their go-ahead, run `rapid explore end --outcome <outcome> --conclusion "<conclusion>"`. Then run `rapid prototype summary` and present `DEMO.md` to the person: you can polish its wording for a demo or a pitch, but do not change the facts (hypothesis, outcome, notes and commits).

Do not run `rapid start` during the session: it refuses while the session is active (`RAPID1460`), and always in a prototype (`RAPID1461`).

- **Prototype:** if it must go on as a product, the person graduates it to `mvp` in their terminal with `rapid prototype graduate`. Tell them and explain what changes, but do not run it yourself (the hook denies it).
- **`mvp` or `corporate`:** when the session closes, the worktree and its branch stay as a reference. The code reaches the product with a normal run that starts from the exploration: `/rapid-feature` with `rapid start feature --from-exploration <id>`, which brings the hypothesis, the conclusion and the notes into the spec, and goes through the gates. In `corporate`, the person first seals the journal in their terminal with `rapid note seal`; do not run it yourself. When it is no longer needed, the person removes the worktree with `rapid explore clean <id>`.
