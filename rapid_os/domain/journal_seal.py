"""Seals of the journal (`rapid note seal`): the person's SSH signature over the digest of the last entry.

The journal is a chain (each entry carries the digest of the one before it), so signing the `content_digest` of
the last entry vouches for every entry up to it. A seal never changes the journal: it is a line of its own in
`.rapid-os/journal/seals.jsonl`. A seal whose entry is gone or changed, or whose signature does not verify against
`.rapid-os/allowed_signers`, is broken (RAPID1465). Pure: no I/O.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from rapid_os.domain.journal import JournalEntry, JournalError
from rapid_os.domain.signing import SIGNATURE_PREFIX, parse_allowed_signers

# `ssh-keygen -n`: a seal does not verify as an approval, nor an approval as a seal.
JOURNAL_NAMESPACE = "rapid-os-journal"
SEAL_STATEMENT_VERSION = "rapid-os-journal-seal/1"
SEAL_SCHEMA_VERSION = 1
SEAL_CODE = "RAPID1465"
UNSEALED_CODE = "RAPID1466"
SEAL_INPUT_CODE = "RAPID1413"
REASONS = ("note seal", "prototype graduate")
_ID = re.compile(r"^N\d{3,}$")


@dataclass(frozen=True)
class JournalSeal:
    entry_id: str
    entry_digest: str
    signer: str
    sealed_at: str
    reason: str
    signature: str

    def statement(self) -> bytes:
        return seal_statement(entry_id=self.entry_id, entry_digest=self.entry_digest, signer=self.signer,
                              sealed_at=self.sealed_at)

    def to_dict(self) -> dict:
        return {
            "schema_version": SEAL_SCHEMA_VERSION,
            "entry_id": self.entry_id,
            "entry_digest": self.entry_digest,
            "signer": self.signer,
            "sealed_at": self.sealed_at,
            "reason": self.reason,
            "signature": self.signature,
        }

    @classmethod
    def from_dict(cls, data: object) -> "JournalSeal":
        if not isinstance(data, Mapping) or data.get("schema_version") != SEAL_SCHEMA_VERSION:
            raise JournalError("a line is not a journal seal of schema_version 1", SEAL_CODE)
        values = {}
        for key in ("entry_id", "entry_digest", "signer", "sealed_at", "reason", "signature"):
            value = data.get(key)
            if not isinstance(value, str) or not value:
                raise JournalError(f"a seal has a missing or wrong field: {key}", SEAL_CODE)
            values[key] = value
        if not _ID.match(values["entry_id"]):
            raise JournalError(f"a seal names an unknown entry id {values['entry_id']!r}", SEAL_CODE)
        return cls(**values)


def seal_statement(*, entry_id: str, entry_digest: str, signer: str, sealed_at: str) -> bytes:
    """The bytes `rapid note seal` signs: canonical JSON, so the same seal always gives the same bytes."""
    statement = {
        "statement": SEAL_STATEMENT_VERSION,
        "entry_id": entry_id,
        "entry_digest": entry_digest,
        "signer": signer,
        "sealed_at": sealed_at,
    }
    return json.dumps(statement, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def journal_signers(allowed_signers_text: str) -> str:
    """The signers of `allowed_signers`, as `ssh-keygen -Y verify` needs them for a seal.

    `rapid signing setup` writes each key for approvals only (`namespaces="rapid-os-approval"`). A key the project
    trusts for its approvals is trusted for its journal too: the same principal and key, for this namespace."""
    return "".join(
        f'{s.principal} namespaces="{JOURNAL_NAMESPACE}" {s.key.to_text()}\n'
        for s in parse_allowed_signers(allowed_signers_text)
    )


def seal_mismatch(seal: JournalSeal, entries: Sequence[JournalEntry]) -> str | None:
    """Why a seal does not match the journal (its entry is gone or changed), or None."""
    if not seal.signature.startswith(SIGNATURE_PREFIX):
        return "its signature is not an SSH signature"
    entry = next((e for e in entries if e.id == seal.entry_id), None)
    if entry is None:
        return f"the journal has no entry {seal.entry_id}"
    if entry.content_digest != seal.entry_digest:
        return f"entry {seal.entry_id} is not the one that was sealed"
    return None


def sealed_through(seals: Sequence[JournalSeal], entries: Sequence[JournalEntry]) -> int:
    """How many entries, from the first, a seal vouches for (0 when none): the furthest entry of `seals`."""
    position = {entry.id: index for index, entry in enumerate(entries, start=1)}
    return max((position.get(seal.entry_id, 0) for seal in seals), default=0)


def last_entry_of_session(entries: Sequence[JournalEntry], session_id: str) -> int:
    """The position (from 1) of the last entry of an exploration session, or 0 when it has none."""
    return max((index for index, entry in enumerate(entries, start=1) if entry.session_id == session_id), default=0)
