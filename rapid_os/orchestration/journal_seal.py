"""`rapid note seal`: signs the last entry of the journal and checks the seals (`.rapid-os/journal/seals.jsonl`).

The judgement (the statement, which entries a seal covers) is in `rapid_os.domain.journal_seal`; here are the
files, the clock and `ssh-keygen`.
"""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from rapid_os.adapters import ssh_signing
from rapid_os.core.filesystem import safe_write_text
from rapid_os.domain.journal import JournalEntry, JournalError
from rapid_os.domain.journal_seal import (
    JOURNAL_NAMESPACE,
    SEAL_CODE,
    SEAL_INPUT_CODE,
    JournalSeal,
    journal_signers,
    last_entry_of_session,
    seal_mismatch,
    seal_statement,
    sealed_through,
)
from rapid_os.domain.signing import ALLOWED_SIGNERS_FILE
from rapid_os.orchestration.journal import JOURNAL_DIR, now_utc, verified_entries

SEALS_FILE = "seals.jsonl"


def seals_path(rapid_dir: Path) -> Path:
    return Path(rapid_dir) / JOURNAL_DIR / SEALS_FILE


def read_seals(rapid_dir: Path) -> list[JournalSeal]:
    """Every seal, in order; JournalError (RAPID1465) when a line cannot be read."""
    path = seals_path(rapid_dir)
    if path.is_symlink():
        raise JournalError(f"{path} is a symlink", SEAL_CODE)
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise JournalError(f"{path} cannot be read: {exc}", SEAL_CODE) from exc
    seals = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            seals.append(JournalSeal.from_dict(json.loads(line)))
        except (ValueError, JournalError) as exc:
            raise JournalError(f"{path}:{number}: {exc}", SEAL_CODE) from exc
    return seals


def seal_journal(
    rapid_dir: Path,
    config: ssh_signing.SigningConfig,
    *,
    reason: str,
    clock: Callable[[], str] = now_utc,
) -> JournalSeal:
    """Sign the last entry of the journal with the person's key and append the seal.

    JournalError: a broken journal (RAPID1459) or seal file (RAPID1465), an empty journal or a last entry already
    sealed (RAPID1413). SigningError (RAPID1454) when ssh-keygen could not sign. Nothing is written on error."""
    entries = verified_entries(rapid_dir)
    if not entries:
        raise JournalError("the journal has no notes to seal yet", SEAL_INPUT_CODE)
    seals = read_seals(rapid_dir)
    last = entries[-1]
    if any(s.entry_id == last.id and s.entry_digest == last.content_digest for s in seals):
        raise JournalError(f"the journal is already sealed up to {last.id}", SEAL_INPUT_CODE)
    sealed_at = clock()
    statement = seal_statement(entry_id=last.id, entry_digest=last.content_digest, signer=config.principal,
                               sealed_at=sealed_at)
    signature = ssh_signing.sign(config.key, statement, JOURNAL_NAMESPACE)
    seal = JournalSeal(last.id, last.content_digest, config.principal, sealed_at, reason, signature)
    body = "".join(json.dumps(s.to_dict(), ensure_ascii=False, sort_keys=True) + "\n" for s in [*seals, seal])
    safe_write_text(seals_path(rapid_dir), body, encoding="utf-8", create_parents=True)
    return seal


@dataclass(frozen=True)
class SealCheck:
    """The seals that hold, the broken ones (with why) and whether some could not be verified here."""

    valid: tuple[JournalSeal, ...] = ()
    broken: tuple[tuple[JournalSeal, str], ...] = ()
    unverified: bool = False
    entries: tuple[JournalEntry, ...] = field(default_factory=tuple)

    def sealed(self, session_id: str) -> bool:
        """True when a seal that holds vouches for the last entry of the session (its `end` note)."""
        last = last_entry_of_session(self.entries, session_id)
        return last > 0 and sealed_through(self.valid, self.entries) >= last


def check_seals(rapid_dir: Path) -> SealCheck:
    """Each seal against the journal and `allowed_signers`. JournalError when the journal (RAPID1459) or the seal
    file (RAPID1465) cannot be read. Without ssh-keygen the signatures are not checked (`unverified`)."""
    entries = verified_entries(rapid_dir)
    seals = read_seals(rapid_dir)
    if not seals:
        return SealCheck(entries=tuple(entries))
    allowed = Path(rapid_dir) / ALLOWED_SIGNERS_FILE
    try:
        signers = journal_signers(allowed.read_text(encoding="utf-8")) if allowed.is_file() else ""
    except (OSError, UnicodeDecodeError):
        signers = ""
    can_verify = ssh_signing.find_ssh_keygen() is not None
    valid: list[JournalSeal] = []
    broken: list[tuple[JournalSeal, str]] = []
    unverified = False
    with tempfile.TemporaryDirectory(prefix="rapid-seal-") as tmp:
        signers_file = Path(tmp) / "allowed_signers"
        signers_file.write_text(signers, encoding="utf-8")
        for seal in seals:
            problem = seal_mismatch(seal, entries)
            if problem is None and not can_verify:
                unverified = True
                continue
            if problem is None and not signers:
                problem = f"there is no signer in {allowed.as_posix()} to check it against"
            if problem is None:
                problem = ssh_signing.verify(signers_file, seal.signer, seal.statement(), seal.signature,
                                             JOURNAL_NAMESPACE)
            if problem:
                broken.append((seal, problem))
            else:
                valid.append(seal)
    return SealCheck(tuple(valid), tuple(broken), unverified, tuple(entries))
