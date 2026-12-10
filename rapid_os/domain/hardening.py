"""Validation for the structured findings required by hardening specs."""

import difflib
import re
from pathlib import Path
from typing import Iterable, Mapping

from rapid_os.domain.cvss4 import score_vector
from rapid_os.core.i18n import tr


FINDING_CODE = "RAPID1343"
_CWE = re.compile(r"^CWE-\d+$")
_FINDING_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _citations(security_text: str) -> list[str]:
    """Each comma-separated item inside the square brackets of security.md (a full citation)."""
    found: dict[str, str] = {}
    for group in re.findall(r"\[([^\]]+)\]", security_text):
        for item in group.split(","):
            item = item.strip()
            if item:
                found.setdefault(item.casefold(), item)
    return list(found.values())


def _similar(reference: str, citations: list[str]) -> list[str]:
    needle = reference.casefold()
    close = [c for c in citations if needle in c.casefold() or c.casefold() in needle]
    for c in difflib.get_close_matches(reference, citations, n=5, cutoff=0.4):
        if c not in close:
            close.append(c)
    return close[:5]


def validate_hardening_findings(
    findings: Iterable[Mapping[str, object]], security_file: Path
) -> str | None:
    """Return a RAPID1343 message when a hardening finding is invalid."""
    entries = list(findings)
    if not entries:
        return tr("{FINDING_CODE} A hardening spec requires at least one finding in findings.").format(FINDING_CODE=FINDING_CODE)
    try:
        security_text = security_file.read_text(encoding="utf-8")
    except OSError as exc:
        first = entries[0] if isinstance(entries[0], Mapping) else {}
        label = str(first.get("id") or first.get("title") or 1)
        return (
            tr("{FINDING_CODE} Finding {label}: standard_ref cannot be validated; {value} is missing: {exc}. Run rapid init to create the security baseline.").format(FINDING_CODE=FINDING_CODE, label=label, value=security_file.as_posix(), exc=exc)
        )
    citations = _citations(security_text)
    by_key = {c.casefold() for c in citations}
    for index, finding in enumerate(entries, 1):
        if not isinstance(finding, Mapping):
            return tr("{code} Finding {index}: must be an object").format(code=FINDING_CODE, index=index)
        label = str(finding.get("id") or finding.get("title") or index)
        def invalid(reason: str) -> str:
            return tr("{code} Finding {label}: {reason}").format(code=FINDING_CODE, label=label, reason=reason)
        if not _FINDING_ID.fullmatch(str(finding.get("id", ""))):
            return invalid(tr("id must be a short identifier (letters, numbers, dot, hyphen or underscore)"))
        for key in ("title", "standard_ref"):
            if not isinstance(finding.get(key), str) or not str(finding[key]).strip():
                return invalid(tr("{key} is required").format(key=key))
        cwe = str(finding.get("cwe", ""))
        if not _CWE.fullmatch(cwe):
            return invalid(tr("cwe must have the format CWE-<n>"))
        try:
            score, expected = score_vector(finding.get("cvss_v4_vector", ""))
        except ValueError as exc:
            return invalid(str(exc))
        severity = str(finding.get("severity", "")).strip().casefold()
        if severity != expected:
            return invalid(
                tr("severity does not match the CVSS v4.0 score {score:.1f} of the vector: expected {expected}, received {value}").format(score=score, expected=expected, value=severity or tr("empty"))
            )
        reference = str(finding["standard_ref"]).strip()
        if reference.casefold() not in by_key:
            # H-80: with the suggestions joined by commas, a rejected 'OWASP A03:2025, CWE-1104' (two citations)
            # looked like it was among them. One citation per finding; the suggestions one per line, quoted.
            similar = _similar(reference, citations)
            several = "," in reference and all(part.strip().casefold() in by_key for part in reference.split(","))
            message = (
                tr("standard_ref «{reference}» is not a citation of {value}. standard_ref is a single citation, written as it appears in security.md (an item between brackets).").format(reference=reference, value=security_file.as_posix())
            )
            if several:
                message += tr(" Here there are several citations separated by commas: choose one.")
            if similar:
                message += tr("\nSimilar citations (use one, as it is):") + "".join(f"\n  «{c}»" for c in similar)
            return invalid(message)
    return None
