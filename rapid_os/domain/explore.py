"""`rapid explore`: a free exploration session of a prototype, around one hypothesis and a timebox.

There is no spec, no tasks, no gates and no contract: the agent builds and records what it learns
with `rapid note`. The session only keeps the question, the clock and the conclusion. Pure: no I/O.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import Iterable, Mapping, Sequence

EXPLORE_SCHEMA_VERSION = 1
EXPLORE_SESSION_CODE = "RAPID1460"
ARCHETYPE_MISMATCH_CODE = "RAPID1461"
EXPIRED_TIMEBOX_CODE = "RAPID1464"
EXPLORE_INPUT_CODE = "RAPID1413"
OUTCOMES = ("validated", "refuted", "open")
MAX_HYPOTHESIS = 500
MAX_CONCLUSION = 1500
MAX_TIMEBOX = timedelta(days=30)
_ID = re.compile(r"^E\d{3,}$")
_DURATION = re.compile(r"^\s*(\d+)\s*([mhd])\s*$", re.IGNORECASE)
_UNITS = {"m": "minutes", "h": "hours", "d": "days"}


class ExploreError(ValueError):
    def __init__(self, message: str, code: str = EXPLORE_SESSION_CODE):
        super().__init__(message)
        self.code = code


def parse_time(value: str) -> datetime:
    """An ISO-8601 time; a time without a zone is read as UTC."""
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def format_time(value: datetime) -> str:
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_timebox(value: str, now: datetime, *, base: datetime | None = None) -> str:
    """The deadline of `value`: a duration (`90m`, `48h`, `2d`) added to `base` (default `now`), or an
    ISO-8601 time. It must lie in the future and at most 30 days ahead; else ExploreError (RAPID1413)."""
    text = (value or "").strip()
    match = _DURATION.match(text)
    if match:
        amount = int(match.group(1))
        if amount <= 0:
            raise ExploreError(f"timebox '{value}' must be longer than zero", EXPLORE_INPUT_CODE)
        deadline = (base or now) + timedelta(**{_UNITS[match.group(2).lower()]: amount})
    else:
        try:
            deadline = parse_time(text)
        except ValueError as exc:
            raise ExploreError(
                f"timebox '{value}' is neither a duration (90m, 48h, 2d) nor an ISO-8601 time", EXPLORE_INPUT_CODE
            ) from exc
    if deadline <= now:
        raise ExploreError(f"timebox '{value}' ends in the past", EXPLORE_INPUT_CODE)
    if deadline - now > MAX_TIMEBOX:
        raise ExploreError(f"timebox '{value}' is longer than 30 days", EXPLORE_INPUT_CODE)
    return format_time(deadline)


def _clean(text: str, limit: int, what: str, *, required: bool = True) -> str:
    cleaned = " ".join((text or "").split())
    if required and not cleaned:
        raise ExploreError(f"the {what} is empty", EXPLORE_INPUT_CODE)
    if len(cleaned) > limit:
        raise ExploreError(f"the {what} has at most {limit} characters", EXPLORE_INPUT_CODE)
    return cleaned


@dataclass(frozen=True)
class ExploreSession:
    id: str
    hypothesis: str
    started_at: str
    start_head: str = ""
    deadline: str = ""
    ended_at: str = ""
    outcome: str = ""
    conclusion: str = ""
    # Architecture violations a note has already answered: `rule|file|import` keys.
    acknowledged: tuple[str, ...] = ()
    # The content the session last accounted for: (path, sha256) of each file changed since `start_head`, taken
    # at the start and after each note ("" for a deleted file). None: a session from before 3.6.1, which keeps
    # the modification-time check.
    noted: tuple[tuple[str, str], ...] | None = None
    # mvp and corporate (3.7): the worktree where the exploration's code lives, `../<repo>-explore-<id>` on branch
    # `rapid/explore-<id>`. "" in a prototype, which explores in the person's checkout.
    workspace_path: str = ""

    @property
    def branch(self) -> str:
        return f"rapid/explore-{self.id}" if self.workspace_path else ""

    @property
    def active(self) -> bool:
        return not self.ended_at

    def to_dict(self) -> dict:
        return {
            "schema_version": EXPLORE_SCHEMA_VERSION,
            "id": self.id,
            "hypothesis": self.hypothesis,
            "started_at": self.started_at,
            "start_head": self.start_head,
            "deadline": self.deadline,
            "ended_at": self.ended_at,
            "outcome": self.outcome,
            "conclusion": self.conclusion,
            "acknowledged": list(self.acknowledged),
            **({"noted": dict(self.noted)} if self.noted is not None else {}),
            **({"workspace_path": self.workspace_path} if self.workspace_path else {}),
        }

    @classmethod
    def from_dict(cls, data: object) -> "ExploreSession":
        if not isinstance(data, Mapping) or data.get("schema_version") != EXPLORE_SCHEMA_VERSION:
            raise ExploreError("not an exploration session of schema_version 1")
        try:
            values = {key: data.get(key, "") for key in
                      ("id", "hypothesis", "started_at", "start_head", "deadline", "ended_at", "outcome", "conclusion")}
            if not all(isinstance(v, str) for v in values.values()):
                raise TypeError("a field is not a string")
            acknowledged = data.get("acknowledged", [])
            if not isinstance(acknowledged, list) or not all(isinstance(k, str) for k in acknowledged):
                raise TypeError("acknowledged")
            noted = data.get("noted")
            if noted is not None and (not isinstance(noted, Mapping) or not all(
                    isinstance(k, str) and isinstance(v, str) for k, v in noted.items())):
                raise TypeError("noted")
            workspace_path = data.get("workspace_path", "")
            if not isinstance(workspace_path, str):
                raise TypeError("workspace_path")
            session = cls(**values, acknowledged=tuple(acknowledged),
                          noted=tuple(sorted(noted.items())) if noted is not None else None,
                          workspace_path=workspace_path)
        except TypeError as exc:
            raise ExploreError(f"an exploration session has a wrong field: {exc}") from exc
        if not _ID.match(session.id) or not session.hypothesis or not session.started_at:
            raise ExploreError(f"exploration session {session.id!r} has no id, hypothesis or start")
        if session.outcome and session.outcome not in OUTCOMES:
            raise ExploreError(f"exploration session {session.id} has an unknown outcome '{session.outcome}'")
        return session


def new_session(
    existing: Sequence[ExploreSession], *, hypothesis: str, now: datetime, start_head: str = "", timebox: str = ""
) -> ExploreSession:
    """The next session (E001, E002…). ExploreError RAPID1460 while another one is active."""
    active = [s for s in existing if s.active]
    if active:
        raise ExploreError(
            f"exploration session {active[0].id} is still active: end it with "
            "`rapid explore end --outcome validated|refuted|open` before starting another"
        )
    return ExploreSession(
        id=f"E{len(existing) + 1:03d}",
        hypothesis=_clean(hypothesis, MAX_HYPOTHESIS, "hypothesis"),
        started_at=format_time(now),
        start_head=start_head,
        deadline=parse_timebox(timebox, now) if timebox else "",
    )


def extend_session(session: ExploreSession, value: str, now: datetime) -> ExploreSession:
    """A duration is added to the current deadline (or to now, once it passed); a time replaces it."""
    base = max(parse_time(session.deadline), now) if session.deadline else now
    return replace(session, deadline=parse_timebox(value, now, base=base))


def end_session(session: ExploreSession, *, outcome: str, conclusion: str, now: datetime) -> ExploreSession:
    if outcome not in OUTCOMES:
        raise ExploreError(f"unknown outcome '{outcome}': use one of {', '.join(OUTCOMES)}", EXPLORE_INPUT_CODE)
    return replace(
        session,
        ended_at=format_time(now),
        outcome=outcome,
        conclusion=_clean(conclusion, MAX_CONCLUSION, "conclusion", required=False),
    )


def remaining(session: ExploreSession, now: datetime) -> timedelta | None:
    """Time left in the timebox (negative once it passed); None without a timebox."""
    return parse_time(session.deadline) - now if session.deadline else None


def describe_remaining(left: timedelta | None) -> str:
    if left is None:
        return "sin timebox"
    if left.total_seconds() <= 0:
        return "timebox vencido"
    minutes = int(left.total_seconds() // 60)
    days, rest = divmod(minutes, 24 * 60)
    hours, minutes = divmod(rest, 60)
    parts = [f"{days}d"] if days else []
    if hours or days:
        parts.append(f"{hours}h")
    parts.append(f"{minutes}m")
    return " ".join(parts) + " restantes"


def conclusion_note(session: ExploreSession) -> str:
    """The `learning` note `rapid explore end` adds to the journal."""
    words = {"validated": "validada", "refuted": "refutada", "open": "sin resolver"}
    text = f"Hipótesis {words[session.outcome]}: {session.hypothesis}"
    return f"{text} Conclusión: {session.conclusion}" if session.conclusion else text


@dataclass(frozen=True)
class ExploreView:
    """What `rapid next` and `rapid explore status` show in a prototype."""

    session: ExploreSession | None
    now: datetime
    unnoted_files: tuple[str, ...] = ()
    new_violations: tuple[str, ...] = ()
    client_secrets: tuple[str, ...] = ()

    @property
    def expired(self) -> bool:
        left = remaining(self.session, self.now) if self.session else None
        return left is not None and left.total_seconds() <= 0

    def instructions(self) -> str:
        if self.session is None:
            return (
                "No hay sesión de exploración activa. Arranca una con una hipótesis que se pueda contestar: "
                "rapid explore start \"<hipótesis>\" [--timebox 48h]."
            )
        lines = [f"Explora la hipótesis de {self.session.id}: {self.session.hypothesis}"]
        if self.session.workspace_path:
            lines.append(
                f"Escribe el código solo en el worktree de la exploración, {self.session.workspace_path} (rama "
                f"{self.session.branch}); sigue ejecutando rapid desde el checkout de la persona, que no cambia. "
                "Ese código no pasa a main tal cual: entra con un run."
            )
        if self.expired:
            lines.append(
                "El timebox venció: propón a la persona resumir con `rapid prototype summary` (DEMO.md), cerrar "
                "con `rapid explore end --outcome validated|refuted|open --conclusion \"...\"` o ampliarlo con "
                "`rapid explore extend <duración>`."
            )
        if self.unnoted_files:
            lines.append(
                "Hay cambios sin nota desde la última: registra lo decidido o aprendido con "
                "`rapid note <decision|learning|dead-end|debt|question> \"...\"`."
            )
        if self.new_violations:
            lines.append(
                "Hay violaciones nuevas de la arquitectura por capas: corrígelas o anótalas como `decision` o `debt`."
            )
        if self.client_secrets:
            lines.append("Hay una clave de API que el cliente puede leer (RAPID1463): muévela al backend.")
        return " ".join(lines)

    def to_dict(self) -> dict:
        left = remaining(self.session, self.now) if self.session else None
        command = (
            ["rapid", "explore", "start", "<hipótesis>"] if self.session is None
            else (["rapid", "explore", "end", "--outcome", "<validated|refuted|open>"] if self.expired else None)
        )
        return {
            "schema_version": EXPLORE_SCHEMA_VERSION,
            "action": {
                "kind": "explore",
                "instructions": self.instructions(),
                "command": command,
                "session": self.session.to_dict() if self.session else None,
                **({"workspace_path": self.session.workspace_path}
                   if self.session and self.session.workspace_path else {}),
                "remaining": describe_remaining(left) if self.session else None,
                "expired": self.expired,
                "unnoted_files": list(self.unnoted_files),
                "architecture": list(self.new_violations),
                "client_secrets": list(self.client_secrets),
            },
        }

    def lines(self) -> list[str]:
        if self.session is None:
            return ["Next: explore -> rapid explore start \"<hipótesis>\" [--timebox 48h]"]
        left = remaining(self.session, self.now)
        out = [
            f"Sesión {self.session.id}: {self.session.hypothesis}",
            f"Tiempo: {describe_remaining(left)}"
            + (f" (hasta {self.session.deadline})" if self.session.deadline else ""),
        ]
        if self.session.workspace_path:
            out.append(f"Worktree: {self.session.workspace_path} (rama {self.session.branch})")
        if self.expired:
            out.append("Next: explore -> rapid prototype summary, rapid explore end --outcome validated|refuted|open "
                       "(o rapid explore extend <duración>)")
        else:
            out.append("Next: explore -> construye y registra con rapid note")
        if self.unnoted_files:
            out.append(f"Cambios sin nota: {', '.join(self.unnoted_files[:10])}"
                       + (f" (y {len(self.unnoted_files) - 10} más)" if len(self.unnoted_files) > 10 else ""))
        for line in self.new_violations:
            out.append(f"Aviso de arquitectura: {line}")
        for line in self.client_secrets:
            out.append(f"Aviso RAPID1463: {line}")
        return out


def stop_reminder(view: ExploreView) -> str | None:
    """What the stop hook says once per turn: changes without a note, new layer violations. None: nothing."""
    if view.session is None or not (view.unnoted_files or view.new_violations):
        return None
    parts = []
    if view.unnoted_files:
        shown = ", ".join(view.unnoted_files[:5]) + ("…" if len(view.unnoted_files) > 5 else "")
        parts.append(
            f"Rapid OS: en la sesión de exploración {view.session.id} hay cambios sin nota ({shown}). Antes de "
            "terminar, registra lo decidido, aprendido o descartado con `rapid note "
            "<decision|learning|dead-end|debt|question> \"...\"` (una frase basta)."
        )
    if view.new_violations:
        parts.append(
            "Violaciones nuevas de la arquitectura por capas: " + "; ".join(view.new_violations[:3])
            + ". Corrígelas o anótalas como `decision` o `debt`."
        )
    return " ".join(parts)


def violation_key(rule: str, file: str, imported: str) -> str:
    return f"{rule}|{file}|{imported}"


def new_violations(current: Iterable[tuple[str, str]], acknowledged: Iterable[str]) -> list[str]:
    """`current` holds (key, line); the lines whose key no note has answered yet."""
    known = set(acknowledged)
    return [line for key, line in current if key not in known]
