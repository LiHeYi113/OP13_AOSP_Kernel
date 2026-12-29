#!/usr/bin/env python3
"""Prepare a pinned FinaSU tree for the OnePlus 13 in-tree SUSFS Inline build."""

from pathlib import Path
import os
import re
import sys

if len(sys.argv) != 4:
    raise SystemExit("usage: prepare.py <FinaSU-root> <cert-size-hex> <cert-sha256>")

root = Path(sys.argv[1]).resolve()
cert_size, cert_hash = sys.argv[2:4]
if not root.is_dir():
    raise SystemExit(f"FinaSU source directory not found: {root}")
if not re.fullmatch(r"0x[0-9a-fA-F]+", cert_size):
    raise SystemExit("invalid FinaSU manager certificate size")
if not re.fullmatch(r"[0-9a-fA-F]{64}", cert_hash):
    raise SystemExit("invalid FinaSU manager certificate SHA-256")

kroot = root / "kernel"
kconfig = kroot / "Kconfig"
kbuild = kroot / "Kbuild"
if not kconfig.is_file() or not kbuild.is_file():
    raise SystemExit("FinaSU kernel/Kconfig or kernel/Kbuild is missing")

kconfig_text = kconfig.read_text(encoding="utf-8")
if not re.search(r"^config KSU_HOOK_SUSFS_INLINE\s*$", kconfig_text, re.M):
    raise SystemExit("selected FinaSU commit does not provide CONFIG_KSU_HOOK_SUSFS_INLINE")
if not re.search(r"^config KSU_SUSFS\s*$", kconfig_text, re.M):
    raise SystemExit("selected FinaSU commit does not provide built-in CONFIG_KSU_SUSFS")
if not (kroot / "extension/susfs.c").is_file():
    raise SystemExit("selected FinaSU commit does not contain kernel/extension/susfs.c")
inline_checker = kroot / "tools/check_susfs_inline.sh"
if not inline_checker.is_file() or not os.access(inline_checker, os.X_OK):
    raise SystemExit("FinaSU SUSFS Inline hook-site checker is missing or not executable")

# FinaSU keeps UAPI headers at the repository root, while its in-tree kernel
# driver is exposed through drivers/kernelsu -> FinaSU/kernel.
uapi = root / "uapi"
kernel_uapi = kroot / "uapi"
if uapi.is_dir() and not kernel_uapi.exists():
    kernel_uapi.symlink_to("../uapi")

# Some FinaSU headers are included by basename as well as through include/.
include_dir = kroot / "include"
if include_dir.is_dir():
    for header in include_dir.glob("*.h"):
        link = kroot / header.name
        if not link.exists():
            link.symlink_to(Path("include") / header.name)

# Trust the official FinaSU Manager certificate in the second signature slot.
kb = kbuild.read_text(encoding="utf-8")
cert_lines = (
    f"KSU_EXPECTED_SIZE2 := {cert_size}",
    f"KSU_EXPECTED_HASH2 := {cert_hash.lower()}",
    "KSU_SECOND_SIGNATURE_RELEASE := 1",
)
# Detect real Makefile assignments only. Do not mistake Kbuild conditionals
# such as "ifdef KSU_EXPECTED_SIZE2" for an existing certificate assignment.
assignment_re = re.compile(
    r"^\s*(KSU_EXPECTED_SIZE2|KSU_EXPECTED_HASH2|KSU_SECOND_SIGNATURE_RELEASE)"
    r"\s*(?::=|\?=|\+=|=(?!=))\s*(.*?)\s*$"
)
assignments = {}
for line in kb.splitlines():
    match = assignment_re.match(line)
    if match:
        name, value = match.groups()
        assignments.setdefault(name, []).append(value.strip())

expected = {
    "KSU_EXPECTED_SIZE2": cert_size,
    "KSU_EXPECTED_HASH2": cert_hash.lower(),
    "KSU_SECOND_SIGNATURE_RELEASE": "1",
}
if assignments:
    # Accept an already-prepared Kbuild only when each setting is present
    # exactly once and matches the current official Manager certificate.
    if any(len(values) != 1 for values in assignments.values()) or {
        name: values[0] for name, values in assignments.items()
    } != expected:
        raise SystemExit(
            "FinaSU Kbuild contains partial, duplicate, or conflicting "
            "second signature assignments"
        )
else:
    anchor = "ccflags-y += -DEXPECTED_HASH="
    if kb.count(anchor) != 1:
        raise SystemExit("FinaSU Kbuild signature anchor changed; cannot inject manager certificate")
    kb = kb.replace(
        anchor,
        anchor + "\n# Trust the official FinaSU Manager signing certificate.\n"
        + "\n".join(cert_lines),
        1,
    )

# Keep the Kbuild source path valid for out-of-tree O= builds where $(src)
# may be relative to the output directory.
old_path = "KSU_KERNEL_DIR := $(srctree)/$(src)"
new_path = "KSU_KERNEL_DIR := $(if $(wildcard $(srctree)/$(src)/preinit/runner/runner.c),$(srctree)/$(src),$(src))"
if old_path in kb:
    kb = kb.replace(old_path, new_path, 1)
for line in cert_lines:
    if line not in kb:
        raise SystemExit("FinaSU second signature certificate injection failed")

# This slot is populated from the official release Manager APK above. Force
# the release marker directly into compiler flags; relying only on a Kbuild
# variable can leave dispatch.c reporting KSU_GET_INFO_FLAG_PR_BUILD.
release_guard = (
    "ifeq ($(KSU_SECOND_SIGNATURE_RELEASE),1)\n"
    "ccflags-y += -DSECOND_SIGNATURE_RELEASE=1\n"
    "$(info -- KernelSU Manager second signature is a release key)\n"
    "endif"
)
release_direct = (
    "# Official release Manager certificate in slot 2; do not mark this as a PR build.\n"
    "ccflags-y += -DSECOND_SIGNATURE_RELEASE=1\n"
    "$(info -- KernelSU Manager second signature is a release key)"
)
if kb.count(release_guard) == 1:
    kb = kb.replace(release_guard, release_direct, 1)
elif kb.count(release_direct) != 1:
    raise SystemExit("FinaSU second-signature release marker block changed; refusing an unsafe build")
if kb.count("ccflags-y += -DSECOND_SIGNATURE_RELEASE=1") != 1:
    raise SystemExit("FinaSU release signature compiler flag is missing or duplicated")
kbuild.write_text(kb, encoding="utf-8", newline="\n")

# FinaSU's standalone Path Hide implementation is not used alongside the
# kernel-side SUSFS path implementation. Preserve the unsupported stubs.
path_hide = kroot / "feature/path_hide.c"
if path_hide.is_file():
    source = path_hide.read_text(encoding="utf-8")
    guard = "#if defined(__aarch64__)\n"
    susfs_guard = "#if defined(__aarch64__) && !defined(CONFIG_KSU_SUSFS_SUS_PATH)\n"
    disabled = "#if 0 /* Standalone FinaSU Path Hide disabled */\n"
    if disabled not in source:
        required = ("cmd->supported = 0;", "return -EOPNOTSUPP;", "ksu_path_hide_init(", "ksu_path_hide_exit(")
        # Newer FinaSU revisions already compile the standalone Path Hide
        # backend only when SUSFS path hiding is unavailable. In our build
        # CONFIG_KSU_SUSFS_SUS_PATH is enabled, so the built-in stubs are
        # selected automatically; do not rewrite this upstream guard.
        if source.count(susfs_guard) == 1:
            fallback = source.partition(susfs_guard)[2].rpartition("\n#else\n")[2]
            if not all(marker in fallback for marker in required):
                raise SystemExit("unexpected FinaSU SUSFS path-hide stub layout")
        elif source.count(guard) == 1:
            fallback = source.partition(guard)[2].rpartition("\n#else\n")[2]
            if not all(marker in fallback for marker in required):
                raise SystemExit("unexpected FinaSU path_hide.c fallback layout")
            path_hide.write_text(source.replace(guard, disabled, 1), encoding="utf-8", newline="\n")
        else:
            raise SystemExit("unexpected FinaSU path_hide.c architecture guard")

# SUSFS v2.4.0 added the path UID filter supercall and package observer refresh.
# Older FinaSU commits need these two narrow compatibility additions.
susfs_c = kroot / "extension/susfs.c"
observer = kroot / "manager/pkg_observer.c"
if susfs_c.is_file() and observer.is_file():
    source = susfs_c.read_text(encoding="utf-8")
    old = (
        "    case CMD_SUSFS_ADD_SUS_PATH_LOOP:\n"
        "        susfs_add_sus_path_loop(arg);\n"
        "        return 0;\n"
    )
    new = old + (
        "    case CMD_SUSFS_SET_SUS_PATH_UID_FILTER:\n"
        "        susfs_set_sus_path_uid_filter(arg);\n"
        "        return 0;\n"
    )
    if "case CMD_SUSFS_SET_SUS_PATH_UID_FILTER:" not in source:
        if source.count(old) != 1:
            raise SystemExit("FinaSU SUSFS path UID supercall anchor changed")
        susfs_c.write_text(source.replace(old, new, 1), encoding="utf-8", newline="\n")

    source = observer.read_text(encoding="utf-8")
    old = "    susfs_parse_priority_app_strings();\n#endif\n"
    new = old + "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n    susfs_parse_sus_path_app_strings();\n#endif\n"
    if "susfs_parse_sus_path_app_strings();" not in source:
        if source.count(old) != 1:
            raise SystemExit("FinaSU package observer path UID anchor changed")
        observer.write_text(source.replace(old, new, 1), encoding="utf-8", newline="\n")

print("FinaSU prepared: SUSFS Inline backend, UAPI, manager certificate, path-hide and SUSFS v2.4.0 compatibility")
