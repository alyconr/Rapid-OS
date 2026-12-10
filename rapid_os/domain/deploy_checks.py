"""Pure checks of deployment artifacts: text in, problems out. `rapid deploy verify` runs them on the files of a run.

Each function returns a list of problems (empty: the check passes). None reads files or runs tools."""

from __future__ import annotations

import fnmatch
import json
import re
from typing import Iterable, Mapping, Sequence

from rapid_os.core.i18n import N_, tr

PLACEHOLDER = re.compile(r"<<[A-Z0-9_]+>>")
USES = re.compile(r"^[\s-]*uses:\s*(\S+)(.*)$", re.M)
PINNED = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
VERSION_COMMENT = re.compile(r"^\s*#\s*v?\d+(\.\d+)*\s*$")
# Literals that are credentials in any file: a cloud key, a private key, a GitHub or Slack token.
SECRET_PATTERNS = (
    (N_("an AWS access key"), re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (N_("a private key"), re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (N_("a GitHub token"), re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    (N_("a Slack token"), re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    (N_("a Google service account key"), re.compile(r'"private_key"\s*:\s*"-----BEGIN')),
)
# How each CI system asks a person before production.
APPROVAL_PATTERNS = {
    "github-actions": (re.compile(r"^\s*environment:\s*(name:\s*)?['\"]?production['\"]?\s*$", re.M),
                       N_("a job with `environment: production` (with required reviewers in GitHub)")),
    "gitlab-ci": (re.compile(r"^\s*when:\s*manual\s*$", re.M), N_("a production job with `when: manual`")),
    "jenkins": (re.compile(r"\binput\b"), N_("an `input` step before production")),
}
COMMENT_PREFIXES = ("#", "//")
# Long-lived cloud keys in a pipeline that reaches the cloud with OIDC (GitHub Actions, GitLab CI/CD): an AWS secret
# key, an Azure client secret (or a password login), a Google service account key.
STATIC_CLOUD_CREDENTIALS = (
    (N_("an AWS access key (AWS_SECRET_ACCESS_KEY)"), re.compile(r"\bAWS_SECRET_ACCESS_KEY\b")),
    (N_("an Azure client secret (AZURE_CLIENT_SECRET or az login with a password)"),
     re.compile(r"\bAZURE_CLIENT_SECRET\b|\baz\s+login\b.*\s(?:--password|-p)\s")),
    (N_("a Google service account key (activate-service-account, --key-file or credentials_json)"),
     re.compile(r"\bactivate-service-account\b|--key-file\b|\bcredentials_json\s*:")),
)
# Signing material of a mobile app: it lives in the CI secret store or in EAS, never in git.
SIGNING_PATTERNS = ("*.jks", "*.keystore", "*.p8", "*.p12", "*.mobileprovision")
SIGNING_FILES = ("key.properties",)
# A command that uploads a build to a store: eas submit, a fastlane upload action, or a `beta` or `release` lane
# (the lanes Rapid OS generates upload).
STORE_RELEASE = re.compile(
    r"\beas(?:-cli)?\s+submit\b|\bupload_to_(?:play_store|testflight|app_store)\b|\b(?:deliver|supply|pilot)\b"
    r"|\bfastlane\s+\w+\s+(?:beta|release)\b"
)
# How each CI system marks a job that waits for a person: a GitHub environment (with required reviewers),
# a manual GitLab job, a Jenkins `input`.
STORE_APPROVAL = {
    "github-actions": (re.compile(r"^\s+environment:", re.M), N_("`environment:` with required reviewers")),
    "gitlab-ci": (re.compile(r"^\s*when:\s*manual\s*$", re.M), "`when: manual`"),
    "jenkins": (re.compile(r"\binput\b"), N_("an `input` step")),
}
# Where a job starts: a key under `jobs:` (GitHub), a top-level key (GitLab), a `stage(...)` (Jenkins).
_JOB_START = {
    "github-actions": re.compile(r"^  ([A-Za-z0-9_-]+):\s*$", re.M),
    "gitlab-ci": re.compile(r"^([A-Za-z0-9_.-]+):\s*$", re.M),
    "jenkins": re.compile(r"^\s*stage\(\s*['\"]([^'\"]+)['\"]\s*\)", re.M),
}


def leftover_placeholders(text: str) -> list[str]:
    """`<<NAME>>` still in a line that is not a comment ("line N: <<NAME>>"). Comments may keep them as hints."""
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(COMMENT_PREFIXES):
            continue
        for match in PLACEHOLDER.finditer(line):
            problems.append(tr("line {number}: {placeholder}").format(number=number, placeholder=match.group(0)))
    return problems


def unpinned_actions(text: str) -> list[str]:
    """Every `uses:` of a GitHub workflow must name a 40-character commit SHA and its version in a comment."""
    problems = []
    for match in USES.finditer(text):
        target, comment = match.group(1), match.group(2)
        if target.startswith(("./", "docker://")):
            continue
        if not PINNED.match(target):
            problems.append(tr("{target} is not pinned to a 40-character SHA").format(target=target))
        elif not VERSION_COMMENT.match(comment):
            problems.append(tr("{target} does not carry its version in a comment (# vX.Y.Z)").format(target=target))
    return problems


def dockerfile_problems(text: str) -> list[str]:
    """A non-root `USER` in the final stage and a `HEALTHCHECK`."""
    final_stage = re.split(r"^\s*FROM\s", text, flags=re.M | re.I)[-1]
    users = re.findall(r"^\s*USER\s+(\S+)", final_stage, flags=re.M | re.I)
    problems = []
    if not users:
        problems.append(tr("the final image runs as root: `USER` with an unprivileged user is missing"))
    elif users[-1].split(":")[0] in ("root", "0"):
        problems.append(tr("the final image runs as root (`USER {user}`)").format(user=users[-1]))
    if not re.search(r"^\s*HEALTHCHECK\s", text, flags=re.M | re.I):
        problems.append(tr("`HEALTHCHECK` is missing"))
    return problems


def missing_production_approval(ci: str, text: str) -> list[str]:
    pattern = APPROVAL_PATTERNS.get(ci)
    if pattern is None or pattern[0].search(text):
        return []
    return [tr("production deploys without a manual approval: missing {approval}").format(approval=tr(pattern[1]))]


def secret_literals(text: str) -> list[str]:
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                problems.append(tr("line {number}: looks like {label}").format(number=number, label=tr(label)))
    return problems


def static_cloud_credentials(text: str) -> list[str]:
    """Lines outside comments of a keyless pipeline that name a long-lived cloud key ("line N: ...")."""
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(COMMENT_PREFIXES):
            continue
        problems.extend(tr("line {number}: {label}").format(number=number, label=tr(label))
                        for label, pattern in STATIC_CLOUD_CREDENTIALS
                        if pattern.search(line))
    return problems


def _without_comments(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith(COMMENT_PREFIXES))


def _jobs(ci: str, text: str) -> list[tuple[str, str]]:
    """(name, body) of each job of a pipeline, by the shape of its CI system (a heuristic on the templates)."""
    pattern = _JOB_START.get(ci)
    if pattern is None:
        return []
    if ci == "github-actions":
        start = re.search(r"^jobs:\s*$", text, re.M)
        if start is None:
            return []
        text = text[start.end():]
    matches = list(pattern.finditer(text))
    return [
        (match.group(1), text[match.start(): matches[index + 1].start() if index + 1 < len(matches) else len(text)])
        for index, match in enumerate(matches)
    ]


def store_release_without_approval(ci: str, text: str) -> list[str]:
    """Every job that uploads to a store waits for a person first: an upload is a release."""
    approval = STORE_APPROVAL.get(ci)
    if approval is None:
        return []
    problems = []
    for name, body in _jobs(ci, text):
        code = _without_comments(body)
        if STORE_RELEASE.search(code) and not approval[0].search(code):
            problems.append(tr("the job '{name}' uploads to the stores without a manual approval: missing {approval}")
                            .format(name=name, approval=tr(approval[1])))
    return problems


def eas_json_problems(text: str, stores: Sequence[str], tracks: Sequence[str]) -> list[str]:
    """eas.json parses, builds `preview` (internal) and `production`, and has a submit profile per track that
    names each store of the plan (`android` for Google Play, `ios` for the App Store)."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        return [tr("not valid JSON: {exc}").format(exc=exc)]
    if not isinstance(data, Mapping):
        return [tr("not a JSON object")]
    problems = []
    build = data.get("build") if isinstance(data.get("build"), Mapping) else {}
    if not isinstance(build.get("production"), Mapping):
        problems.append(tr("the `production` build profile is missing"))
    preview = build.get("preview")
    if not isinstance(preview, Mapping) or preview.get("distribution") != "internal":
        problems.append(tr("the `preview` build profile with `distribution: internal` is missing"))
    submit = data.get("submit") if isinstance(data.get("submit"), Mapping) else {}
    keys = {"google-play": "android", "app-store": "ios"}
    for track in tracks:
        profile = submit.get(track)
        if not isinstance(profile, Mapping):
            problems.append(tr("the `{track}` submit profile is missing").format(track=track))
            continue
        for store in stores:
            key = keys.get(store)
            if key and not isinstance(profile.get(key), Mapping):
                problems.append(tr("the `{track}` submit profile has no `{key}` ({store})").format(track=track, key=key, store=store))
        android = profile.get("android")
        if "google-play" in stores and isinstance(android, Mapping) and not android.get("track"):
            problems.append(tr("the `{track}` submit profile does not name the Google Play track (`track`)").format(track=track))
    return problems


def ios_job_without_macos(ci: str, text: str) -> list[str]:
    """A job that runs an iOS lane must run on macOS: Xcode exists only there."""
    problems = []
    for name, body in _jobs(ci, text):
        code = _without_comments(body)
        if re.search(r"\bfastlane\s+ios\b", code) and "macos" not in code.lower():
            problems.append(tr("the job '{name}' builds iOS outside macOS: it needs a macOS runner or agent").format(name=name))
    return problems


def fastfile_problems(text: str, stores: Sequence[str]) -> list[str]:
    """The Fastfile has a platform block with `beta` and `release` lanes per store, and reads the store keys from
    the environment, not from a file in the repository."""
    problems = []
    for store, platform in (("google-play", "android"), ("app-store", "ios")):
        if store not in stores:
            continue
        block = re.search(rf"^platform\s+:{platform}\s+do\b(.*?)^end\b", text, re.M | re.S)
        if block is None:
            problems.append(tr("`platform :{platform}` is missing ({store})").format(platform=platform, store=store))
            continue
        for lane in ("beta", "release"):
            if not re.search(rf"^\s*lane\s+:{lane}\b", block.group(1), re.M):
                problems.append(tr("the `{platform} {lane}` lane is missing").format(platform=platform, lane=lane))
    if "app-store" in stores and "app_store_connect_api_key" not in text:
        problems.append(tr("iOS without `app_store_connect_api_key`: the API key goes in environment variables"))
    if re.search(r"\bjson_key(?:_file)?\s*[:(]\s*[\"']", text):
        problems.append(tr("the Google Play service account key is read from a file: use `json_key_data: ENV[...]`"))
    return problems


def gradle_signing_literals(text: str) -> list[str]:
    """A Gradle build file with a keystore password written in it (it belongs in the CI secret store)."""
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        if re.search(r"\b(?:storePassword|keyPassword)\b\s*=?\s*[\"']", line):
            problems.append(tr("line {number}: a signing password written in the file").format(number=number))
    return problems


def tracked_signing_material(paths: Iterable[str]) -> list[str]:
    """Signing files that git tracks (from `git ls-files`): a keystore, a key, a provisioning profile."""
    problems = []
    for path in paths:
        name = path.replace("\\", "/").rsplit("/", 1)[-1]
        if name in SIGNING_FILES or any(fnmatch.fnmatch(name, pattern) for pattern in SIGNING_PATTERNS):
            problems.append(tr("{path} is in git: remove it (git rm --cached) and store it as a secret").format(path=path))
    return problems


def gitignore_signing_gaps(texts: Iterable[str]) -> list[str]:
    """The signing patterns that no `.gitignore` of the app lists."""
    lines = {line.strip() for text in texts for line in text.splitlines()}
    return [tr("`{pattern}` is missing from .gitignore").format(pattern=pattern)
            for pattern in SIGNING_PATTERNS if pattern not in lines]


def toml_problems(text: str) -> list[str]:
    """The file parses as TOML (stdlib from Python 3.11, `tomli` on 3.10; without either, nothing is said)."""
    try:
        import tomllib as toml  # type: ignore[import-not-found]
    except ModuleNotFoundError:  # Python 3.10
        try:
            import tomli as toml  # type: ignore[import-not-found,no-redef]
        except ModuleNotFoundError:
            return []
    try:
        toml.loads(text)
    except Exception as exc:  # tomllib.TOMLDecodeError
        return [tr("not valid TOML: {exc}").format(exc=exc)]
    return []
