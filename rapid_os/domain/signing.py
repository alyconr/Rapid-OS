"""Approvals signed with the person's SSH key: the statement, `allowed_signers`, and the review fields.

Pure logic. `rapid_os.adapters.ssh_signing` runs `ssh-keygen -Y sign|verify` on what this module builds.

What a signature covers: `rapid approve` signs a statement made only of what the review record itself carries
(run, contract, gate, decision, reviewer, reason, approved tree) and the `evidence_set_digest` of the records
before it. So rewriting an earlier record, or the review, makes the signature fail (RAPID1454).
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

# `ssh-keygen -n`: a signature made for another purpose (git commits use "git") does not verify here.
APPROVAL_NAMESPACE = "rapid-os-approval"
ALLOWED_SIGNERS_FILE = "allowed_signers"
STATEMENT_VERSION = "rapid-os-approval/1"

SIGNING_SETUP_CODE = "RAPID1453"
SIGNATURE_CODE = "RAPID1454"
ALLOWED_SIGNERS_CHANGED_CODE = "RAPID1455"

SIGNATURE_PREFIX = "-----BEGIN SSH SIGNATURE-----"
# The private keys `rapid signing setup` looks for when --key is not given, in this order.
DEFAULT_KEY_NAMES = ("id_ed25519", "id_ecdsa", "id_ed25519_sk", "id_ecdsa_sk")
_KEY_TYPE_RE = re.compile(r"^(ssh-ed25519|ecdsa-sha2-nistp(256|384|521)|sk-ssh-ed25519@openssh\.com|"
                          r"sk-ecdsa-sha2-nistp256@openssh\.com|ssh-rsa)$")
_BASE64_RE = re.compile(r"^[A-Za-z0-9+/]+={0,2}$")
_PRINCIPAL_RE = re.compile(r"^[^\s\"',*?!]+$")


class SigningError(ValueError):
    def __init__(self, message: str, code: str = SIGNING_SETUP_CODE):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class PublicKey:
    key_type: str
    base64: str

    def to_text(self) -> str:
        return f"{self.key_type} {self.base64}"


@dataclass(frozen=True)
class AllowedSigner:
    principal: str
    key: PublicKey


def parse_public_key(text: str) -> PublicKey:
    """`<type> <base64> [comment]`, the first line of a `.pub` file."""
    parts = text.strip().split()
    if len(parts) < 2 or not _KEY_TYPE_RE.match(parts[0]) or not _BASE64_RE.match(parts[1]):
        raise SigningError("It is not an OpenSSH public key (expected '<type> <base64> [comment]').")
    return PublicKey(parts[0], parts[1])


def validate_principal(principal: str) -> str:
    value = (principal or "").strip()
    if not value or not _PRINCIPAL_RE.match(value):
        raise SigningError(
            f"'{principal}' cannot be a principal of allowed_signers: use an email without spaces, quotes, "
            "commas or wildcards (for example the one of `git config user.email`)."
        )
    return value


def allowed_signers_line(principal: str, key: PublicKey) -> str:
    """One line of `allowed_signers` (ssh-keygen ALLOWED SIGNERS), valid only for approvals."""
    return f'{validate_principal(principal)} namespaces="{APPROVAL_NAMESPACE}" {key.to_text()}'


def parse_allowed_signers(text: str) -> list[AllowedSigner]:
    """The signers in an `allowed_signers` file; comments, blank lines and lines it cannot read are skipped."""
    signers: list[AllowedSigner] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        principal = parts[0]
        rest = [part for part in parts[1:] if not part.startswith(("namespaces=", "valid-after=", "valid-before=",
                                                                     "cert-authority"))]
        try:
            signers.append(AllowedSigner(principal, parse_public_key(" ".join(rest[:2]))))
        except SigningError:
            continue
    return signers


def add_allowed_signer(text: str, principal: str, key: PublicKey) -> tuple[str, bool]:
    """`text` with the line for this principal and key; False when it was already there."""
    if any(s.principal == principal and s.key == key for s in parse_allowed_signers(text)):
        return text, False
    body = text if not text or text.endswith("\n") else text + "\n"
    return body + allowed_signers_line(principal, key) + "\n", True


def approval_statement(
    *,
    run_id: str,
    contract_digest: str,
    gate_id: str,
    outcome: str,
    reviewer: str,
    reason: str | None,
    tree: str | None,
    evidence_set_digest: str,
) -> bytes:
    """The bytes `rapid approve` signs: canonical JSON, so the same decision always gives the same bytes."""
    statement = {
        "statement": STATEMENT_VERSION,
        "run_id": run_id,
        "contract_digest": contract_digest,
        "gate_id": gate_id,
        "outcome": outcome,
        "reviewer": reviewer,
        "reason": reason or "",
        "tree": tree or "",
        "evidence_set_digest": evidence_set_digest,
    }
    return json.dumps(statement, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def review_statement(record, evidence_set_digest: str) -> bytes:
    """The statement a signed review record carries, rebuilt from the record (see `approval_statement`)."""
    payload: Mapping[str, object] = record.payload
    return approval_statement(
        run_id=record.run_id,
        contract_digest=record.contract_digest,
        gate_id=record.gate_ids[0] if record.gate_ids else "",
        outcome=str(payload.get("outcome", "")),
        reviewer=str(payload.get("reviewer", "")),
        reason=payload.get("reason") if isinstance(payload.get("reason"), str) else None,  # type: ignore[arg-type]
        tree=payload.get("tree") if isinstance(payload.get("tree"), str) else None,  # type: ignore[arg-type]
        evidence_set_digest=evidence_set_digest,
    )


def is_signed(record) -> bool:
    return isinstance(record.payload.get("signature"), str)


def approvals_to_verify(records: Sequence) -> list[tuple[int, object]]:
    """`(index, record)` of every review written by `rapid approve`, in order."""
    from rapid_os.domain.evals import APPROVE_VIA
    from rapid_os.domain.evidence import EvidenceKind

    return [
        (index, record)
        for index, record in enumerate(records)
        if record.kind == EvidenceKind.REVIEW and record.payload.get("via") == APPROVE_VIA
    ]
