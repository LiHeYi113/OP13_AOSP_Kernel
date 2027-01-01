#!/usr/bin/env bash
# Android 15 / GKI 6.6 SUSFS patch preparation as used by LingLuo's workflow.
set -euo pipefail

COMMON_DIR="$1"
SUSFS_PATCH="$2"
KERNEL_PATCHES_DIR="$3"
WORKSPACE="$GITHUB_WORKSPACE"
[ -n "$COMMON_DIR" ] && [ -n "$SUSFS_PATCH" ] && [ -n "$KERNEL_PATCHES_DIR" ] || {
  echo "usage: prepare_android15_66.sh <kernel-dir> <susfs-patch> <kernel-patches-dir>" >&2
  exit 2
}
[ -n "$WORKSPACE" ] || { echo "GITHUB_WORKSPACE is not set" >&2; exit 2; }

cd "$COMMON_DIR"

TASK_MMU="fs/proc/task_mmu.c"
PROC_BASE="fs/proc/base.c"
MEMORY="mm/memory.c"

python3 - "$TASK_MMU" "$PROC_BASE" "$MEMORY" <<'PY'
from pathlib import Path
import sys

task_mmu, proc_base, memory = map(Path, sys.argv[1:])

# Match the Android 15 GKI 6.6 preimage expected by the SUSFS patch.
src = task_mmu.read_text()
decl = "\tint ret = 0, copied = 0;"
temporary = (
    "\tunsigned int nr_subpages = __PAGE_SIZE / PAGE_SIZE;\n"
    "\tpagemap_entry_t *res = NULL;"
)
if "unsigned int nr_subpages = __PAGE_SIZE / PAGE_SIZE;" not in src:
    if src.count(decl) != 1:
        raise SystemExit("task_mmu.c: expected one temporary declaration anchor")
    src = src.replace(decl, decl + "\n" + temporary, 1)
    task_mmu.write_text(src)
    Path(".susfs_fake_patched").write_text("1")

src = proc_base.read_text()
include = "#include <linux/dma-buf.h>"
if include not in src:
    anchor = "#include <linux/cpufreq_times.h>"
    if anchor not in src:
        raise SystemExit("fs/proc/base.c: dma-buf include anchor not found")
    proc_base.write_text(src.replace(anchor, anchor + "\n" + include, 1))

src = memory.read_text()
include = "#include <linux/zswap.h>"
if include not in src:
    anchor = "#include <linux/sched/sysctl.h>"
    if anchor not in src:
        raise SystemExit("mm/memory.c: zswap include anchor not found")
    memory.write_text(src.replace(anchor, anchor + "\n" + include, 1))

src = task_mmu.read_text()
old = (
    "\t\t\tif (vma->vm_end > last_vma_end)\n"
    "\t\t\t\tsmap_gather_stats(vma, &mss, last_vma_end);"
)
new = (
    "\t\t\tif (vma->vm_end > last_vma_end) {\n"
    "\t\t\t\tsmap_gather_stats(vma, &mss, last_vma_end);\n"
    "\t\t\t\tlast_vma_end = vma->vm_end;\n"
    "\t\t\t}"
)
if old in src and "SUSFS_IS_INODE_SUS_MAP" not in src:
    task_mmu.write_text(src.replace(old, new, 1))
    Path(".susfs_fake_expand").write_text("1")
PY

bash "$WORKSPACE/.github/scripts/susfs_compat/apply_kernel_susfs_patch.sh" \
  "$COMMON_DIR" "$SUSFS_PATCH"

python3 - "$TASK_MMU" <<'PY'
from pathlib import Path
import re, sys

path = Path(sys.argv[1])
src = path.read_text()
if (
    "VMA_PAD_START(" in src
    and not re.search(r"#include <linux/pgsize_migration(_inline)?\.h>|define VMA_PAD_START", src)
):
    anchor = '#include "internal.h"'
    if anchor not in src:
        raise SystemExit("task_mmu.c: VMA_PAD_START fallback anchor not found")
    fallback = (
        anchor + "\n\n"
        "#undef VMA_PAD_START\n"
        "#ifndef VMA_PAD_START\n"
        "#define VMA_PAD_START(vma) ((vma)->vm_end)\n"
        "#endif"
    )
    path.write_text(src.replace(anchor, fallback, 1))
PY

if [ -f .susfs_fake_expand ]; then
  python3 - "$TASK_MMU" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
src = path.read_text()
new = (
    "\t\t\tif (vma->vm_end > last_vma_end) {\n"
    "\t\t\t\tsmap_gather_stats(vma, &mss, last_vma_end);\n"
    "\t\t\t\tlast_vma_end = vma->vm_end;\n"
    "\t\t\t}"
)
old = (
    "\t\t\tif (vma->vm_end > last_vma_end)\n"
    "\t\t\t\tsmap_gather_stats(vma, &mss, last_vma_end);"
)
if "SUSFS_IS_INODE_SUS_MAP" not in src and new in src:
    path.write_text(src.replace(new, old, 1))
PY
fi

if [ -f .susfs_fake_patched ]; then
  python3 - "$TASK_MMU" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
src = path.read_text()
src = src.replace("\tunsigned int nr_subpages = __PAGE_SIZE / PAGE_SIZE;\n", "", 1)
src = src.replace("\tpagemap_entry_t *res = NULL;\n", "", 1)
path.write_text(src)
PY
fi

rm -f .susfs_fake_expand .susfs_fake_patched
patch -p1 --forward < "$KERNEL_PATCHES_DIR/common/hide_adb_jdwp_sockets.patch"
echo "Android 15 GKI 6.6 SUSFS kernel patches applied."
