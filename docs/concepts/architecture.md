---
title: Reference Architecture, the Modular Monolith
description: The architecture rule every project starts with, the idiomatic names for each language, when a module is hexagonal, and how Rapid OS verifies it on every run.
---

# Reference Architecture, the Modular Monolith

Every project with a catalog stack starts as a **modular monolith**: modules by business capability, layers inside each module, and ports and adapters (hexagonal) only in the modules that justify them. The rule reaches the agent as a standard, and Rapid OS verifies it on every run, in the idiom of the chosen stack.

The `generic`, `custom`, and `docs-modern` stacks do not receive the rule. See [Stacks and components](./stacks.md).

## The rule (the same in every language)

The responsibilities do not change; the names and the mechanism do.

- The system is organized into **modules by business capability** (appointments, payments, workshops), never into global layers (`controllers/`, `services/`, `models/` at the root).
- Each module has an **entry** (HTTP, events), an **application** (use cases; this is where the ports live if the module is hexagonal), a **domain** (entities, rules, and invariants, with no web framework or ORM), an **infrastructure** (persistence and external adapters), and **a single public contract**.
- Dependency direction: entry → application → domain; infrastructure → application and domain (it implements the ports); the domain imports nothing from the other layers nor web framework, ORM, or external client libraries.
- Between modules, only the other module's public contract is used, never its layers.
- Each module owns its tables: another module does not read or write them directly.
- `shared/` is a minimal core (configuration, database session, base errors) and does not import any module.

You do not start with microservices: a modular monolith gives the same boundaries with a single deployment, and a module with a public contract and its own tables can be extracted later if needed.

## The names in each language

| Stack | Modules in | Entry | Application | Domain | Infrastructure | Public contract |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `python-fastapi` | `app/modules/<m>/` | `api/` | `application/` | `domain/` | `infrastructure/` | `public.py` |
| `python-django` | `apps/<m>/` (one app per module) | `api/` (views and serializers) | `services/` | `domain/` | `models.py` | `public.py` |
| `node-nestjs` | `src/modules/<m>/` | `controllers/` | `application/` | `domain/` | `infrastructure/` | `<m>.module.ts` (its `exports`) or `index.ts` |
| `node-fastify` | `src/modules/<m>/` | `routes/` | `application/` | `domain/` | `infrastructure/` | `index.ts` |
| `hono` | `src/modules/<m>/` | `routes/` | `application/` | `domain/` | `infrastructure/` | `index.ts` |
| `go` | `internal/<m>/` | `http/` | `app/` | `domain/` | `store/` or `adapters/` | the module's root package (exported identifiers) |
| `rust-axum` | `src/modules/<m>/` | `routes.rs` | `application.rs` | `domain.rs` | `infra.rs` | `mod.rs` (`pub use`); everything else `pub(crate)` |
| `ruby-rails` | `packs/<m>/` (packwerk) | `app/controllers` | `app/use_cases` | `app/domain` (POROs) | `app/models` (Active Record) | `app/public/` |
| `dotnet-aspnetcore` | `src/Modules/<M>/` | `<M>.Api` | `<M>.Application` | `<M>.Domain` | `<M>.Infrastructure` | the `<M>.Contracts` project |
| `java-spring-boot`, `kotlin-spring-boot` | `src/main/{java,kotlin}/com/example/app/<m>/` | `web/` | `application/` | `domain/` | `infrastructure/` | the types in the module's root package (Spring Modulith) |
| `php-laravel` | `app/Modules/<M>/` | `Http/` | `Application/` | `Domain/` | `Infrastructure/` | `Contracts/` and one ServiceProvider per module |
| `nextjs`, `nuxt`, `sveltekit` (server) | `src/modules/<m>/` (`server/modules/` in Nuxt, `src/lib/server/modules/` in SvelteKit) | `api/` | `application/` | `domain/` | `infrastructure/` | `index.ts` |

`architecture.md` is generated with the names of the chosen language, the tree for that stack, and a final table that maps each name to its canonical responsibility.

### The frontend

The eight frontend stacks (`react-vite`, `nextjs`, `angular`, `vue-vite`, `nuxt`, `svelte-vite`, `sveltekit`, `astro`) are organized by **feature**: `src/features/<f>/` (`src/app/features/` in Angular, `app/features/` in Nuxt, `src/lib/features/` in SvelteKit) with

| Folder | Responsibility |
| :--- | :--- |
| `ui/` | components |
| `state/` | feature state |
| `data-access/` | API calls |
| `model/` | types and presentation rules |
| `index.ts` | public contract |

`ui` may import `state` and `model`; `state` may import `data-access` and `model`; `data-access` may import `model`; `model` imports nothing from the other layers nor a UI framework (`react`, `vue`, `svelte`, `@angular/core`...). A feature only imports another feature's `index.ts`.

### Backend and frontend in the same project

When the backend and frontend are different stacks, they live in `backend/` and `frontend/`, and `architecture.json` carries two rules. When a single framework covers both (`nextjs`, `nuxt`, `sveltekit`), both rules are at the root, in `src/modules` and `src/features`. A project with only one of the two uses the root.

### On a BaaS provider

In `fullstack-baas` the frontend rule and a rule for the `baas` component are both at the project root. The provider SDK (`@supabase/supabase-js` and `@supabase/ssr`, or `firebase` and `firebase-admin`) is imported only from the `data-access` folder of each feature and from one client in `shared`; an import anywhere else is a `RAPID1420` violation. The provider's server functions follow the module rule: `supabase/functions/<module>/` or `functions/src/<module>/`, each importing another only through its public entry point. `rapid arch check` verifies both.

## When a module is hexagonal

Use ports in the application layer and adapters in the infrastructure layer when the module integrates an external system (payments, messaging, AI, email), when its domain has complex rules that must be tested without infrastructure, or when a provider change is anticipated. A simple CRUD does not need it.

## How it reaches the project

`rapid setup finish` (and `rapid init`) writes two files in `.rapid-os/standards/`:

| File | For whom | What it contains |
| :--- | :--- | :--- |
| `architecture.md` | The agent | The rule with the tree and the names for each stack. It enters the context and the agent files as a standard, without an assumption banner. |
| `architecture.json` | Rapid OS | The rule in machine form (see below). |

If they already exist, they are not overwritten when onboarding finishes again (your edits are respected). If you switch to a stack without the rule, Rapid OS does not delete these files: delete them yourself if they no longer apply.

`architecture.json` stores `language`, `component`, `modules_root`, `shared_root`, `public_entry`, which layers each layer may import (`layers`), and the libraries forbidden in the pure layer (`domain_forbidden_imports`), and, since the per-component catalog, also `roles` (which folder or package is each canonical layer; `{m}` names the module), `module_pattern`, `public_contract`, `public_policy` (`entry`: only the public entry point; `root`: everything that is not a layer), `public_dirs`, `namespace_root` (Java, Kotlin, C#, and PHP), `aliases` (TypeScript), `pure_layer`, `delegate`, `root`, and `rules` when there are several. Earlier files are still read the same way. In Java and Kotlin, replace `com.example.app` with your real package; in C# and PHP, replace `namespace_root` with your root namespace.

The onboarding's `docs/ARCHITECTURE.md` document requires the **Modules**, **Dependency rules**, and **Infrastructure services** sections, and starts from this standard.

## How it is verified

`rapid arch check` reads the imports of the files under `modules_root` and `shared_root` and reports each violation with file, line, import, and rule (`RAPID1420`). It runs nothing and adds no dependencies:

| Language | What it reads |
| :--- | :--- |
| Python | `ast`; if the file does not parse (syntax newer than the Python running Rapid OS), its `import` and `from ... import` lines, also parenthesized and multi-line |
| TypeScript and JavaScript | `import`, `export ... from`, `import()`, and `require`; the `<script>` block of `.vue` and `.svelte` and the frontmatter and `<script>` of `.astro` |
| Go | `import` (`_test.go` files are ignored) |
| Java and Kotlin | `import` |
| C# | `using` and the `.csproj` references (`ProjectReference` and `PackageReference`) |
| Rust | `use` (with `crate::`, `super::`, and `self::`) |
| PHP | `use` |
| Dart | `import` and `export` (relative and `package:`; `package:<namespace_root>/...` is `lib/...`) |
| Swift | `import` (also `@testable import` and `import struct M.T`): it names a whole module, so only the targets are checked, not the layers inside one (`public_policy: none`: no feature imports another) |
| Ruby | there are no imports to read: it delegates to `bin/packwerk check` |

The violations are:

- a layer that imports a layer it is not allowed to;
- a module that imports from another anything other than its public contract;
- `shared` importing a module;
- the `__init__.py` of a Python module importing anything other than its own `public.py`;
- the pure layer (`domain`, or `model` in the frontend) importing a forbidden library.

Imports are written from the component's root. When a component lives in a subfolder (`backend/` and `frontend/` in a separated fullstack, rule field `root`), the checker puts that folder in front of absolute Python imports (`app.modules...`), of the `aliases` (`@/` is `src/` inside the component) and of bare `src/...` paths, so `backend/app/modules/talleres/...` importing `app.modules.pagos.infrastructure...` is a `cross_module` violation exactly as it is in a project at the root.

A Python file that does not parse is never treated as invalid code: the project may use a newer Python (for example `except A, B:` from PEP 758 on 3.14) than the one running Rapid OS. It is read by lines, `rapid arch check` prints `WARNING <file>: read without AST: syntax newer than the Python of Rapid OS (3.x)` (`warnings[]` in `--json`), and its imports are judged like any other.

Only the directories under `modules_root` count as modules. It exits with 1 if there are violations, and with 0 if there are none, if there are no modules yet, or (with a warning) if the project has no `architecture.json`.

### Ruby on Rails

Rails loads code by convention: there are no imports to read. `rapid arch check` runs `bin/packwerk check` and says so. If packwerk is not available, it warns (`RAPID1420 packwerk is not available...`) and exits with 1: the gate is not considered satisfied. Install it with `bundle add packwerk --group development && bundle binstub packwerk`.

### Idiomatic tools as a complementary test

Where the ecosystem's tool exists, `architecture.md` names it as a complementary test that the scaffold can add: Spring Modulith (`ApplicationModules.of(Application.class).verify()`), packwerk, Deptrac (PHP), and NetArchTest (.NET). The gate remains `rapid arch check`.

### In a run with a worktree

A run's worktree has no `.rapid-os/`: the ledger and the rule live in the main project. If there is no `architecture.json` in the current directory and there is an active session whose contract includes `gate.architecture`, `rapid arch check` reads the rule from the main project (the session's root) and analyzes the code of the current directory, that is, of the worktree. If the run requires the gate and the rule is found in neither place, it exits with `RAPID1420 el run exige gate.architecture y no hay architecture.json` (exit 1): without a rule, the gate cannot appear satisfied. Outside a run, a missing `architecture.json` is still exit 0 with a warning.

### The `gate.architecture` gate

In `feature`, `bugfix`, and `refactor` runs, if `architecture.json` exists, the contract includes the machine gate `gate.architecture`. `rapid next` proposes it as one more verification, just like `gate.tests`:

```bash
rapid check --gate gate.architecture -- rapid arch check --new-only
```

`rapid finish` does not give `PASS` while that gate is not satisfied. The gate cannot be waived (it is not waivable). `finish` also runs the check again over the final state of the code, because a violation can be added after the gate passed: if it fails, `finish` ends with `RAPID1422` and exit 1, lists the violations, and leaves the run open (no verdict is recorded) so the code can be fixed and `rapid finish` run again. Never disable or edit `architecture.json` to make a check pass: change the code or ask the person to change the rule.

## Existing projects

The rule applies to **new code**, and Rapid OS judges a run on what the run adds. `rapid start` takes a photo of the violations the project already has (file, rule and import, not the line number, which moves when a file is edited) next to the test baseline and keeps it in `session.json` (`start_architecture`). From then on:

- `gate.architecture` (`rapid arch check --new-only`) and the final check of `rapid finish` fail only for violations that are **not** in the photo. The previous ones are reported as debt (`N violaciones previas; no bloquean este run`) and `/rapid-refactor` is proposed.
- `rapid arch check` with no flag still lists and fails on all of them. `--json` marks each violation `new` or `previous` and adds `counts` (`new`, `previous`), `new_only` and `baseline` (the run id, or `null`).
- In a **refactor** run a previous violation in a file the run touched counts as new: a file cannot be touched and left violating.
- The photo counts occurrences: a second identical import in a file that already had one is new. Outside refactor, a violation whose file the run moved or renamed stays previous (the debt moved, it did not grow); the match is by rule and import, so it is net: deleting a violating file and adding another with the same import changes nothing. In a refactor, moving the file is touching it, so it counts.
- With no active run, with a closed run or with a run that started before the photo existed, every violation counts as previous and nothing blocks.

The rule applies to **new code**. In a repository with global layers, `rapid arch check` reports violations only inside `modules_root`; it does not require migrating. The migration to modules is done with `/rapid-refactor`, and in a new project the scaffold task asks for an example module with its layers and its public contract.

## Assisted setup and native analyzers

After selecting a backend, run these commands from the project root.

```sh
rapid arch suggest --json
rapid arch suggest --level strict --out rules.json
```

Choose how much to enforce with `--level`. Each level includes the previous one.

| Level | What the proposal checks |
| --- | --- |
| `basic` | The domain layer imports none of the framework and persistence libraries listed in `architecture.json`. |
| `standard` (default) | Application code also avoids imports from `infrastructure` modules and known storage libraries. |
| `strict` | Each application class other than a port also has at most one public method. |

For rules of your own, edit the generated file or start from `rapid arch rules`. No level generates pattern rules such as Adapter or Strategy, because they name concrete classes and pytest cases. Select those per feature.

Rapid OS uses your configured folders to suggest domain and application boundaries and retains existing project rules. Changing the level replaces only the rules that a level generates. The preview includes `coverage` and `violations`. A layer with zero files can cover future files. Check its path carefully. A `custom` rule with no files fails.

`--out` saves only `design_rules` to a new JSON file outside hidden directories. Findings produce exit code 1 and you can still review the proposal. Correct the paths or code. A person activates the rules with `rapid setup set design-rules rules.json` in a terminal before starting work. Verify with `rapid arch check --json`.

| Backend | `language` for `layer` and `custom` | Requirement |
| --- | --- | --- |
| FastAPI and Django | `python` (default) | Python AST |
| Fastify, NestJS and Hono | `typescript` includes JS. Use `javascript` for JS only | Node.js and the TypeScript compiler |
| Java Spring Boot | `java` | JDK 17 or newer with `java` on PATH |

Run `rapid arch rules custom --language typescript` or `rapid arch rules layer --language java` and adapt the scope. For Node.js install the compiler in PowerShell, Bash or Zsh with `npm install --prefix "$HOME/.rapid-os/tools" --ignore-scripts typescript@5.6.3`. Alternatively set `RAPID_TYPESCRIPT` to the absolute path of a trusted `typescript/lib/typescript.js` outside the project. Use `rapid setup ci --design --regenerate` to review the updated CI workflow and adopt the proposed `.new` file where applicable.

The analyzers parse source text without building or executing the project. Syntax errors or a missing analyzer for a selected file block verification with `RAPID1420`. Static checks cover literal imports, named calls and methods declared on top-level classes. Dynamic calls, inheritance and full type resolution are outside this check. Depending on `enforce`, layer checks limit public methods to one per class other than ports, detect imports from `infrastructure` and flag known storage dependencies. Pattern interaction tests require FastAPI and pytest.

## Executable design rules for Python and FastAPI

Class rules require the `python-fastapi` backend, while `layer` and `custom` rules work with every backend
in the table above. Run `rapid arch rules` to see the catalog or
`rapid arch rules strategy` to print just one. Choose the checks that fit your project.
Each entry names a `target` class or a `scope`. Only rules with a `test` field require your project's pytest
runner and Rapid's reporting plugin, loaded automatically during task verification and `gate.tests`.

### Custom design rules

Run `rapid arch rules custom` to get a template. For example, require payment classes to declare
`execute` and keep persistence and shell calls out of the application layer.

```json
{
  "design_rules": [{
    "kind": "custom",
    "id": "payments.operations",
    "scope": "app/modules/payments/application",
    "class_pattern": "*Payment",
    "required_methods": ["execute"],
    "forbidden_methods": ["save"],
    "forbidden_imports": ["sqlalchemy"],
    "forbidden_calls": ["os.system", "print"]
  }]
}
```

Adapt the paths and include any existing project rules in `rules.json`. Run
`rapid setup set design-rules rules.json` in your terminal, then `rapid arch check --json`.
Look for `custom:payments.operations` in violations and the matching ID under `design_coverage`.
You can also add a rule to a feature spec. Each ID must have one definition across both lists.

Choose at least one of the four constraints. The import and call restrictions cover the entire
scope, including functions outside classes. Imports include submodules. Calls match exact dotted
names and module-level import aliases. Dynamic calls and local rebinding need separate review.
Method constraints check methods declared directly on matching top-level classes, including
async methods. Only method constraints accept `class_pattern`. An empty scope or a method check
with no matching class fails. Custom rules accept data only and never run project code.

### Cover new files by layer

Run `rapid arch rules layer` for a template. Adapt the following JSON to your project, save it as
`rules.json` in UTF-8 and run `rapid setup set design-rules rules.json` in your terminal.
This replaces the project list for future runs, so include any existing rules you want to keep.

```json
{
  "design_rules": [
    {
      "kind": "layer",
      "scope": "app/modules/*/application/**",
      "enforce": ["single-responsibility", "dependency-inversion", "repository"]
    },
    {
      "scope": "app/modules/*/domain/**",
      "forbidden_imports": ["fastapi", "sqlalchemy", "requests"]
    }
  ]
}
```

The first entry checks each Python file under the application layer of every module.
The second rejects the listed imports and their submodules throughout the domain layer,
including inside functions and files without classes. An entry with `scope` and no `kind` defaults to `layer`.

| Layer check in `enforce` | What it rejects |
| --- | --- |
| `single-responsibility` | More than one distinct public method declared on a top-level class that is not a port |
| `dependency-inversion` | An import containing an `infrastructure` path component |
| `repository` | Direct imports of the persistence libraries listed below |

A port is a Python class that inherits directly from `Protocol`, or from `ABC` or `metaclass=ABCMeta` with every public method marked `@abstractmethod`. In Java it is an interface or an abstract class whose public methods are all abstract, and in TypeScript an abstract class whose public methods are all abstract. TypeScript interfaces declare no classes, so the check never sees them.

These are structural checks. To require actual injection and delegation, apply a class rule
such as `injected-port` or `repository` with its own port and test.

Paths are case-sensitive, relative to the repository root and use `/`. A folder covers its descendants.
`*` and `?` stay in one path component. A whole `**` component matches zero or more levels.
Include `backend/` for a backend in that folder. Discovery includes untracked source files.
It skips hidden directories, `__pycache__` and `node_modules`. Unreadable files, invalid syntax
and unsafe links in scope block verification. Overlapping policies apply together.

The contract keeps the selectors. Each `rapid arch check --json` and `rapid finish` rescans the current tree.
Inspect `design_coverage` in the JSON for file counts and, for class selectors, class counts.
A layer may be empty before scaffolding. Check unexpected zero counts for path mistakes.
Explicit design policies also cover existing files, even with `--new-only`.

### Select classes by category

For any class rule below, replace `target` with `scope` and optionally add
`class_pattern`. For example, this entry requires every matching class to expose exactly `execute`.

```json
{
  "kind": "single-responsibility",
  "scope": "app/modules/*/application/**",
  "class_pattern": "*UseCase",
  "methods": ["execute"]
}
```

Without `class_pattern`, every top-level class matches. A class selector with zero matches
blocks verification. File-level import restrictions still cover the entire scope.
For a rule with `test`, the same pytest case must exercise every matching class.
Ports, implementations and consumers keep their explicit paths. Use separate rules for different contracts.

### Class rules

| Rule | What blocks acceptance | Required pytest interaction |
| --- | --- | --- |
| `single-responsibility` (SRP) | A different set of public `methods` or a module import in `forbidden_imports` | None |
| `open-closed` (OCP) | Missing injection, inspecting the provider outside the named operation or referencing a listed concrete adapter in the class | Delegate to another provider |
| `liskov-substitution` (LSP) | A missing, stubbed or incompatible operation on a listed implementation of the target port | Call the named method on every implementation in one contract test |
| `interface-segregation` (ISP) | A port with extra, missing or inherited operations | None |
| `injected-port` (DIP) | Missing constructor injection or delegation, or constructing a listed adapter | Delegate to a substitute |
| `repository` | Missing injection, incompatible repository, direct construction or a forbidden persistence import | Use the port with a substitute repository |
| `adapter` | The public `operation` must have a different name and delegate to the injected port’s `method` | Call the port from that operation |
| `decorator` | The method must match the port signature. A bare pass-through fails | Call the wrapped object from the same method |
| `strategy` | Missing injection, provider selection by inspection or incompatible strategies | Exercise every strategy through the target |
| `factory` | A missing product, a different return annotation, indirect product construction or a consumer constructing a product | Obtain each product through the factory from the declared consumer |
| `unit-of-work` | Missing injection or commit, a port without `rollback`, a `commit` or `rollback` call on another object or a forbidden persistence import | Commit through a substitute unit of work |
| `cqrs` | Missing injection, a read port that declares an operation from `forbidden_methods`, a call to one of them or a query that returns nothing | Read through a substitute read port |
| `value-object` | Not a frozen dataclass or frozen pydantic model, a mutable field type, no validation that raises or a method that modifies the instance | None |

For SRP and ISP, `methods` lists the exact public methods defined directly on the class. For example,
`["execute"]` catches a new `export()` method. It cannot tell whether `execute()` does too much.
SRP and Repository accept optional `forbidden_imports` module prefixes. Repository also checks
`sqlalchemy`, `sqlmodel`, `sqlite3`, `asyncpg`, `psycopg`, `psycopg2` and `pymongo` throughout the target file.

Unit of Work uses `method` for the commit operation, and the port must also declare `rollback`. It rejects the same
persistence imports as Repository. List concrete units of work in `adapters` so the test must use a substitute.
CQRS covers the query side. `forbidden_methods` lists the write operations that the read port
must not declare and the query must not call. Use `repository` or `unit-of-work` for the command side.
Value Object accepts `@dataclass(frozen=True)` or a pydantic model with `model_config = ConfigDict(frozen=True)`.
Validate in `__post_init__` or in a pydantic `field_validator` or `model_validator` that raises an error. Fields typed
as `list`, `dict`, `set` or their `typing` and `collections` variants fail. With `scope`, one rule covers every
value object in a folder such as `app/modules/*/domain/value_objects/**`.

Use `path.py:Class` for `target`, `port`, `consumer` and each entry in `implementations`.
LSP and Strategy require at least two distinct implementations. Each implementation must define
the public operations of the port with the same parameter names, calling conventions, optionality
and sync or async form. The checker does not infer type variance or business postconditions.
For Factory, annotate the method with the product port and use direct returns like `return Card()`.

### Example with constructor injection

Run `rapid arch rules injected-port`. Save the following object as UTF-8 in `rules.json`
and adjust the paths, class names and test ID. Paths start at the repository root, including `backend/`
when the backend has its own directory.

```json
{
  "design_rules": [{
    "kind": "injected-port",
    "target": "app/modules/payments/application/charge.py:Charge",
    "port": "app/modules/payments/application/ports.py:Gateway",
    "parameter": "gateway",
    "method": "pay",
    "adapters": ["Stripe"],
    "test": "tests/test_payment.py::test_substitution"
  }]
}
```

- **Project.** In your own terminal, run `rapid setup set design-rules rules.json` after selecting the stack.
  `rapid setup show --json` lists the saved rules. An empty list clears them for future runs.
  Project rules apply to feature, bugfix and refactor runs.
- **Feature.** Include the same `design_rules` array in the JSON passed to `rapid start feature --spec-file feature.json`,
  or pass each object with `rapid spec create --design-rule-json`. The contract fixes the union at start.
  The agent sees the obligations in the notes of `rapid next --json`.

```python
# app/modules/payments/application/ports.py
from typing import Protocol

class Gateway(Protocol):
    def pay(self, amount: int) -> int: ...

# app/modules/payments/application/charge.py
from .ports import Gateway

class Charge:
    def __init__(self, gateway: Gateway):
        self.gateway = gateway

    def execute(self, amount: int) -> int:
        return self.gateway.pay(amount)

# tests/test_payment.py
from app.modules.payments.application.charge import Charge

class FakeGateway:
    def pay(self, amount):
        return amount + 42

def test_substitution():
    assert Charge(FakeGateway()).execute(7) == 49
```

`rapid arch check --json` reports violations as `RAPID1420`. The port must be a top-level Protocol or
an ABC with an abstract method. The target must require the annotated constructor parameter, assign
it directly to an instance attribute and delegate the named method to it. The optional `adapters`
list forbids direct construction by name in the use case. Missing files, syntax errors and design
violations block even with `--new-only`. The existing import baseline still applies to import violations.
`rapid finish` repeats the structural check and rejects stale evidence.

### Design checks at task completion

`rapid task done T001` verifies all the run's design rules in the active workspace before closing
the task. The selectors are fixed at start. New files are discovered on every check. If a named
class or a required class selector is missing, the first task cannot close. Use a `layer` rule for
folders that will only receive code in later tasks.

With `--no-check`, structural checks remain mandatory. For rules with `test`, Rapid OS keeps the
declared cases in the pytest selection even when skipping ordinary cases. This lets a bugfix
reproduction test remain red. The fix task always runs the full suite. With only static rules,
skipping the test command creates no test evidence and may leave the task unverified.

If `RAPID1420` appears, inspect the file, line and rule or the missing pytest interactions.
Correct the code and repeat `rapid task done T001`. Use `--json` for the current status, revision,
diagnostic and any structural violations. Test commands that introduce violations cannot certify
their own changes. Task checks leave `gate.tests` and `gate.architecture` pending for the run.

### Verifying behavior

Use an exact, non-parametrized pytest ID for each `test`. Check `pytest --collect-only -q` if it
is missing. Multiple rules can share an ID. The case must exercise all of them during the test body.
For injected dependencies, construct the use case during the test or its setup and use regular
Python instance methods with a `self` parameter. For example, the Strategy test can iterate over
`(Card(), Wallet())` and assert `Charge(strategy).execute(9) == 9` for each one.

During `rapid check --gate gate.tests` a skipped case, an expected failure, a missing plugin,
another active profiler or an unobserved interaction blocks the gate even when pytest exits successfully.
The plugin observes Python calls in the pytest thread. The evidence lists passing IDs under
`design_tests`. Review the assertions and untested branches. Dynamic imports, indirect calls
and work in other threads or processes fall outside these checks.

### Protecting design rules in CI

When a run starts with design rules, its contract records the project rules, backend, architecture
profile, test strength, existing test command and installed design workflow. For folder rules it
also records the matching source paths and top-level classes, plus top-level functions for `layer`
and `custom` rules.
Moving or renaming one of those symbols breaks the contract even if other classes still match.
You can change the implementation and add new files.

For named pytest cases, Rapid checks the original signature, decorators and sequence of statements
using Python's syntax tree. You can add comments, append checks or add separate tests. Removing or
replacing existing checks, changing a protected `conftest.py` or adding a conflicting pytest
configuration blocks verification. New tests must include a recognizable check. For example,
`assert True` and `assert value == value` are insufficient. Review intentional moves, test rewrites
and policy changes separately with the owners of the baseline. A `design-guard` finding identifies
the protected input. Restore it and repeat the check. Neither `--no-check` nor `--new-only` waives it.

To verify a change independently of a local run, use a reviewed installation of Rapid OS and a
separate, trusted checkout. From the candidate project root, for example, run

```bash
git worktree add --detach ../base origin/main
rapid arch ci --base-dir ../base --json
```

The base must already contain versioned `.rapid-os/config.json` with project `design_rules`,
`.rapid-os/setup.json` with a backend that supports those rules and `.rapid-os/standards/architecture.json`.
CI uses the base's selectors against the candidate, including newly matching files. It runs the
declared pytest cases with the verifier's Python interpreter and ignores the project's test command.
Install the test dependencies in that environment. TypeScript and JavaScript rules also need
Node.js and the TypeScript compiler there, and Java rules need JDK 17 or newer.
Feature-only rules stay in the run contract.
Exit code 1 means verification failed. Inspect `violations` and `error` in the JSON.

For GitHub Actions, run `rapid setup ci --design` and review `.github/workflows/rapid-design.yml`.
Existing edits are preserved. With `--regenerate`, a replacement for an edited workflow goes to
`rapid-design.yml.new`. Set the repository variable `RAPID_OS_COMMIT` to the full 40-character SHA
of a reviewed Rapid OS commit containing `arch ci`. For additional dependencies, commit a fully
pinned, hashed pip requirements file at `.rapid-os/design-requirements.txt` in the trusted base.
For Fastify, NestJS and Hono backends the workflow installs the TypeScript compiler and sets
`RAPID_TYPESCRIPT`. Java checks use the runner's JDK, which must be 17 or newer.

Require the design check before merging and require owner review for the workflow and policy files.
Where available, enforce a required workflow managed outside the proposed change. The generated
workflow alone cannot prevent a contributor from changing the job. Use an isolated runner without
secrets. Pytest executes project code and these checks cannot establish the correctness of every
assertion or contain arbitrary Python code.

## Limits

- Imports are resolved from the project root; a custom alias outside those in `architecture.json` (`aliases`) is not recognized.
- Go resolves an import by looking for the modules folder (`internal`) within the path, so it does not need to read `go.mod`.
- Rules beyond the configured import and design checks, such as table ownership, need separate verification.
