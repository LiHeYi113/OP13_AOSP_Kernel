#!/usr/bin/env python3
"""Apply unified-diff hunks independently, skipping only hunks already applied."""
from __future__ import annotations

import pathlib
import subprocess
import sys


def fail(message: str) -> None:
    raise SystemExit(f"::error::{message}")


def split_hunks(text: str) -> list[str]:
    lines = text.splitlines(keepends=True)
    hunks: list[str] = []
    i = 0
    while i < len(lines):
        if not lines[i].startswith("diff --git "):
            i += 1
            continue
        i += 1
        old_header = new_header = None
        while i < len(lines) and not lines[i].startswith(("diff --git ", "@@ ")):
            if lines[i].startswith("--- "):
                old_header = lines[i]
            elif lines[i].startswith("+++ "):
                new_header = lines[i]
            i += 1
        if old_header is None or new_header is None:
            fail("Malformed unified patch: missing ---/+++ file headers")
        while i < len(lines) and lines[i].startswith("@@ "):
            hunk = [lines[i]]
            i += 1
            while i < len(lines) and not lines[i].startswith(("@@ ", "diff --git ")):
                hunk.append(lines[i])
                i += 1
            hunks.append(old_header + new_header + "".join(hunk))
    if not hunks:
        fail("Patch contains no unified-diff hunks")
    return hunks


def run_patch(data: str, reverse: bool = False, dry_run: bool = True) -> subprocess.CompletedProcess[str]:
    args = ["patch", "-p1", "--batch", "--no-backup-if-mismatch"]
    args += ["--reverse"] if reverse else ["--forward"]
    if dry_run:
        args.append("--dry-run")
    return subprocess.run(args, input=data, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: apply_idempotent_patch.py <patch-file>")
    path = pathlib.Path(sys.argv[1])
    if not path.is_file():
        fail(f"Patch not found: {path}")
    hunks = split_hunks(path.read_text(encoding="utf-8", errors="replace"))
    applied = skipped = 0
    for number, hunk in enumerate(hunks, 1):
        forward = run_patch(hunk, dry_run=True)
        if forward.returncode == 0:
            result = run_patch(hunk, dry_run=False)
            if result.returncode != 0:
                fail(f"{path.name}: hunk {number}/{len(hunks)} failed while applying:\\n{result.stdout}")
            applied += 1
            continue
        reverse = run_patch(hunk, reverse=True, dry_run=True)
        if reverse.returncode == 0:
            skipped += 1
            continue
        fail(
            f"{path.name}: hunk {number}/{len(hunks)} is neither forward-applicable "
            f"nor already applied. Forward:\\n{forward.stdout}Reverse:\\n{reverse.stdout}"
        )
    print(f"{path.name}: applied {applied} hunk(s), skipped {skipped} already-applied hunk(s)")


if __name__ == "__main__":
    main()
