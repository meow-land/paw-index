#!/usr/bin/env python3
"""Sync semver git tags (vX.Y.Z / X.Y.Z) into paw-index [versions] tables.

Existing version entries and flags (such as yanked) are never overwritten.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TAG_RE = re.compile(r"^v?((0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*))(\^\{\})?$")


def semver_key(ver: str) -> tuple[int, int, int]:
    a, b, c = ver.split(".")
    return (int(a), int(b), int(c))


def fetch_remote_tags(git_url: str) -> dict[str, str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    proc = subprocess.run(
        ["git", "ls-remote", "--tags", git_url],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git ls-remote failed ({proc.returncode})")

    direct: dict[str, str] = {}
    peeled: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        sha, ref = parts
        if not ref.startswith("refs/tags/"):
            continue
        tag = ref[len("refs/tags/") :]
        m = TAG_RE.match(tag)
        if not m:
            continue
        ver = m.group(1)
        if m.group(5):
            peeled[ver] = sha
        else:
            direct[ver] = sha

    merged: dict[str, str] = {}
    for ver in set(direct) | set(peeled):
        merged[ver] = peeled.get(ver, direct[ver])
    return merged


def append_versions(path: pathlib.Path, additions: list[tuple[str, str]]) -> None:
    text = path.read_text(encoding="utf-8")
    lines_to_add = [f'"{ver}" = {{ rev = "{sha}" }}' for ver, sha in additions]
    if "[versions]" in text:
        if not text.endswith("\n"):
            text += "\n"
        text += "\n".join(lines_to_add) + "\n"
    else:
        if not text.endswith("\n"):
            text += "\n"
        text += "\n[versions]\n" + "\n".join(lines_to_add) + "\n"
    path.write_text(text, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    files = sorted(p for p in ROOT.rglob("*.toml") if ".github" not in p.parts)
    total_added = 0
    for path in files:
        rel = path.relative_to(ROOT)
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        pkg = data.get("package", {})
        git_url = pkg.get("git")
        if not git_url:
            continue
        existing = data.get("versions", {})
        try:
            tags = fetch_remote_tags(git_url)
        except Exception as exc:
            print(f"warn: skipping {rel}: {exc}", file=sys.stderr)
            continue

        new_vers = sorted(
            ((ver, sha) for ver, sha in tags.items() if ver not in existing),
            key=lambda item: semver_key(item[0]),
        )
        if not new_vers:
            continue
        total_added += len(new_vers)
        if args.dry_run:
            for ver, sha in new_vers:
                print(f"[dry-run] {rel}: add {ver} -> {sha}")
        else:
            append_versions(path, new_vers)
            print(f"updated {rel}: added {len(new_vers)} version(s)")

    print(f"done: {total_added} new version(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
