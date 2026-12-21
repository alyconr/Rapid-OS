"""Read-only project snapshot for interactive clients. No shell calls to other Rapid commands."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from rapid_os import __version__
from rapid_os.adapters.eval_registry import EvalRegistry
from rapid_os.adapters.run_registry import RunRegistry
from rapid_os.adapters.spec_registry import SpecRegistry
from rapid_os.core.i18n import current_language, tr
from rapid_os.domain.explore import conclusion_note, parse_time
from rapid_os.orchestration.explore import explore_view, list_sessions
from rapid_os.orchestration.journal import verified_entries
from rapid_os.orchestration.git import person_actions, run_git
from rapid_os.orchestration.lifecycle import execute_next, finished_run_session
from rapid_os.orchestration.progress import (
    RunView, active_run_status, evidence_result, last_run_id, read_run_view, strength_payload, view_progress,
)
from rapid_os.orchestration.session import get_session_file_path, load_session
from rapid_os.orchestration.workspace import foreign_worktree_message, resolve_workspace_cwd


def _closure(rapid_dir: Path, view: RunView) -> dict:
    for path in (rapid_dir / "runs" / view.run_id / "closure.json", rapid_dir / "scratch" / "fresh-session.json"):
        try:
            if path.is_symlink() or path.parent.is_symlink():
                continue
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict) or record.get("run_id") != view.run_id:
                continue
            if path.name == "closure.json" and record.get("state") != view.state.content_digest:
                continue
            stamp = record.get("ended_at" if path.name == "closure.json" else "finished_at")
            if isinstance(stamp, str):
                return {"ended_at": parse_time(stamp), "bugfix": record.get("bugfix") if path.name == "closure.json" else None}
        except (OSError, ValueError):
            continue
    return {}


def _history(result, rapid_dir, view, active):
    sessions = list_sessions(rapid_dir)
    live = next((s for s in sessions if s.active), None)
    last = next((s for s in reversed(sessions) if not s.active), None)
    if last:
        result["last_exploration"] = last.to_dict()
    result["last_activity"] = "run" if view else None
    if active:
        return
    if live or last:
        target = live or last
        if not live and view:
            ended = _closure(rapid_dir, view).get("ended_at")
            if ended is None:
                # Legacy runs without a finish marker have no timestamp in RunState.
                path = rapid_dir / "runs" / view.run_id / "states" / f"{view.state.revision:04d}.json"
                if not path.is_file():
                    return
                ended = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
            # Explore stores seconds. A close in the same second must not disappear.
            if ended.replace(microsecond=0) > parse_time(last.ended_at):
                return
        result["last_activity"] = "exploration"
        entries = [n for n in verified_entries(rapid_dir) if n.session_id == target.id]
        conclusion = None if live else next((n.id for n in reversed(entries)
            if n.kind == "learning" and n.text == conclusion_note(target) and n.created_at == target.ended_at), None)
        counts = Counter("conclusion" if n.id == conclusion else n.kind for n in entries)
        result["exploration_journal"] = {
            "session_id": target.id, "total": len(entries), "counts": dict(counts), "conclusion_id": conclusion,
            "entries": [{"id": n.id, "kind": n.kind, "text": n.text, "author": n.author,
                         "created_at": n.created_at, "files": list(n.files)} for n in entries[-50:]],
        }
        workspace = Path(target.workspace_path) if target.workspace_path else None
        result["exploration_workspace"] = {
            "branch": target.branch, "available": workspace.is_dir() if workspace else True,
        }
    return live


def _spec_details(root: Path, rapid_dir: Path, view: RunView, session) -> dict:
    contract = view.contract
    revision = SpecRegistry(root, rapid_dir).get_revision(contract.spec_id, contract.spec_revision)
    spec = {
        "id": revision.spec_id, "revision": revision.revision, "title": revision.title,
        "objective": revision.business_objective, "problem": revision.problem_statement,
        "acceptance_criteria": list(revision.acceptance_criteria),
        "business_rules": list(revision.business_rules),
    }
    if revision.findings:
        spec["findings"] = [item.to_dict() for item in revision.findings]
    if getattr(revision.mode, "value", revision.mode) == "refactor":
        from rapid_os.orchestration.conductor import refactor_counts, test_command_mismatch

        counts = refactor_counts(contract, view.evidence)
        spec["refactor"] = {
            "baseline_passed": counts[0] if counts else None,
            "latest_passed": counts[1] if counts else None,
            "command_mismatch": bool(test_command_mismatch(contract, view.evidence)),
        }
    if revision.root_cause:
        from rapid_os.orchestration.reproduction import REPRODUCTION_LABEL, bugfix_handover

        if session:
            spec["bugfix"] = bugfix_handover(
                rapid_dir, revision.root_cause, view.evidence,
                cwd=resolve_workspace_cwd(root, rapid_dir), session=session,
            )
        else:
            # The current working tree may already belong to another story.
            spec["bugfix"] = {
                "root_cause": {**revision.root_cause.to_dict(), "location": revision.root_cause.location},
                "reproduction_holds": next((ev.id for ev in reversed(view.evidence)
                                            if (ev.payload or {}).get("label") == REPRODUCTION_LABEL), None),
            }
            saved = _closure(rapid_dir, view).get("bugfix")
            if isinstance(saved, dict):
                for key in ("additional_defenses", "touches_root_cause", "reproduction_accepted"):
                    if key in saved:
                        spec["bugfix"][key] = saved[key]
    if revision.deploy_plan:
        from rapid_os.orchestration.deploy import deploy_handover

        spec["deploy"] = deploy_handover(revision.deploy_plan)
    return spec


def _branch(root: Path) -> str | None:
    """The checked out branch, or None in a detached HEAD, outside git or without git."""
    try:
        result = run_git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    except OSError:
        return None
    return result.stdout.strip() or None if result.returncode == 0 else None


def _ended_without_verdict(root: Path, rapid_dir: Path, view: RunView, progress) -> tuple[dict, dict] | None:
    """What a cancelled or failed run recorded. An old one whose spec is gone keeps its plain progress."""
    try:
        contract = view.contract
        mode = SpecRegistry(root, rapid_dir).get_revision(contract.spec_id, contract.spec_revision).mode
        status = active_run_status(view, getattr(mode, "value", mode), progress, None,
                                   strength_payload(contract, view.evidence))
        return status, _spec_details(root, rapid_dir, view, None)
    except Exception:
        return None


def full_status(root: Path, rapid_dir: Path, templates: Path, archetype: Callable[[], str]) -> dict:
    """Keep valid partial data, but never recommend an action on a failed read."""
    result = {
        "schema_version": 1, "version": __version__, "language": current_language(),
        "project": {"name": root.name, "initialized": rapid_dir.is_dir()},
        "session": None, "run": None, "last_run": None, "spec": None, "evidence": [],
        "exploration": None, "next_action": None, "awaiting_human": [], "person_actions": [],
        "diagnostics": [], "last_exploration": None, "last_activity": None,
        "exploration_journal": None, "exploration_workspace": None,
    }
    try:
        foreign = foreign_worktree_message(root)
        if foreign:
            result["diagnostics"].append({"code": "RAPID1450", "message": foreign})
            return result
        if not rapid_dir.is_dir():
            return result
        result["project"]["archetype"] = archetype()
        result["project"]["branch"] = _branch(root)
        result["person_actions"] = person_actions(root)
        session = load_session(rapid_dir)
        if session is None and get_session_file_path(rapid_dir).exists():
            result["diagnostics"].append({"code": "RAPID1304", "message": tr("Cannot read the active session.")})
            return result
        registry = RunRegistry(root, rapid_dir)
        active = session and session.active_run_id
        run_id = active or last_run_id(registry, rapid_dir)
        view = None
        if run_id:
            view = read_run_view(root, rapid_dir, registry, run_id)
            progress = view_progress(view)
            if active:
                result["session"] = session.to_dict()
                strength = None if view.evidence_error else strength_payload(view.contract, view.evidence)
                result["run"] = active_run_status(view, session.mode, progress, None, strength)
            else:
                result["last_run"] = progress
            if view.evidence_error or view.report is None:
                result["diagnostics"].append({
                    "code": "evidence" if view.evidence_error else "evaluation",
                    "message": view.evidence_error or view.evaluation_error or "unverified",
                })
                return result
            result["evidence"] = [
                {"id": ev.id, "kind": ev.kind.value, "summary": ev.summary, "result": evidence_result(ev),
                 "task_ids": list(ev.task_ids), "gate_ids": list(ev.gate_ids),
                 **({key: ev.payload[key] for key in ("passed", "failed", "skipped") if key in (ev.payload or {})}
                    if ev.kind.value == "test_result" else {})}
                for ev in view.evidence
            ]
            if active:
                result["run"]["last_verdict"] = EvalRegistry(root, rapid_dir).snapshot_verdict(
                    view.contract, view.evidence
                )
                result["spec"] = _spec_details(root, rapid_dir, view, session)

        live = _history(result, rapid_dir, view, active)
        if not active and (result["project"]["archetype"] == "prototype" or live):
            action = explore_view(root, rapid_dir).to_dict()["action"]
            result["exploration"] = action["session"]
            result["next_action"] = action
            return result

        current = session
        if not active and view:
            current = finished_run_session(root, rapid_dir, view=view)
            if current:
                result["spec"] = _spec_details(root, rapid_dir, view, None)
                result["last_run"].update(active_run_status(
                    # The next action may already describe another story.
                    view, current.mode, progress, view.report.verdict.value,
                    strength_payload(view.contract, view.evidence),
                ))
            else:
                ended = _ended_without_verdict(root, rapid_dir, view, progress)
                if ended:
                    result["last_run"].update(ended[0])
                    result["spec"] = ended[1]
        _, action = execute_next(root, rapid_dir, templates_dir=templates, snapshot=(current, view))
        data = action.to_dict()
        result["next_action"] = data.pop("action")
        for key in ("awaiting_human", "missing", "progress", "outcome", "notes"):
            if key in data:
                result[key] = data[key]
    except Exception as exc:
        # A partially written or invalid project must not make a dashboard invent a next step.
        result["next_action"] = None
        result["diagnostics"].append({"code": str(getattr(exc, "code", "snapshot")), "message": str(exc)})
    return result
