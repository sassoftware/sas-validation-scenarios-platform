#!/usr/bin/env bash
# Publish a GitLab release from a local machine with the GitLab CLI (no CI runner needed):
#   tools/release_gitlab.sh <version> [--dry-run] [--skip-changelog]
#
# <version> is YYYY.MM for the first release of a cadence or YYYY.MM.N (N >= 1) for a patch,
# e.g. 2026.09 or 2026.09.1. A leading "v" is accepted and ignored. The release tag is v<version>
# so it never collides with the YYYY.MM cadence branch.
#
# Validates the package, builds sas-validation-scenarios-platform-<version>.tar.gz and .sha256,
# then runs `glab release create`. That command creates tag v<version> on the pushed HEAD commit, uploads both files
# to the project's Generic Package Registry and links them from the release. The release notes
# are the "## [<version>]" section of CHANGELOG.md.
#
# --dry-run runs every check and the build, prints the glab command, and does not publish.
# --skip-changelog allows a release without a CHANGELOG.md section. The section is still used if present;
#   otherwise the release notes are just "Scenario package <version>".
#
# Prerequisites: glab (brew install glab), GNU tar (brew install gnu-tar), python3 with PyYAML,
# and `glab auth login --hostname "$GITLAB_HOST"` with a token that has the api scope (Developer role or higher).
# GITLAB_HOST defaults to gitlab.sas.com.
set -euo pipefail

usage() { echo "usage: $0 <version> [--dry-run] [--skip-changelog]" >&2; exit 2; }

version=""
dry_run=false
skip_changelog=false
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry_run=true ;;
    --skip-changelog) skip_changelog=true ;;
    -h|--help) usage ;;
    -*) echo "Unknown option: $arg" >&2; usage ;;
    *) [[ -z "$version" ]] || usage; version="$arg" ;;
  esac
done
[[ -n "$version" ]] || usage
version="${version#v}"

[[ "$version" =~ ^[0-9]{4}\.[0-9]{2}(\.[1-9][0-9]*)?$ ]] \
  || { echo "ERROR: version must be YYYY.MM or YYYY.MM.N with N >= 1: $version" >&2; exit 1; }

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

echo "==> Checking GitLab authentication for ${host}"
if ! glab auth status --hostname "$host" >/dev/null 2>&1; then
  check_failed "glab is not authenticated to ${host}. Run: glab auth login --hostname ${host}"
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
if [[ -n "$remote_tag_sha" && "$remote_tag_sha" != "$head_sha" ]]; then
  check_failed "tag ${tag} already exists on origin at ${remote_tag_sha:0:12}, not HEAD ${head_sha:0:12}"
fi
if git rev-parse -q --verify "refs/tags/${tag}" >/dev/null \
    && [[ "$(git rev-parse "refs/tags/${tag}^{commit}")" != "$head_sha" ]]; then
  check_failed "local tag ${tag} does not point at HEAD"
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

if $dry_run; then
  echo "==> Dry run (${problems} warning(s)). Release notes:"
  sed 's/^/    /' "$notes_file"
  echo "==> Would run:"
  printf '    %q' "${release_cmd[@]}"
  echo
  exit 0
fi

echo "==> Publishing release ${version} (tag ${tag}) to ${repo_url}"
"${release_cmd[@]}"
git fetch --quiet --tags origin
echo "Released: ${repo_url}/-/releases/${tag}"
