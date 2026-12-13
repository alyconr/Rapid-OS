"""Where each component of a project lives: the project root or a folder of its own.

One rule, used by the architecture rules, the test command of each component and the security workflow's
folders, so the three always agree:

- A backend and a frontend that are different stacks live in `backend/` and `frontend/`. One stack that covers
  both (Next.js, Nuxt, SvelteKit, Rails...) or a project with only one of them stays at the root.
- With a mobile app beside other code, every component gets its own folder: `mobile/`, `backend/`,
  `frontend/`, and `web/` for a stack that is the backend and the frontend at once.

A BaaS provider is not code of the project: its folders (`supabase/`, `functions/`) stay at the root."""

from __future__ import annotations

from typing import Mapping

# Components whose code lives in the repository and may need a folder of its own.
CODE_COMPONENTS = ("backend", "frontend", "mobile", "desktop")
# The folder of a stack that fills the backend and the frontend, when a mobile app sits beside it.
WEB_FOLDER = "web"


def component_roots(stacks: Mapping[str, str | None]) -> dict[str, str]:
    """`{component: root}` for the code components of `stacks` (`""` is the project root).

    `stacks` maps a component to its stack id; components without a stack, and any component that is not code
    (`baas`, `docs`), are left out."""
    code = {c: s for c, s in stacks.items() if c in CODE_COMPONENTS and s}
    if len(code) > 1 and ("mobile" in code or "desktop" in code):
        roots = {c: c for c in ("mobile", "desktop") if c in code}
        if code.get("backend") and code.get("backend") == code.get("frontend"):
            roots["backend"] = roots["frontend"] = WEB_FOLDER
        else:
            for component in ("backend", "frontend"):
                if component in code:
                    roots[component] = component
        return roots
    separate = len(code) == 2 and len(set(code.values())) == 2
    return {component: component if separate else "" for component in code}
