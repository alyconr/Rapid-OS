# ARCHITECTURE: LAYERED MONOLITH

This project is a prototype and starts as a layered monolith: the stack's layers appear once, without modules. Rapid OS checks it with `rapid arch check`, but during the prototype it only warns and never blocks.

The responsibilities are the same in every language: **entry** (HTTP, events), **application** (use cases), **domain** (rules without a framework) and **infrastructure** (persistence and adapters). What changes is the name of the folder or package; it is in «Structure per stack», below.

## Layers

- entry: HTTP, events and input and output schemas;
- application: use cases;
- domain: entities, rules and invariants. No web framework or ORM;
- infrastructure: repositories, ORM and adapters of external systems.

## Direction of dependencies

- entry -> application -> domain.
- infrastructure -> application and domain.
- The domain imports nothing from the other layers, and no web framework, ORM or external client library.

## shared/

- `shared/` is a minimal core: configuration, database session and base errors.
- `shared/` imports no layer.

## In a prototype

- The logic goes in the domain and the framework in the entry and the infrastructure: that way the prototype can graduate without being rewritten.
- If a layer gets in the way of testing the hypothesis, skip it and note it with `rapid note debt "..."`. If you break a direction of dependencies, note why with `rapid note decision "..."`.

## Why this shape

- A prototype needs to move fast: separating by layers costs little and avoids mixing the framework with the rules.
- The modules by business capability come later: when the prototype graduates to `mvp`, Rapid OS proposes migrating to a modular monolith with `rapid setup set architecture-style modular` and a `/rapid-refactor` run.

## Structure per stack

## Verification

- Run `rapid arch check` before you consider a step done, and note what does not comply.
- The machine-readable rule is in `.rapid-os/standards/architecture.json`. Never edit it to make a check pass: change the code or ask the person to change the rule.
