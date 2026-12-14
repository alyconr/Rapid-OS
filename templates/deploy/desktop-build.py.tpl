"""Build on a clean native runner. Signing and publication are separate human actions."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile


def run(*argv, **kwargs):
    subprocess.run([shutil.which(argv[0]) or argv[0], *argv[1:]], check=True, **kwargs)


def only(paths):
    choices = list(paths)
    if len(choices) != 1:
        raise SystemExit(f"Expected one build output, got {choices}")
    return choices[0]


def smoke(executable):
    env = dict(os.environ, APPIMAGE_EXTRACT_AND_RUN="1")
    env.pop("ELECTRON_RUN_AS_NODE", None)
    result = subprocess.run([str(executable.resolve()), "--rapid-smoke"], env=env,
                            stdout=subprocess.PIPE, timeout=60, check=True)
    if b"RAPID_DESKTOP_READY" not in result.stdout.splitlines():
        raise SystemExit("Packaged window did not report readiness")


def python_build(target):
    run("uv", "sync", "--frozen")
    run("uv", "run", "--frozen", "pytest")
    flags = ["--macos-create-app-bundle"] if target == "macos" else []
    run("uv", "run", "--frozen", "python", "-m", "nuitka", "--standalone", "--enable-plugin=pyside6",
        "--include-qt-plugins=platforms", "--assume-yes-for-downloads", "--output-dir=out", *flags, "main.py")
    folder = Path("out/main.app" if flags else "out/main.dist")
    executable = {"macos": "Contents/MacOS/main", "windows": "main.exe", "linux": "main.bin"}[target]
    smoke(folder / executable)
    return Path(shutil.make_archive("out/package", "zip" if target == "windows" else "gztar",
                                    folder.parent, folder.name))


def linux_electron_executable(root, name):
    # Forge's Linux ZIP can retain the <app>-linux-<arch> directory.
    folders = [root, *root.glob("*-linux-*")]
    return only(folder / name for folder in folders if (folder / name).is_file())


def linux_electron_smoke(executable):
    if os.environ.get("RAPID_EPHEMERAL_APPARMOR") != "1":
        return smoke(executable)
    # Ubuntu 24.04 restricts creation of Chromium's user-namespace sandbox.
    # Permit it only for this extracted executable on the disposable CI runner.
    path = executable.as_posix()
    if not re.fullmatch(r"/[a-zA-Z0-9 /_.+-]+", path) or ".." in executable.parts:
        raise ValueError("Invalid executable path for AppArmor")
    profile = (
        'abi <abi/4.0>,\n'
        f'profile rapid-electron-smoke "{path}" flags=(unconfined) {{\n'
        '  userns,\n'
        '}\n'
    )
    run("sudo", "-n", "apparmor_parser", "--add", input=profile, text=True)
    try:
        smoke(executable)
    finally:
        run("sudo", "-n", "apparmor_parser", "--remove", input=profile, text=True)


def electron_build(target):
    run("pnpm", "run", "package")
    package = only(Path("out/make").rglob("*.zip"))
    manifest = json.loads(Path("package.json").read_text(encoding="utf8"))
    name = manifest.get("productName", manifest["name"])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if target == "macos":
            run("ditto", "-x", "-k", str(package), tmp)
            smoke(root / f"{name}.app/Contents/MacOS/{name}")
        elif target == "windows":
            run("tar", "-xf", str(package), "-C", tmp)
            smoke(root / f"{name}.exe")
        else:
            run("unzip", "-q", str(package), "-d", tmp)
            linux_electron_smoke(linux_electron_executable(root, name))
    return package


def tauri_build(target):
    run("cargo", "test", "--locked", cwd="src-tauri")
    fmt = {"windows": "nsis", "macos": "dmg", "linux": "appimage"}[target]
    run("pnpm", "tauri", "build", "--bundles", fmt)
    base = Path("src-tauri/target/release/bundle")
    if target == "linux":
        package = only(base.glob("appimage/*.AppImage"))
        smoke(package)
    elif target == "windows":
        package = only(base.glob("nsis/*-setup.exe"))
        with tempfile.TemporaryDirectory() as tmp:
            run(str(package.resolve()), "/S", "/D=" + tmp, timeout=120)
            smoke(only(p for p in Path(tmp).glob("*.exe") if "uninstall" not in p.name.lower()))
    else:
        package = only(base.glob("dmg/*.dmg"))
        with tempfile.TemporaryDirectory() as tmp:
            run("hdiutil", "attach", str(package), "-mountpoint", tmp, "-nobrowse")
            try:
                smoke(only(Path(tmp).glob("*.app/Contents/MacOS/*")))
            finally:
                run("hdiutil", "detach", tmp)
    return package


def build(config, requested=None):
    target = {"win32": "windows", "darwin": "macos", "linux": "linux"}[sys.platform]
    if target not in config["desktop_targets"] or (requested and requested != target):
        raise SystemExit("Unexpected runner platform")
    arch = platform.machine().lower().replace("amd64", "x86_64").replace("aarch64", "arm64")
    if arch != config["architectures"][target]:
        raise SystemExit("Unexpected runner architecture")
    dest = Path("desktop-packages").resolve()
    dest.mkdir(exist_ok=True)
    os.chdir(config["root"])
    stack = config["stack"]
    if stack == "python-pyside6":
        package = python_build(target)
    else:
        run("pnpm", "install", "--frozen-lockfile")
        run("pnpm", "test")
        package = electron_build(target) if stack == "electron" else tauri_build(target)
    prefix = "-".join([config["app_id"], config["app_version"], target, arch])
    output = dest / (prefix + "-" + package.name)
    shutil.copyfile(package, output)
    with output.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    (dest / (output.name + ".sha256")).write_text(f"{digest}  {output.name}\n", encoding="utf8")


if __name__ == "__main__":
    run("rapid", "arch", "check")
    build(json.loads(Path("desktop-release.json").read_text(encoding="utf8")),
          sys.argv[1] if len(sys.argv) > 1 else None)
