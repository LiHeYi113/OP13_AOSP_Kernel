#!/usr/bin/env python3
"""Validate/migrate SukiSU-Nova's Kbuild version source like LingLuo's action."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: prepare-sukisu-version.py <SukiSU-root>")

root = Path(sys.argv[1])
version_mk = root / "kernel/kbuild-config/version.mk"
makefile = root / "kernel/Makefile"
api = "https://git.nya.shirkneko.top:20003/api/v1/repos/$(REPO_OWNER)/$(REPO_NAME)"

if version_mk.is_file():
    text = version_mk.read_text(encoding="utf-8")
    required = {
        "REPO_OWNER": r"^REPO_OWNER\s*:=\s*shirkneko$",
        "REPO_NAME": r"^REPO_NAME\s*:=\s*SukiSU$",
        "VERSION_OFFSET": r"^VERSION_OFFSET\s*:=\s*996$",
        "RELEASE_API_BASE": r"^RELEASE_API_BASE\s*:=\s*https://git\.(nya\.shirkneko\.top:20003|zako\.shirkneko\.top:20004)/",
    }
    for key, pattern in required.items():
        if not re.search(pattern, text, re.M):
            raise SystemExit(f"SukiSU version.mk mismatch: {key} is not aligned with the nya repository / +996 formula")
    print(f"Validated SukiSU version source: {version_mk}")
else:
    if not makefile.is_file():
        raise SystemExit("SukiSU kernel/kbuild-config/version.mk and kernel/Makefile are both missing")
    text = makefile.read_text(encoding="utf-8")
    replacements = {
        "REPO_OWNER  :=": "REPO_OWNER  := shirkneko\n",
        "REPO_NAME   :=": "REPO_NAME   := SukiSU\n",
        "VERSION_OFFSET  :=": "VERSION_OFFSET  := 996\n",
        "GITHUB_API_BASE  :=": "GITHUB_API_BASE  := " + api + "\n",
        "KSU_GITHUB_VER   :=": r'''KSU_GITHUB_VER   := $(shell $(CURL_BIN) -s "$(GITHUB_API_BASE)/releases/latest" 2>/dev/null | grep -o '"tag_name":"[^"]*"' | head -1 | cut -d'"' -f4 | sed 's/^v//')''' + "\n",
        "GITHUB_COMMITS   :=": r'''GITHUB_COMMITS   := $(shell $(CURL_BIN) -s -D - -o /dev/null "$(GITHUB_API_BASE)/commits?sha=$(REPO_BRANCH)&limit=1" 2>/dev/null | tr -d '\r' | sed -n 's/^[Xx]-[Tt]otal-[Cc]ount:[[:space:]]*\([0-9]*\).*/\1/p')''' + "\n",
        "RELEASE_API_BASE :=": "RELEASE_API_BASE := " + api + "\n",
        "KSU_RELEASE_VER  :=": r'''KSU_RELEASE_VER  := $(shell $(CURL_BIN) -s "$(RELEASE_API_BASE)/releases/latest" 2>/dev/null | grep -o '"tag_name":"[^"]*"' | head -1 | cut -d'"' -f4 | sed 's/^v//')''' + "\n",
        "RELEASE_COMMITS  :=": r'''RELEASE_COMMITS  := $(shell $(CURL_BIN) -s -D - -o /dev/null "$(RELEASE_API_BASE)/commits?sha=$(REPO_BRANCH)&limit=1" 2>/dev/null | tr -d '\r' | sed -n 's/^[Xx]-[Tt]otal-[Cc]ount:[[:space:]]*\([0-9]*\).*/\1/p')''' + "\n",
        "KSU_VERSION     :=": r'''KSU_VERSION     := $(if $(LOCAL_COUNT),$(shell expr $(VERSION_BASE) + $(LOCAL_COUNT) + $(VERSION_OFFSET)),13000)''' + "\n",
    }
    lines = text.splitlines(keepends=True)
    output, seen = [], set()
    for line in lines:
        for prefix, replacement in replacements.items():
            if line.startswith(prefix):
                output.append(replacement)
                seen.add(prefix)
                break
        else:
            output.append(line)
    aliases = {
        "GITHUB_API_BASE  :=": "RELEASE_API_BASE :=",
        "KSU_GITHUB_VER   :=": "KSU_RELEASE_VER  :=",
        "GITHUB_COMMITS   :=": "RELEASE_COMMITS  :=",
    }
    missing = [key for key in replacements if key not in aliases.values() and key not in seen and aliases.get(key, key) not in seen]
    if missing:
        raise SystemExit("SukiSU legacy Makefile lacks expected version keys: " + ", ".join(missing))
    makefile.write_text("".join(output), encoding="utf-8")
    print(f"Migrated SukiSU legacy version source: {makefile}")
