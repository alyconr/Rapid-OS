# 🧪 PROTOTYPE CODING RULES (EXPLORATION FIRST)

## PHILOSOPHY
- **Learn fast:** the goal is to answer the hypothesis (does X work with Y?), not to ship a product.
- **Discover as you go:** decide the implementation step by step; small steps that run beat big plans.
- **Record what you learn:** every decision, finding, dead end and shortcut goes in the journal (`rapid note decision|learning|dead-end|debt|question "..."`). The journal is what survives the prototype.

## STANDARDS
1. **Testing:** follow the session strategy. With `tdd`, write a failing example for each domain rule, run it, implement the smallest fix and rerun before refactoring. With `off`, test when useful. Record skipped checks as debt. File changes alone cannot establish red → green.
2. **Architecture:** a layered monolith (see `architecture.md`): logic in the domain layer, the framework in the entry and infrastructure layers. If a layer gets in the way of the hypothesis, skip it and record it as `debt`. `rapid arch check` only warns.
3. **Shortcuts:** allowed, but never silent: a hard-coded value, a skipped validation or a fake integration is a `debt` note.
4. **Dependencies:** pin them in a committed lockfile.

## SECURITY FLOOR (never relaxed)
- No secrets in the repository: keys go in `.env` (ignored by git) or in the platform's secret store.
- No API keys (AI models, payments, cloud) in frontend, mobile or desktop code or in public variables (`NEXT_PUBLIC_*`, `VITE_*`, `EXPO_PUBLIC_*`...): call those services from the backend or from a provider function.
- Fake data only: no real personal or customer data, no copies of production databases.
- No production: a prototype is deployed only as a demo, never against production accounts, databases or stores.
