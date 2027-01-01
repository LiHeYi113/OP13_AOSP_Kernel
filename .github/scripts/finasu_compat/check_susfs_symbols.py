#!/usr/bin/env python3
"""Validate that FinaSU's built-in SUSFS exports symbols used by the 50 patch."""

from pathlib import Path
import re
import sys

if len(sys.argv) != 3:
    raise SystemExit("usage: check_susfs_symbols.py <kernel-side-susfs.patch> <FinaSU/kernel>")

patch_path = Path(sys.argv[1])
ksu_kernel = Path(sys.argv[2])
if not patch_path.is_file():
    raise SystemExit(f"kernel-side SUSFS patch not found: {patch_path}")
if not (ksu_kernel / "extension/susfs.c").is_file():
    raise SystemExit("FinaSU built-in SUSFS source missing: kernel/extension/susfs.c")
if not (ksu_kernel / "Kconfig").is_file() or not re.search(
    r"^config KSU_SUSFS\s*$",
    (ksu_kernel / "Kconfig").read_text(encoding="utf-8", errors="replace"),
    re.M,
):
    raise SystemExit("FinaSU built-in SUSFS Kconfig symbol missing")

patch_text = patch_path.read_text(encoding="utf-8", errors="replace")
strip_re = re.compile(
    r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
)
sym_pat = r'(?:_*ksu|my)_[A-Za-z0-9_]+|fake_status(?:_[A-Za-z0-9_]+)?|initialize_fake_status'
sym_re = re.compile(rf'\b(?:{sym_pat})\b')
local_static_re = re.compile(
    rf'(?m)^\s*static\b[^;{{}}()=]*?\b({sym_pat})\b\s*(?:\[|=|;|\()'
)

required = set()
for section in re.split(r'(?=^diff --git )', patch_text, flags=re.M):
    match = re.match(r'^diff --git a/(.+?) b/', section)
    if not match:
        continue
    rel = match.group(1)
    if rel.startswith("scripts/"):
        continue
    added = "\n".join(
        line[1:] for line in section.splitlines()
        if line.startswith("+") and not line.startswith("+++")
    )
    cleaned = strip_re.sub(" ", added)
    local_static = set(local_static_re.findall(cleaned))
    for symbol in sym_re.findall(cleaned):
        if symbol not in local_static:
            required.add(symbol)

if not required:
    raise SystemExit("no FinaSU-facing KSU symbols found in the kernel-side SUSFS patch")

parts = []
for source in (*ksu_kernel.rglob("*.c"), *ksu_kernel.rglob("*.h")):
    try:
        parts.append(source.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        continue
ksu_code = strip_re.sub(" ", "\n".join(parts))
missing = [symbol for symbol in sorted(required) if not re.search(rf'\b{re.escape(symbol)}\b', ksu_code)]
if missing:
    for symbol in missing:
        print(f"ERROR: FinaSU built-in SUSFS lacks kernel-side patch symbol: {symbol}", file=sys.stderr)
    raise SystemExit(1)

print(f"FinaSU built-in SUSFS symbol check passed ({len(required)} symbols)")
