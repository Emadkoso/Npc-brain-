#!/usr/bin/env python3
"""Verify that canonical SENTIENCE release metadata agrees."""

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = "1.5.0"


def check(path: str, pattern: str, *, group: int = 1) -> str:
    text = (ROOT / path).read_text(encoding="utf-8")
    match = re.search(pattern, text, re.MULTILINE)
    if not match:
        raise ValueError(f"{path}: expected a version field matching {pattern!r}")
    version = match.group(group)
    if version != EXPECTED:
        raise ValueError(f"{path}: found {version}, expected {EXPECTED}")
    return version


def main() -> int:
    checks = [
        ("pyproject.toml", r'^version = "([^"]+)"$'),
        ("README.md", r"^# SENTIENCE.*\(v([^)]+)\)$"),
        ("CHANGELOG.md", r"^## ([0-9][^\s]*)"),
        ("docs/LIMITATIONS.md", r"^# .*\(v([^)]+)\)$"),
        ("sentience/__init__.py", r'^__version__ = "([^"]+)"$'),
        ("sentience/brain.py", r'^\s+"version": "([^"]+)",$'),
        (
            "sentience/bridges/unity/SentienceCognitiveAI/package.json",
            r'"version":\s*"([^"]+)"',
        ),
        (
            "sentience/community/unreal/SentienceUE5/SentienceUE5.uplugin",
            r'"VersionName":\s*"([^"]+)"',
        ),
        ("release/manifest.json", r'"version":\s*"([^"]+)"'),
        ("scripts/package_release_candidate.sh", r'OUT="\$ROOT/dist/sentience-([^"]+)"'),
    ]
    checks.extend(
        (str(path.relative_to(ROOT)), r'^version="([^"]+)"$')
        for path in sorted((ROOT / "sentience/community/godot").rglob("plugin.cfg"))
    )

    try:
        for path, pattern in checks:
            check(path, pattern)
        manifest = json.loads((ROOT / "release/manifest.json").read_text(encoding="utf-8"))
        if manifest.get("version") != EXPECTED:
            raise ValueError(f"release/manifest.json: found {manifest.get('version')!r}, expected {EXPECTED}")
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(error, file=sys.stderr)
        return 1

    print(f"All canonical SENTIENCE release versions match {EXPECTED}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
