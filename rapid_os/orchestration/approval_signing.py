"""When `rapid approve` signs, and what `rapid finish` checks of the signed approvals.

- `corporate` projects: every approval is signed. `rapid approve` without `rapid signing setup` fails (RAPID1453),
  and `rapid finish` refuses an approval that is not signed or whose signature does not verify (RAPID1454).
- `mvp` projects: an approval is signed when this person set up signing; a signature present must verify.
"""

from __future__ import annotations

from pathlib import Path

from rapid_os.adapters import ssh_signing
from rapid_os.domain.evidence import compute_evidence_set_digest
from rapid_os.domain.signing import (
    ALLOWED_SIGNERS_FILE,
    SIGNATURE_CODE,
    SIGNING_SETUP_CODE,
    SigningError,
    approvals_to_verify,
    is_signed,
    review_statement,
)

SETUP_HINT = "Run `rapid signing setup` in your own terminal and commit .rapid-os/allowed_signers."


def project_archetype(project_rapid_dir: Path, templates_dir: Path | None) -> str | None:
    """`mvp`, `corporate`, `custom`, or None: from setup.json, else from the coding rules `rapid init` copied."""
    from rapid_os.adapters.setup_store import _derive_archetype, _read_text, read_setup_file

    state, _error = read_setup_file(Path(project_rapid_dir))
    if state is not None and state.archetype:
        return state.archetype
    if templates_dir is None:
        return None
    return _derive_archetype(_read_text(Path(project_rapid_dir) / "standards" / "coding-rules.md"), templates_dir)


def signing_required(project_rapid_dir: Path, templates_dir: Path | None) -> bool:
    return project_archetype(project_rapid_dir, templates_dir) == "corporate"


def approval_signer(required: bool) -> tuple[ssh_signing.SigningConfig | None, str | None]:
    """`(config, None)` to sign, `(None, None)` to approve unsigned (mvp without setup), `(None, refusal)`."""
    config = ssh_signing.load_signing_config()
    if config is None:
        if required:
            return None, (
                f"{SIGNING_SETUP_CODE} This corporate project signs every approval with the person's SSH key, "
                f"and signing is not set up on this machine. {SETUP_HINT}"
            )
        return None, None
    missing = [p for p in (config.key, config.public_key) if not p.exists()]
    if missing or ssh_signing.find_ssh_keygen() is None:
        cause = (
            f"the key {missing[0]} no longer exists" if missing else "ssh-keygen (OpenSSH) is not on the PATH"
        )
        return None, f"{SIGNING_SETUP_CODE} Approvals are signed here, but {cause}. {SETUP_HINT} Nothing changed."
    return config, None


def sign_approval(config: ssh_signing.SigningConfig, statement: bytes) -> tuple[str | None, str | None]:
    """`(signature, None)`, or `(None, refusal)` when ssh-keygen could not sign."""
    try:
        return ssh_signing.sign(config.key, statement), None
    except SigningError as exc:
        return None, f"{exc.code} {exc}"


def approval_signature_refusal(project_rapid_dir: Path, records, required: bool) -> str | None:
    """Why `rapid finish` cannot trust the approvals of the run (RAPID1453/RAPID1454), or None.

    Each signed approval must verify against .rapid-os/allowed_signers over the statement rebuilt from the review
    and the evidence before it; in a corporate project an approval without a signature is refused too."""
    allowed = Path(project_rapid_dir) / ALLOWED_SIGNERS_FILE
    ordered = list(records)
    for index, review in approvals_to_verify(ordered):
        if not is_signed(review):
            if required and review.payload.get("outcome") == "approved":
                return (
                    f"{SIGNATURE_CODE} The approval {review.id} of {', '.join(review.gate_ids)} is not signed, and "
                    "this corporate project only accepts approvals signed with the person's SSH key. Abort the run "
                    f"(`rapid abort`) and start it again once signing is set up. {SETUP_HINT}"
                )
            continue
        if ssh_signing.find_ssh_keygen() is None:
            if required:
                return (
                    f"{SIGNING_SETUP_CODE} The approval {review.id} is signed, and ssh-keygen (OpenSSH) is not on the "
                    "PATH to verify it. Install the OpenSSH client and repeat `rapid finish`."
                )
            continue  # mvp: `rapid doctor` warns that signatures cannot be checked here
        statement = review_statement(review, compute_evidence_set_digest(review.run_id, ordered[:index]))
        problem = ssh_signing.verify(allowed, str(review.payload.get("signer", "")), statement, review.payload["signature"])
        if problem:
            return (
                f"{SIGNATURE_CODE} The signature of the approval {review.id} ({', '.join(review.gate_ids)}, signer "
                f"{review.payload.get('signer')}) does not verify: {problem}. The review, a record before it or "
                ".rapid-os/allowed_signers changed after the person signed. Restore them from git; if they cannot be "
                "restored, abort the run (`rapid abort`)."
            )
    return None
