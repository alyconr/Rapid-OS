"""Shared rendering helpers for harness shortcut files."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from rapid_os.core.i18n import tr
from rapid_os.domain.shortcuts import GENERATED_MARKER, ShortcutTemplate


def yaml_string(value: str) -> str:
    """Quote a scalar so values such as `[goal]` stay plain strings in YAML."""
    return json.dumps(value, ensure_ascii=False)


def context_step(template: ShortcutTemplate, *, inline: bool) -> str:
    """Return the harness-specific "read the current state first" block.

    Only Claude Code runs `!`command`` before the prompt is sent; every other harness
    gets the same instruction as plain text. The text is in the template's language.
    """
    command = template.context_command
    if command is None:
        return ""
    language = template.language
    guidance = ""
    if template.mode or template.name == "rapid-explore":
        guidance = "\n\n" + tr("Follow the AGENT TOOLS rules for this agent and the extra guidance in "
                             "`action.instructions`. Skip tools that are unavailable.", language)
    if inline:
        return (
            tr("## Current state", language) + f"\n\n!`{command}`\n\n"
            + tr("The output above is the result of `{command}`.", language).format(command=command) + guidance
        )
    return tr("Before anything else, run `{command}` and read its output.", language).format(command=command) + guidance


def document(frontmatter: Sequence[tuple[str, str]], body: str) -> str:
    """Compose frontmatter, the generated marker (right after it) and the body."""
    lines = ["---"]
    lines.extend(f"{key}: {value}" for key, value in frontmatter)
    lines.append("---")
    return "\n".join(lines) + f"\n{GENERATED_MARKER}\n\n{body}"


def skill_frontmatter(template: ShortcutTemplate) -> list[tuple[str, str]]:
    return [
        ("name", template.name),
        ("description", yaml_string(template.description)),
    ]


def simple_skill_outputs(
    shortcuts: Iterable[ShortcutTemplate],
    root_parts: tuple[str, ...],
    *,
    with_disable_model_invocation: bool,
) -> Mapping[Path, str]:
    """Render `<root>/<name>/SKILL.md` documents (Codex, Antigravity, Cursor)."""
    outputs = {}
    for template in shortcuts:
        frontmatter = skill_frontmatter(template)
        if with_disable_model_invocation and template.disable_model_invocation:
            frontmatter.append(("disable-model-invocation", "true"))
        body = template.render_body(context_step(template, inline=False))
        outputs[Path(*root_parts, template.name, "SKILL.md")] = document(frontmatter, body)
    return outputs
