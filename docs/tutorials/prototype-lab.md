---
title: From Prototype to MVP
description: Explore a hypothesis in a prototype, keep a journal of decisions and dead ends, write the demo, and graduate the project to an MVP with governed runs. Only you decide when it graduates.
---

# From Prototype to MVP

A hackathon or a proof of concept needs speed, not gates. It still needs to leave something behind: what was tried, what worked and what did not. In this lab you explore a hypothesis in a prototype, keep a journal while the agent builds, write the demo, and graduate the project to an MVP.

## The pain this lab shows

Prototypes are thrown away or, worse, shipped as they are. Nobody remembers why a choice was made or which ideas failed. When the prototype becomes a product, its debt goes with it, unwritten. Here every step leaves a note, the demo writes itself from the facts, and graduating lists the debt before the first governed run.

## With shortcuts

### 1. Prepare the example project

```bash
cp -r ~/.rapid-os/examples/prototype-lab/starter faq-prototype && cd faq-prototype
git init -b main && git add . && git commit -m "starter"
```

In Windows PowerShell, copy it with `Copy-Item -Recurse $HOME\.rapid-os\examples\prototype-lab\starter faq-prototype`. If you installed Rapid OS with `pip`, the example is in [`examples/prototype-lab`](https://github.com/alyconr/Rapid-OS/tree/main/examples/prototype-lab).

Included from 3.13.0. If `~/.rapid-os/examples/prototype-lab` does not exist yet (earlier install), upgrade to `v3.16.0` or copy `examples/prototype-lab/starter` from the repository.

### 2. Set up a prototype

Open your agent in the folder and enter `/rapid-init` (`$rapid-init` in Codex). When it asks for the archetype, choose **`prototype`**. The onboarding gets shorter: the only document is the brief, written as the hypothesis. Accept the test command it proposes, or answer `none`.

**Checkpoint 1.** A prototype has no governed runs. In your terminal:

```bash
rapid start feature
```

```text
RAPID1461 This project is a prototype: it has no governed runs. Explore with `rapid explore start "<hypothesis>"` (or /rapid-explore) and record with `rapid note`.
```

### 3. Explore the hypothesis

```text
/rapid-explore Can matching words answer at least 8 of the 10 sample questions in data/questions.txt from data/faq.md, without a language model? --timebox 2h
```

The agent opens session `E001` and writes `match` in `faq.py` in small steps. It records each decision or finding with `rapid note`.

**Checkpoint 2.** While it works:

```bash
rapid explore status
```

```text
Session E001: Can matching words answer at least 8 of the 10 sample questions ...
Time: 1h 59m left (until ...)
Changes without a note: faq.py
```

`Changes without a note` lists files that changed since the last note. Nothing blocks: it is a reminder.

### 4. Write in the journal yourself

You can add notes too, from your terminal:

```bash
rapid note dead-end "Matching the question headings alone missed 'stop my subscription'"
rapid note list
```

Each note keeps the time, the commit, who wrote it and the files that changed since the previous note. `JOURNAL.md`, at the project root, gathers them by kind. The kinds are `decision`, `learning`, `dead-end`, `debt` and `question`.

### 5. Close the session with an answer

When `python faq.py` answers enough questions, the agent proposes to close. The answer is `validated`, `refuted` or `open`:

```bash
rapid explore end --outcome validated --conclusion "Word matching answers 10 of 10 sample questions"
```

```text
✅ E001 ended (validated); recorded as N005 in JOURNAL.md
```

### 6. Write the demo

```bash
rapid prototype summary
```

**Checkpoint 3.** `DEMO.md` is written from the facts alone:
- the hypothesis and its outcome;
- the commits and files;
- the decisions, learnings, dead ends and debt;
- the next steps.

Run it again at any time, and ask the agent to polish the wording for a pitch.

### 7. Graduate to MVP

Ask your agent to graduate the project. **Checkpoint 4.** It cannot: the hook stops it, or Rapid OS refuses with `RAPID1310`. Graduating is your decision, in your terminal:

```bash
rapid prototype graduate
```

Answer `y` to `Graduate the prototype? [y/N]`.

```text
✅ The project is an mvp now. Read GRADUATION.md (recorded as N006 in JOURNAL.md).
```

**Result:** the project is an `mvp`. `GRADUATION.md` lists:
- the debt and open questions of the prototype;
- what an MVP still needs, for example tests for what the prototype validated and `rapid setup ci --regenerate`;
- the decisions to carry over and the dead ends not to repeat.

From now on `/rapid-feature` starts governed runs with tests and your approval. `/rapid-init` drafts the documents the prototype skipped, from `JOURNAL.md` and `GRADUATION.md`.

No shortcuts yet? Install them once with `rapid shortcuts install --global --harness claude`, or run `rapid init --shortcuts` inside the folder. Replace `claude` with your agent. See the [shortcuts guide](../guides/shortcuts.md).

## Lab details

### Starting state

```text
faq-prototype/
├── data/
│   ├── faq.md
│   └── questions.txt
├── faq.py
└── tests/
    ├── __init__.py
    └── test_data.py
```

`faq.py` loads the FAQ and the sample questions, and `match` returns nothing yet. `data/questions.txt` pairs each sample question with the FAQ entry that should answer it. The last one should get no answer.

### Requirements

1. `match(question, faq)` returns the FAQ question that answers `question`, or `None`.
2. At least 8 of the 10 sample questions get the expected answer.
3. The question the FAQ does not cover gets no answer.

### Checkpoints

| Step | What you do | What Rapid OS shows |
| :--- | :--- | :--- |
| 2 | `rapid start feature` in a prototype | `RAPID1461` |
| 3 | `/rapid-explore` | session `E001`, time left, changes without a note |
| 5 | Close with `validated` | the outcome recorded in `JOURNAL.md` |
| 6 | `rapid prototype summary` | `DEMO.md` built from the notes and commits |
| 7 | The agent tries to graduate, then you do | `RAPID1310` for the agent; `GRADUATION.md` and an `mvp` project for you |

### Going further

The [prototypes guide](../guides/prototype.md) covers:
- the security floor a prototype never relaxes;
- sealing the journal with your SSH key (`rapid note seal`);
- exploring inside an `mvp` project, in a separate worktree;
- moving from layers to modules.

## Advanced mode

You do not need this for the lab. A prototype has no runs. Once it graduates, the governed loop typed by hand is in the [manual walkthrough](first-governed-project.md).

[Selective TDD](../tutorials/adaptive-tdd-lab.md) · [Desktop applications](../tutorials/desktop-lab.md)
