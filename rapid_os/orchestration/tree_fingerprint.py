"""A fingerprint of the working tree, to notice code that changed after the last verification.

Every `rapid check` records one when it ends. `rapid next` (before asking for approval), `rapid approve`
and `rapid finish` compare the tree with the one the last `gate.tests` check saw: if a test was deleted or a
file edited in between, nothing verified that code, so they ask for a new check and name the files. In a run
of ruleset 3 a test evidence without a readable tree counts as unverified too. `rapid approve` records the
tree it approved, and `rapid finish` refuses to end a run whose code changed after that approval.

The fingerprint is the set of files that differ from `HEAD` (tracked changes, deletions and untracked files,
excluding Rapid records, the generated journal and tool artifacts) with the SHA-256 of each one. The map is kept in
`.rapid-os/scratch/trees/<run>/<digest>.json` (not versioned); the digest goes in the evidence.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from rapid_os.core.filesystem import safe_write_text
from rapid_os.domain.file_changes import content_digest, is_tool_artifact, normalize_path
from rapid_os.orchestration.git import run_git
from rapid_os.orchestration.journal import is_project_record
from rapid_os.core.i18n import tr

MISSING = "<missing>"  # a tracked file that was deleted
TREES_DIR = ("scratch", "trees")


def working_tree_snapshot(cwd: Path | str) -> dict[str, str] | None:
    """`{path: sha256}` of the files that differ from HEAD, or None when git cannot answer."""
    root = Path(cwd)
    try:
        has_head = run_git(root, "rev-parse", "--verify", "-q", "HEAD").returncode == 0
        tracked = run_git(root, "diff", "HEAD", "--name-only") if has_head else run_git(root, "ls-files")
        untracked = run_git(root, "ls-files", "--others", "--exclude-standard")
    except Exception:
        return None
    if tracked.returncode != 0 or untracked.returncode != 0:
        return None
    paths = {normalize_path(line) for line in tracked.stdout.splitlines() + untracked.stdout.splitlines()}
    snapshot: dict[str, str] = {}
    for path in sorted(p for p in paths if p):
        if is_project_record(root, path) or is_tool_artifact(path):
            continue
        target = root / path
        try:
            snapshot[path] = content_digest(target.read_bytes()) if target.is_file() else MISSING
        except OSError:
            snapshot[path] = MISSING
    return snapshot


def digest(snapshot: Mapping[str, str]) -> str:
    body = "\n".join(f"{path}\0{sha}" for path, sha in sorted(snapshot.items()))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _tree_file(rapid_dir: Path | str, run_id: str, tree_digest: str) -> Path:
    return Path(rapid_dir, *TREES_DIR, run_id, f"{tree_digest}.json")


def discard_snapshots(rapid_dir: Path | str, run_id: str) -> None:
    """Remove the run's snapshots: only an open run compares against them (H-35)."""
    import shutil

    shutil.rmtree(Path(rapid_dir, *TREES_DIR, run_id), ignore_errors=True)


def save_snapshot(rapid_dir: Path | str, run_id: str, snapshot: Mapping[str, str]) -> str:
    """Store the map under its digest and return the digest."""
    tree_digest = digest(snapshot)
    safe_write_text(
        _tree_file(rapid_dir, run_id, tree_digest),
        json.dumps(dict(sorted(snapshot.items())), indent=0),
        encoding="utf-8",
        allow_overwrite=True,
        create_parents=True,
    )
    return tree_digest


def load_snapshot(rapid_dir: Path | str, run_id: str, tree_digest: str) -> dict[str, str] | None:
    try:
        data = json.loads(_tree_file(rapid_dir, run_id, tree_digest).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def changed_files(before: Mapping[str, str], after: Mapping[str, str]) -> list[str]:
    """Files added, removed or edited between two fingerprints."""
    return sorted(path for path in set(before) | set(after) if before.get(path) != after.get(path))


def _shown(files: Sequence[str]) -> str:
    return ", ".join(files[:8]) + (tr(" (+{value} more)").format(value=len(files) - 8) if len(files) > 8 else "")


@dataclass(frozen=True)
class StaleVerification:
    """The tree is not the one `gate.tests` was last checked on, or which tree that was cannot be told."""

    files: tuple[str, ...]
    gate_id: str
    command: tuple[str, ...] | None
    # Ruleset 3: the last test evidence has no readable tree, so nothing says what it verified.
    unverifiable: bool = False

    def message(self, code: str = "RAPID1423") -> str:
        # Without argv `rapid check` runs the configured test_command: nothing to quote in the agent's shell (H-61).
        how = (
            f"`rapid check --gate {self.gate_id}`"
            if self.command
            else tr("`rapid check --gate {gate_id}` (configure the test command first)").format(gate_id=self.gate_id)
        )
        if self.unverifiable:
            return (
                tr("RAPID1434 The last evidence of {gate_id} does not say which working tree it verified (it did not store `tree` or its snapshot cannot be read): the current code counts as unverified. Run {how} again and repeat the command.").format(gate_id=self.gate_id, how=how)
            )
        return (
            tr("{code} The code changed since the last check of {gate_id}: {value}. Nothing verified those changes. Run {how} again and repeat the command.").format(code=code, gate_id=self.gate_id, value=_shown(self.files), how=how)
        )


@dataclass(frozen=True)
class StaleApproval:
    """The tree changed after a person approved `gate_id` with `rapid approve` (ruleset 3)."""

    files: tuple[str, ...]
    gate_id: str
    unverifiable: bool = False

    def message(self) -> str:
        what = (
            tr("the approval did not store the tree that was approved (or its snapshot cannot be read)")
            if self.unverifiable
            else tr("the code changed since it was approved: {value}").format(value=_shown(self.files))
        )
        return (
            tr("RAPID1433 {value}{value2}. Nobody approved the code that would finish the run. Run the test check again (`rapid next` gives the command) and ask the person for another approval with `rapid approve {gate_id}` in their terminal; then repeat `rapid finish`.").format(value=what[0].upper(), value2=what[1:], gate_id=self.gate_id)
        )


def stale_approval(
    rapid_dir: Path | str,
    cwd: Path | str,
    run_id: str,
    human_gate_ids: Sequence[str],
    evidence: Sequence,
) -> StaleApproval | None:
    """The first human gate whose last `rapid approve` saw another tree than the current one (None when none)."""
    now = None
    for gate_id in human_gate_ids:
        approvals = [
            item for item in evidence
            if item.kind.value == "review" and gate_id in item.gate_ids
            and item.payload.get("via") == "rapid:approve" and item.payload.get("outcome") == "approved"
        ]
        if not approvals:
            continue
        last = approvals[-1]
        before = load_snapshot(rapid_dir, run_id, str(last.payload["tree"])) if last.payload.get("tree") else None
        if now is None:
            now = working_tree_snapshot(cwd)
        if before is None or now is None:
            return StaleApproval((), gate_id, unverifiable=True)
        changed = changed_files(before, now)
        if changed:
            return StaleApproval(tuple(changed), gate_id)
    return None


def stale_verification(
    rapid_dir: Path | str,
    cwd: Path | str,
    run_id: str,
    test_gate_ids: Sequence[str],
    evidence: Sequence,
    test_command: Sequence[str] | None = None,
    *,
    strict: bool = False,
) -> StaleVerification | None:
    """None when the tree is the one the last `gate.tests` check saw.

    Without `strict` (runs before ruleset 3) also None when that cannot be told: no such check, a check that
    predates the fingerprint, or git cannot answer. With `strict` the last test evidence must carry a tree that
    can be read and compared; otherwise the result is `unverifiable` (fail closed)."""
    last = None
    for item in evidence:
        if item.kind.value in ("test_result", "command_result") and set(item.gate_ids) & set(test_gate_ids):
            if item.payload.get("expectation") != "fail" and (strict or item.payload.get("tree")):
                last = item
    if last is None:
        return None
    gate_id = next(g for g in last.gate_ids if g in test_gate_ids)
    command = tuple(test_command) if test_command else None
    before = load_snapshot(rapid_dir, run_id, str(last.payload["tree"])) if last.payload.get("tree") else None
    now = working_tree_snapshot(cwd)
    if before is None or now is None:
        return StaleVerification((), gate_id, command, unverifiable=True) if strict else None
    changed = changed_files(before, now)
    if not changed:
        return None
    return StaleVerification(tuple(changed), gate_id, command)
