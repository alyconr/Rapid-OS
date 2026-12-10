# ARCHITECTURE: MODULAR MONOLITH

This is a rule, not a suggestion. All new code follows it. Rapid OS checks it in every run with `rapid arch check` (gate `gate.architecture`).

The responsibilities are the same in every language: **entry** (HTTP, events), **application** (use cases and ports), **domain** (rules without a framework), **infrastructure** (persistence and adapters) and the **public contract** of the module. What changes is the name of the folder or package and the mechanism that makes the contract public; both are in «Structure per stack», below.

## Modules by business capability

- Organize the system in **modules by business capability** (for example: appointments, payments, workshops), never in global layers (`controllers/`, `services/`, `models/` at the root).
- A module is a capability the business would name without talking about technology. If you hesitate between two modules, it is one until there is a reason to split them.

## Structure of each module

Each module has exactly these pieces, with the names of your stack:

- entry: HTTP, events and input and output schemas;
- application: use cases. The ports (interfaces) live here if the module is hexagonal;
- domain: entities, rules and invariants. No web framework or ORM;
- infrastructure: repositories, ORM and adapters of external systems;
- a **single public entry**: the only thing other modules may use.

## Direction of dependencies

- entry -> application -> domain.
- infrastructure -> application and domain (it implements the ports).
- The domain imports nothing from the other layers, and no web framework, ORM or external client library.
- The public entry exposes what the module offers and may use the layers of its own module.

## Between modules

- A module uses only the **public entry** of another module. Never its layers.
- Each module **owns its tables**: another module does not read or write them directly. If it needs that data, it asks through the public entry.

## shared/

- `shared/` is a minimal core: configuration, database session and base errors.
- `shared/` imports no module. If something in `shared/` starts depending on a module, that code belongs to a module.

## When a module is hexagonal

Use ports and adapters (the ports in the application layer, the adapters in the infrastructure layer) when the module:

- integrates an external system (payments, messaging, AI, email);
- has a domain with complex rules that must be tested without infrastructure;
- or is expected to change provider.

A simple CRUD does not need hexagonal: a direct repository in infrastructure and simple use cases in application.

## Why this shape

- It does not start with microservices: a modular monolith gives the same boundaries with a single deployment, and a module with its public entry and its own tables can be extracted later if needed.
- It does not use global layers: they force you to touch the whole root for each change, and the later migration to modules is costly; starting with modules avoids that migration.

## Structure per stack

## Verification

- Run `rapid arch check` before you consider a task done. Report each violation with file, line, import and rule.
- The machine-readable rule is in `.rapid-os/standards/architecture.json`. Never disable or edit `.rapid-os/standards/architecture.json` to make a check pass: change the code or ask the person to change the rule.
- An existing project is not migrated all at once: the rule applies to new code, inside the modules folder. The migration is done with `/rapid-refactor`.
