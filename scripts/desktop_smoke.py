"""Build the example through the same recipe shipped to Rapid projects."""
import argparse
from pathlib import Path
import runpy

from rapid_os.adapters.architecture_files import collect_sources
from rapid_os.domain.architecture import architecture_document, check_architecture, load_rules


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stack", choices=["tauri", "electron", "python-pyside6"])
    parser.add_argument("target", choices=["windows", "macos", "linux"])
    args = parser.parse_args()
    root = Path("examples/desktop") / args.stack
    for rule in load_rules(architecture_document({"desktop": args.stack})):
        report = check_architecture(rule, collect_sources(root, rule))
        if report.violations or not report.checked_files:
            raise SystemExit(str(report))

    recipe = runpy.run_path("templates/deploy/desktop-build.py.tpl")
    recipe["build"]({
        "root": str(root), "stack": args.stack, "app_id": "org.example.stock",
        "app_version": "0.1.0", "desktop_targets": [args.target],
        "architectures": {"windows": "x86_64", "linux": "x86_64", "macos": "arm64"},
    }, args.target)


if __name__ == "__main__":
    main()
