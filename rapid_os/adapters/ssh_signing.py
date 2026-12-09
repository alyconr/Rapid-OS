"""`ssh-keygen -Y sign|verify` for signed approvals and journal seals, and where this machine keeps its signing key.

The path of the private key lives in the user's own `~/.rapid-os/signing.json`, never in the project: the project
only holds the public half, in `.rapid-os/allowed_signers`, versioned with git as its witness.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from rapid_os.domain.signing import (
    APPROVAL_NAMESPACE,
    DEFAULT_KEY_NAMES,
    SIGNATURE_CODE,
    SIGNATURE_PREFIX,
    SigningError,
)

SIGNING_CONFIG_NAME = "signing.json"


@dataclass(frozen=True)
class SigningConfig:
    key: Path  # the private key (or the handle of a FIDO key); its public half is `<key>.pub`
    principal: str

    @property
    def public_key(self) -> Path:
        return self.key.with_name(self.key.name + ".pub")


def signing_config_path(home: Path | None = None) -> Path:
    return (home or Path.home()) / ".rapid-os" / SIGNING_CONFIG_NAME


def load_signing_config(home: Path | None = None) -> SigningConfig | None:
    """This user's signing key, or None when `rapid signing setup` was not run (or its file cannot be read)."""
    try:
        data = json.loads(signing_config_path(home).read_text(encoding="utf-8"))
        return SigningConfig(Path(str(data["key"])), str(data["principal"]))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def save_signing_config(config: SigningConfig, home: Path | None = None) -> Path:
    path = signing_config_path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"key": str(config.key), "principal": config.principal}, indent=2) + "\n", encoding="utf-8"
    )
    return path


def remove_signing_config(home: Path | None = None) -> bool:
    path = signing_config_path(home)
    if not path.exists():
        return False
    path.unlink()
    return True


def default_key(home: Path | None = None) -> Path | None:
    """The first of ~/.ssh/id_ed25519, id_ecdsa, id_ed25519_sk, id_ecdsa_sk that has both halves."""
    ssh_dir = (home or Path.home()) / ".ssh"
    for name in DEFAULT_KEY_NAMES:
        key = ssh_dir / name
        if key.is_file() and key.with_name(name + ".pub").is_file():
            return key
    return None


def find_ssh_keygen() -> str | None:
    return shutil.which("ssh-keygen")


def _require_ssh_keygen() -> str:
    found = find_ssh_keygen()
    if found is None:
        raise SigningError(
            "ssh-keygen (OpenSSH) is not on the PATH, so approvals cannot be signed or verified. It ships with "
            "Windows 10 and later (optional feature 'OpenSSH Client'), macOS and Linux (package openssh-client)."
        )
    return found


def sign(key: Path, data: bytes, namespace: str = APPROVAL_NAMESPACE) -> str:
    """The armored SSH signature of `data` for `namespace` (approvals by default). ssh-keygen asks the passphrase (or the FIDO touch) in the terminal."""
    ssh_keygen = _require_ssh_keygen()
    with tempfile.TemporaryDirectory(prefix="rapid-sign-") as tmp:
        message = Path(tmp) / "statement"
        message.write_bytes(data)
        # The message goes as a file so the terminal stays free for the passphrase prompt (stdin, stderr untouched).
        result = subprocess.run(
            [ssh_keygen, "-Y", "sign", "-f", str(key), "-n", namespace, str(message)],
            stdout=subprocess.DEVNULL,
            check=False,
        )
        signature = Path(str(message) + ".sig")
        if result.returncode != 0 or not signature.is_file():
            raise SigningError(
                f"ssh-keygen could not sign with '{key}' (exit {result.returncode}): a wrong passphrase, a FIDO key "
                "that was not touched, or a key ssh-keygen cannot read. Nothing was recorded.",
                SIGNATURE_CODE,
            )
        return signature.read_text(encoding="ascii")


def verify(
    allowed_signers: Path, principal: str, data: bytes, signature: str, namespace: str = APPROVAL_NAMESPACE
) -> str | None:
    """None when `signature` is `principal`'s signature of `data` per `allowed_signers`; otherwise why not."""
    ssh_keygen = _require_ssh_keygen()
    if not signature.startswith(SIGNATURE_PREFIX):
        return "the signature is not an SSH signature"
    if not allowed_signers.is_file():
        return f"there is no {allowed_signers.as_posix()} to check it against"
    with tempfile.TemporaryDirectory(prefix="rapid-verify-") as tmp:
        sig_file = Path(tmp) / "statement.sig"
        sig_file.write_text(signature, encoding="ascii")
        result = subprocess.run(
            [ssh_keygen, "-Y", "verify", "-f", str(allowed_signers), "-I", principal, "-n", namespace,
             "-s", str(sig_file)],
            input=data,
            capture_output=True,
            check=False,
        )
    if result.returncode == 0:
        return None
    detail = (result.stderr or result.stdout or b"").decode("utf-8", "replace").strip().splitlines()
    return detail[-1] if detail else f"ssh-keygen -Y verify exited {result.returncode}"
