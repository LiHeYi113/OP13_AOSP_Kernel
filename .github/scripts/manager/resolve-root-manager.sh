#!/usr/bin/env bash
# Resolve the exact upstream source commit represented by the selected Manager.
# Emits ROOT_COMMIT and MANAGER_VERSION to stdout; downloads the matching APK
# into $RUNNER_TEMP/out_pkg for audit and signature extraction.
set -euo pipefail
variant="${1:?variant required}"
out="${RUNNER_TEMP:?}/out_pkg"
mkdir -p "$out"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
AUTH=()
if [ -n "${GH_TOKEN:-}" ]; then
  AUTH=(-H "Authorization: Bearer $GH_TOKEN" -H "Accept: application/vnd.github+json")
fi

apk_version() {
  local name="${1##*/}"
  [[ "$name" =~ _([0-9]+)(-(arm64-v8a|universal))?-release\.apk$ ]] || return 1
  printf '%s\n' "${BASH_REMATCH[1]}"
}

github_manager_artifact() {
  local repo="$1" artifact_name="$2" branch="$3" workflow="$4" prefix="$5" abi="$6"
  local page=1 data candidates created run_id sha id run zip entry ver
  while :; do
    data="$(curl -fsSL --retry 3 --retry-delay 2 "${AUTH[@]}" \
      "https://api.github.com/repos/$repo/actions/artifacts?name=$artifact_name&per_page=100&page=$page")"
    candidates="$(jq -r --arg name "$artifact_name" --arg branch "$branch" '
      [.artifacts[] | select(.name == $name and .expired == false)
       | select(.workflow_run.head_branch == $branch)
       | select(.workflow_run.repository_id == .workflow_run.head_repository_id)]
      | sort_by(.created_at, .id) | reverse[]
      | [.created_at, .workflow_run.id, .workflow_run.head_sha, .id] | @tsv' <<< "$data")"
    while IFS=$'\t' read -r created run_id sha id; do
      [ -n "$id" ] || continue
      run="$(curl -fsSL --retry 2 --retry-delay 1 "${AUTH[@]}" "https://api.github.com/repos/$repo/actions/runs/$run_id")" || continue
      jq -e --arg sha "$sha" --arg br "$branch" --arg wf "$workflow" '
        .path == $wf and .head_branch == $br and .head_sha == $sha
        and .conclusion == "success" and (.event == "push" or .event == "workflow_dispatch")
      ' <<< "$run" >/dev/null || continue
      zip="$tmp/manager.zip"
      curl -fLsS --retry 3 --retry-delay 2 --max-time 180 "${AUTH[@]}" \
        "https://api.github.com/repos/$repo/actions/artifacts/$id/zip" -o "$zip" || continue
      entry="$(unzip -Z1 "$zip" | awk -F/ -v prefix="$prefix" -v abi="$abi" '
        /-release\.apk$/ && tolower($NF) !~ /debug|spoofed|wear|armeabi|riscv|x86/ {
          if (prefix != "" && index($NF,prefix) != 1) next
          if (abi == "arm64-v8a" && $NF !~ /-arm64-v8a-release\.apk$/) next
          if (abi == "universal" && $NF !~ /-universal-release\.apk$/) next
          print; exit
        }')"
      if [ -n "$entry" ]; then
        unzip -p "$zip" "$entry" > "$out/manager.apk"
        ver="$(apk_version "$entry")" || continue
        printf '%s\t%s\n' "$sha" "$ver"
        return 0
      fi
    done <<< "$candidates"
    [ "$(jq '.artifacts | length' <<< "$data")" -eq 100 ] || break
    page=$((page + 1))
  done
  echo "No successful $repo Manager artifact ($artifact_name) found." >&2
  return 1
}

case "$variant" in
  kernelsu)
    # Prefer a successful Build Manager workflow artifact when one is available.
    # Current upstream releases also publish the exact Manager APK as a release
    # asset; use that as a no-token fallback instead of failing when CI artifacts
    # are absent or have expired.
    if meta="$(github_manager_artifact "tiann/KernelSU" "manager" "main" ".github/workflows/build-manager.yml" "KernelSU_v" "" 2>/dev/null)"; then
      sha="$(cut -f1 <<< "$meta")"
      version="$(cut -f2 <<< "$meta")"
    else
      release="$(curl -fsSL --retry 3 --retry-delay 2 "${AUTH[@]}" \
        https://api.github.com/repos/tiann/KernelSU/releases/latest)"
      tag="$(jq -r '.tag_name // empty' <<< "$release")"
      asset="$(jq -r '[.assets[] | select(.name | test("^KernelSU_v.+_[0-9]+-release\\.apk$"))][0].browser_download_url // empty' <<< "$release")"
      [ -n "$tag" ] && [ -n "$asset" ] || {
        echo "KernelSU latest release does not contain a versioned Manager APK." >&2
        exit 1
      }
      curl -fLsS --retry 3 --retry-delay 2 --max-time 180 "${AUTH[@]}" "$asset" -o "$out/manager.apk"
      version="$(apk_version "$asset")"
      sha="$(git ls-remote https://github.com/tiann/KernelSU.git "refs/tags/$tag^{}" "refs/tags/$tag" |
        awk '/\^\{\}$/ { peeled=$1 } $2 !~ /\^\{\}$/ { tag=$1 } END { print peeled ? peeled : tag }')"
      [[ "$sha" =~ ^[0-9a-f]{40}$ ]] || {
        echo "Unable to resolve KernelSU Manager release tag $tag." >&2
        exit 1
      }
      echo "Using official KernelSU release Manager: $tag ($sha, versionCode=$version)" >&2
    fi
    expected=""
    ;;
  bakasu)
    meta="$(github_manager_artifact "Baka-SU/BakaSU" "Manager-release" "main" ".github/workflows/build-manager.yml" "" "arm64-v8a")"
    sha="$(cut -f1 <<< "$meta")"; version="$(cut -f2 <<< "$meta")"
    expected=""
    ;;
  sukisu)
    api="https://git.nya.shirkneko.top:20003/api/v1/repos/shirkneko/SukiSU"
    release="$(curl -fsSL --retry 3 --retry-delay 2 "$api/releases/tags/manager-ci")"
    asset="$(jq -r '[.assets[] | select(.name | test("-(arm64-v8a|universal)-release\\.apk$";"i"))]
      | sort_by(if (.name | test("-arm64-v8a-release\\.apk$";"i")) then 0 else 1 end)
      | .[0].browser_download_url // empty' <<< "$release")"
    [ -n "$asset" ] || { echo "SukiSU manager-ci release has no APK." >&2; exit 1; }
    curl -fLsS --retry 3 --max-time 180 "$asset" -o "$out/manager.apk"
    version="$(apk_version "$asset")"
    manager_sha="$(jq -r 'try ((.body // "") | capture("(?m)^- Commit: `(?<sha>[0-9a-f]{40})`").sha) catch ""' <<< "$release")"
    if ! [[ "$manager_sha" =~ ^[0-9a-f]{40}$ ]]; then
      curl -fsSL --retry 3 --retry-delay 2 -o "$tmp/commit.json" -G \
        --data-urlencode "sha=main" --data "limit=1" "$api/commits"
      manager_sha="$(jq -r '.[0].sha // empty' "$tmp/commit.json")"
    fi
    [[ "$manager_sha" =~ ^[0-9a-f]{40}$ ]] || { echo "SukiSU manager-ci release does not identify a main-branch source commit." >&2; exit 1; }
    curl -fsSL --retry 3 --retry-delay 2 -D "$tmp/hdr" -o /dev/null -G \
      --data-urlencode "sha=$manager_sha" --data "limit=1" "$api/commits"
    count="$(tr -d '\r' < "$tmp/hdr" | sed -n 's/^[Xx]-[Tt]otal-[Cc]ount:[[:space:]]*\([0-9]*\).*/\1/p' | tail -n1)"
    [[ "$count" =~ ^[0-9]+$ ]] || { echo "Unable to read SukiSU commit count for $manager_sha." >&2; exit 1; }
    source_sha="$(git ls-remote https://git.nya.shirkneko.top:20003/shirkneko/SukiSU.git refs/heads/builtin | awk 'NR==1 {print $1}')"
    [[ "$source_sha" =~ ^[0-9a-f]{40}$ ]] || { echo "Unable to resolve SukiSU builtin branch." >&2; exit 1; }
    latest_release="$(curl -fsSL --retry 3 --retry-delay 2 "$api/releases/latest" 2>/dev/null || true)"
    sukisu_release_tag="$(jq -r '.tag_name // empty' <<< "$latest_release" 2>/dev/null || true)"
    if [ -z "$sukisu_release_tag" ]; then
      tags="$(curl -fsSL --retry 3 --retry-delay 2 "$api/tags?limit=10")"
      sukisu_release_tag="$(jq -r '[.[] | select(.name | test("^v[0-9]"))][0].name // empty' <<< "$tags")"
    fi
    sukisu_release_tag="${sukisu_release_tag#v}"
    sha="$source_sha"
    expected=$((30000 + count + 996))
    ;;
  finasu)
    # Use the authenticated GitHub CLI for release metadata and asset download.
    # curl against the public API / browser_download_url intermittently returns
    # HTTP 403 on hosted runners even when GITHUB_TOKEN is available.
    release="$(gh api repos/LyraVoid/FinaSU/releases/latest)"
    tag="$(jq -r '.tag_name // empty' <<< "$release")"
    asset_name="$(jq -r '[.assets[] | select(.name | endswith("-release.apk"))][0].name // empty' <<< "$release")"
    [ -n "$tag" ] && [ -n "$asset_name" ] || {
      echo "FinaSU latest release has no Manager APK." >&2
      exit 1
    }
    gh release download "$tag" --repo LyraVoid/FinaSU --pattern "$asset_name" --dir "$tmp"
    [ -s "$tmp/$asset_name" ] || {
      echo "FinaSU Manager APK download failed: $asset_name" >&2
      exit 1
    }
    cp "$tmp/$asset_name" "$out/manager.apk"
    version="$(apk_version "$asset_name")"
    sha="$(git ls-remote https://github.com/LyraVoid/FinaSU.git "refs/tags/$tag^{}" "refs/tags/$tag" | awk '/\^\{\}$/ { peeled=$1 } $2 !~ /\^\{\}$/ { tag=$1 } END { print peeled ? peeled : tag }')"
    [[ "$sha" =~ ^[0-9a-f]{40}$ ]] || {
      echo "Unable to resolve FinaSU Release tag $tag." >&2
      exit 1
    }
    expected=""
    ;;
  *)
    echo "Unsupported Root flavor: $variant" >&2
    exit 2
    ;;
esac

if ! [[ "$version" =~ ^[0-9]+$ ]]; then
  echo "Manager APK versionCode could not be parsed for $variant (commit=$sha)." >&2
  exit 1
fi
if [ "$variant" = "sukisu" ] && [ "$version" != "$expected" ]; then
  echo "Manager/source mismatch for $variant: APK versionCode=$version, source-derived=$expected, commit=$manager_sha" >&2
  exit 1
fi
if [ "$variant" = "finasu" ]; then
  printf '%s\t%s\t%s\n' "$sha" "$version" "$tag"
elif [ "$variant" = "sukisu" ]; then
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$sha" "$version" "builtin" "$manager_sha" "$count" "$sukisu_release_tag"
else
  printf '%s\t%s\n' "$sha" "$version"
fi
