#!/usr/bin/env python3
"""Validate all package manifests in paw-index."""

from __future__ import annotations

import pathlib
import re
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def expected_shard(name: str) -> str:
    return "_" if len(name) == 1 else name[:2]


def validate_file(path: pathlib.Path) -> list[str]:
    errors: list[str] = []
    rel = path.relative_to(ROOT)
    parts = rel.parts
    if len(parts) != 2:
        errors.append(f"{rel}: expected layout <shard>/<name>.toml")
        return errors

    shard, filename = parts
    stem = path.stem

    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{rel}: invalid TOML: {exc}")
        return errors

    pkg = data.get("package")
    if not isinstance(pkg, dict):
        errors.append(f"{rel}: missing [package] table")
        return errors

    name = pkg.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        errors.append(f"{rel}: invalid [package].name {name!r}")
    else:
        if name != stem:
            errors.append(f"{rel}: [package].name {name!r} does not match file stem {stem!r}")
        exp = expected_shard(name)
        if shard != exp:
            errors.append(f"{rel}: expected shard directory {exp!r}, got {shard!r}")

    git_url = pkg.get("git")
    if not isinstance(git_url, str) or not git_url.startswith("https://"):
        errors.append(f"{rel}: [package].git must be an https:// URL")

    branch = pkg.get("branch")
    if branch is not None and (not isinstance(branch, str) or not branch.strip()):
        errors.append(f"{rel}: [package].branch must be a non-empty string")

    desc = pkg.get("description")
    if desc is not None and not isinstance(desc, str):
        errors.append(f"{rel}: [package].description must be a string")

    versions = data.get("versions", {})
    if not isinstance(versions, dict):
        errors.append(f"{rel}: [versions] must be a table")
        return errors

    for ver, meta in versions.items():
        if not SEMVER_RE.match(ver):
            errors.append(f"{rel}: invalid semver key {ver!r}")
        if not isinstance(meta, dict):
            errors.append(f"{rel}: version {ver!r} must be an inline table {{ rev = \"...\" }}")
            continue
        rev = meta.get("rev")
        if not isinstance(rev, str) or not SHA_RE.match(rev):
            errors.append(f"{rel}: version {ver!r} has invalid 40-char hex rev {rev!r}")
        yanked = meta.get("yanked")
        if yanked is not None and not isinstance(yanked, bool):
            errors.append(f"{rel}: version {ver!r} yanked must be a boolean")
        min_meowl = meta.get("min_meowl")
        if min_meowl is not None and not isinstance(min_meowl, str):
            errors.append(f"{rel}: version {ver!r} min_meowl must be a string")

    return errors


def main() -> int:
    files = sorted(
        p for p in ROOT.rglob("*.toml") if ".github" not in p.parts and p.name != "Cargo.toml"
    )
    if not files:
        print("paw-index: no package manifests found")
        return 0

    all_errors: list[str] = []
    for p in files:
        all_errors.extend(validate_file(p))

    if all_errors:
        for err in all_errors:
            print(f"error: {err}", file=sys.stderr)
        return 1

    print(f"ok: validated {len(files)} package manifest(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
