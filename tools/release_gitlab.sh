#!/usr/bin/env bash
# Publish a GitLab release from a local machine with the GitLab CLI (no CI runner needed):
#   tools/release_gitlab.sh <version> [--dry-run] [--skip-changelog] [--replace [--yes]]
#
# <version> is YYYY.MM for the first release of a cadence or YYYY.MM.N (N >= 1) for a patch,
# e.g. 2026.09 or 2026.09.1. A leading "v" is accepted and ignored. The release tag is v<version>
# so it never collides with the YYYY.MM cadence branch.
# Pre-release builds add a ".dev" or ".devM" suffix, e.g. 2026.09.dev or 2026.09.dev2 (tag v2026.09.dev).
# The manifest version must match, e.g. version: "2026.09.dev".
#
# Validates the package, builds sas-validation-scenarios-platform-<version>.tar.gz and .sha256,
# then runs `glab release create`. That command creates tag v<version> on the pushed HEAD commit, uploads both files
# to the project's Generic Package Registry and links them from the release. The release notes
# are the "## [<version>]" section of CHANGELOG.md.
#
# --dry-run runs every check and the build, prints the glab command, and does not publish.
# --skip-changelog allows a release without a CHANGELOG.md section. The section is still used if present;
#   otherwise the release notes are just "Scenario package <version>".
# --replace republishes a version that was already released. Before creating the new release it deletes the
#   existing release, the tag (only if it does not point at HEAD) and the version's files in the Generic Package
#   Registry, after asking for confirmation. Without --replace an existing release is an error.
#   Deleting releases and packages requires the Maintainer role or higher.
# --yes skips the --replace confirmation prompt (required when stdin is not a terminal).
#
# Prerequisites: glab (brew install glab), GNU tar (brew install gnu-tar), python3 with PyYAML,
# and `glab auth login --hostname "$GITLAB_HOST"` with a token that has the api scope (Developer role or higher).
# GITLAB_HOST defaults to gitlab.sas.com.
set -euo pipefail

usage() { echo "usage: $0 <version> [--dry-run] [--skip-changelog] [--replace [--yes]]" >&2; exit 2; }

version=""
dry_run=false
skip_changelog=false
replace=false
assume_yes=false
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry_run=true ;;
    --skip-changelog) skip_changelog=true ;;
    --replace) replace=true ;;
    --yes) assume_yes=true ;;
    -h|--help) usage ;;
    -*) echo "Unknown option: $arg" >&2; usage ;;
    *) [[ -z "$version" ]] || usage; version="$arg" ;;
  esac
done
[[ -n "$version" ]] || usage
if $assume_yes && ! $replace; then echo "ERROR: --yes is only valid with --replace" >&2; exit 2; fi
version="${version#v}"

[[ "$version" =~ ^[0-9]{4}\.[0-9]{2}(\.[1-9][0-9]*)?(\.dev[0-9]*)?$ ]] \
  || { echo "ERROR: version must be YYYY.MM[.N][.dev[M]] with N >= 1: $version" >&2; exit 1; }

host="${GITLAB_HOST:-gitlab.sas.com}"
repo_root="$(cd "$(dirname "$0")/.." && pwd)"
tag="v${version}"
package="sas-validation-scenarios-platform-${version}"
cd "$repo_root"

problems=0
# Dry runs report problems as warnings so the remaining steps can still be exercised.
check_failed() {
  if $dry_run; then
    echo "WARNING: $*" >&2
    problems=$((problems + 1))
  else
    echo "ERROR: $*" >&2
    exit 1
  fi
}

for tool in git glab python3; do
  command -v "$tool" >/dev/null 2>&1 || { echo "ERROR: '$tool' is required" >&2; exit 1; }
done
python3 -c 'import yaml' 2>/dev/null || { echo "ERROR: PyYAML is required (python3 -m pip install PyYAML)" >&2; exit 1; }

repository="$(python3 -c 'import yaml; print(yaml.safe_load(open("release-manifest.yaml"))["repository"])')"
repo_url="https://${host}/${repository}"
project_path="$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$repository")"

echo "==> Checking GitLab authentication for ${host}"
if ! glab auth status --hostname "$host" >/dev/null 2>&1; then
  check_failed "glab is not authenticated to ${host}. Run: glab auth login --hostname ${host}"
fi

echo "==> Checking for an existing release ${tag}"
release_exists=false
if glab release view "$tag" --repo "$repo_url" >/dev/null 2>&1; then
  release_exists=true
  if $replace; then
    echo "Release ${tag} exists and will be replaced"
  else
    check_failed "release ${tag} already exists. Use --replace to delete and republish it"
  fi
fi

echo "==> Checking git state"
if [[ -n "$(git status --porcelain)" ]]; then
  check_failed "working tree has uncommitted changes. Commit or stash them first"
fi
head_sha="$(git rev-parse HEAD)"
if ! git fetch --quiet origin; then
  check_failed "could not fetch from origin"
fi
if [[ -z "$(git branch -r --contains "$head_sha" 2>/dev/null)" ]]; then
  check_failed "HEAD ${head_sha:0:12} is not on any origin branch. Push it first"
fi
# Annotated tags are listed twice; the peeled "^{}" entry holds the commit SHA.
remote_tag_sha="$(git ls-remote --tags origin "refs/tags/${tag}" "refs/tags/${tag}^{}" \
  | awk '{ sha[$2] = $1 } END { print (sha[tag "^{}"] != "" ? sha[tag "^{}"] : sha[tag]) }' tag="refs/tags/${tag}")" \
  || check_failed "could not list tags on origin"
delete_remote_tag=false
if [[ -n "$remote_tag_sha" && "$remote_tag_sha" != "$head_sha" ]]; then
  if $replace; then
    echo "Tag ${tag} on origin is at ${remote_tag_sha:0:12}; it will be recreated at HEAD ${head_sha:0:12}"
    delete_remote_tag=true
  else
    check_failed "tag ${tag} already exists on origin at ${remote_tag_sha:0:12}, not HEAD ${head_sha:0:12} (use --replace to move it)"
  fi
fi
delete_local_tag=false
if git rev-parse -q --verify "refs/tags/${tag}" >/dev/null \
    && [[ "$(git rev-parse "refs/tags/${tag}^{commit}")" != "$head_sha" ]]; then
  if $replace; then
    delete_local_tag=true
  else
    check_failed "local tag ${tag} does not point at HEAD (use --replace to move it)"
  fi
fi

package_ids=()
if $replace; then
  echo "==> Looking up Generic Package Registry files for ${tag}"
  if packages_json="$(glab api --hostname "$host" \
      "projects/${project_path}/packages?package_type=generic&package_name=sas-validation-scenarios-platform&package_version=${tag}")"; then
    while IFS= read -r id; do
      [[ -n "$id" ]] && package_ids+=("$id")
    done < <(python3 -c '
import json, sys
for p in json.load(sys.stdin):
    if p.get("name") == "sas-validation-scenarios-platform" and p.get("version") == sys.argv[1]:
        print(p["id"])
' "$tag" <<<"$packages_json")
  else
    check_failed "could not list packages for ${repository}"
  fi
fi

echo "==> Validating package"
python3 tools/validate_package.py --tag "$tag"

work_dir="$(mktemp -d)"
trap 'rm -rf "$work_dir"' EXIT

echo "==> Extracting release notes from CHANGELOG.md"
notes_file="${work_dir}/release-notes.md"
awk -v heading="## [${version}]" '
  index($0, heading) == 1 { found = 1; next }
  found && /^## / { exit }
  found { print }
' CHANGELOG.md | sed -e '/./,$!d' > "$notes_file"
if [[ ! -s "$notes_file" ]] || ! grep -q '[^[:space:]]' "$notes_file"; then
  if $skip_changelog; then
    echo "WARNING: CHANGELOG.md has no '## [${version}]' section; using default release notes" >&2
    echo "Scenario package ${version}" > "$notes_file"
  else
    echo "ERROR: CHANGELOG.md has no '## [${version}]' section with content (use --skip-changelog to release anyway)" >&2
    exit 1
  fi
fi

echo "==> Building archive"
tools/build_package.sh "$version" "$work_dir"

release_cmd=(
  glab release create "$tag"
  "${work_dir}/${package}.tar.gz#${package}.tar.gz#package"
  "${work_dir}/${package}.tar.gz.sha256#${package}.tar.gz.sha256#other"
  --repo "$repo_url"
  --ref "$head_sha"
  --name "Scenario package ${version}"
  --tag-message "Scenario package ${version}"
  --notes-file "$notes_file"
  --use-package-registry
  --package-name sas-validation-scenarios-platform
  --no-update
)

replace_summary=()
$release_exists && replace_summary+=("release ${tag}")
$delete_remote_tag && replace_summary+=("tag ${tag} on origin (at ${remote_tag_sha:0:12})")
for id in ${package_ids[@]+"${package_ids[@]}"}; do
  replace_summary+=("package registry entry ${id} (sas-validation-scenarios-platform ${tag})")
done
$delete_local_tag && replace_summary+=("local tag ${tag}")

if $dry_run; then
  if $replace; then
    if (( ${#replace_summary[@]} )); then
      echo "==> --replace would delete:"
      printf '    %s\n' "${replace_summary[@]}"
    else
      echo "==> --replace: nothing to delete"
    fi
  fi
  echo "==> Dry run (${problems} warning(s)). Release notes:"
  sed 's/^/    /' "$notes_file"
  echo "==> Would run:"
  printf '    %q' "${release_cmd[@]}"
  echo
  exit 0
fi

if $replace && (( ${#replace_summary[@]} )); then
  echo "==> --replace will delete:"
  printf '    %s\n' "${replace_summary[@]}"
  if ! $assume_yes; then
    [[ -t 0 ]] || { echo "ERROR: confirmation required; rerun with --yes to replace non-interactively" >&2; exit 1; }
    read -r -p "Replace release ${tag} on ${repo_url}? [y/N] " answer
    [[ "$answer" =~ ^[Yy]([Ee][Ss])?$ ]] || { echo "Aborted" >&2; exit 1; }
  fi
  if $release_exists; then
    echo "==> Deleting release ${tag}"
    delete_cmd=(glab release delete "$tag" --repo "$repo_url" --yes)
    $delete_remote_tag && delete_cmd+=(--with-tag)
    "${delete_cmd[@]}"
  elif $delete_remote_tag; then
    echo "==> Deleting tag ${tag} on origin"
    git push --quiet origin ":refs/tags/${tag}"
  fi
  for id in ${package_ids[@]+"${package_ids[@]}"}; do
    echo "==> Deleting package registry entry ${id}"
    glab api --hostname "$host" -X DELETE "projects/${project_path}/packages/${id}" >/dev/null
  done
  if $delete_local_tag; then
    git tag -d "$tag" >/dev/null
  fi
fi

echo "==> Publishing release ${version} (tag ${tag}) to ${repo_url}"
"${release_cmd[@]}"
git fetch --quiet --tags origin
echo "Released: ${repo_url}/-/releases/${tag}"
