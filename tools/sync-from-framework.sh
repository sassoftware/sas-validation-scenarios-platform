#!/usr/bin/env bash
# Merge new scenario commits from the execution-framework repository into this repository.
#
#   tools/sync-from-framework.sh <framework-repo-dir> <upstream-branch> [target-branch]
#
#   framework-repo-dir  local clone of aat/sas-validation-scenarios (full history needed)
#   upstream-branch     framework branch to take content from, e.g. 2026-08-Dev
#   target-branch       branch in this repository to merge into (default: current branch)
#
# How it works: `git subtree split --prefix=validation-scenarios` rewrites the framework
# branch history so validation-scenarios/ becomes the repository root. The split is
# deterministic, so commits that were synced before keep the same IDs and only new commits
# get merged. Paths in tools/sync-exclude.txt are framework-only. They get deleted again
# when a merge brings them back, including modify/delete conflicts on them. Any other
# conflict stops the script so you can resolve it by hand.
#
# The script only fetches from the framework repository and never pushes. It also
# leaves the framework clone's working tree alone; the split is kept on the local
# branch split/<upstream-branch>.
set -euo pipefail

framework_dir="${1:?usage: $0 <framework-repo-dir> <upstream-branch> [target-branch]}"
upstream_branch="${2:?usage: $0 <framework-repo-dir> <upstream-branch> [target-branch]}"
target_branch="${3:-}"
prefix="validation-scenarios"

repo_root="$(git rev-parse --show-toplevel)"
cd "$repo_root"
exclude_file="tools/sync-exclude.txt"
framework_dir="$(cd "$framework_dir" && pwd)"

if [ -n "$(git status --porcelain)" ]; then
  echo "Working tree is not clean; commit or stash first." >&2
  exit 1
fi
if [ -n "$target_branch" ]; then
  git checkout --quiet "$target_branch"
fi
current_branch="$(git symbolic-ref --short HEAD)"

echo "==> Fetching framework repository ($framework_dir)"
git -C "$framework_dir" fetch --quiet origin

upstream_ref="origin/$upstream_branch"
if ! git -C "$framework_dir" rev-parse --verify --quiet "$upstream_ref" >/dev/null; then
  upstream_ref="$upstream_branch"
fi
echo "==> Splitting $prefix/ from $upstream_ref"
if ! split_rev="$(git -C "$framework_dir" subtree split -q --prefix="$prefix" "$upstream_ref" 2>/dev/null)" \
  || [ -z "$split_rev" ]; then
  echo "git subtree split failed; rerun to see the error:" >&2
  echo "  git -C '$framework_dir' subtree split --prefix=$prefix $upstream_ref" >&2
  exit 1
fi
git -C "$framework_dir" branch --force "split/$upstream_branch" "$split_rev" >/dev/null
echo "    split/$upstream_branch -> $split_rev"

git fetch --quiet "$framework_dir" "$split_rev"
if git merge-base --is-ancestor "$split_rev" HEAD; then
  echo "==> Already up to date with $upstream_branch ($split_rev)"
  exit 0
fi

echo "==> New upstream commits:"
git --no-pager log --oneline HEAD.."$split_rev"

echo "==> Merging into $current_branch"
merge_msg="Sync scenarios from sas-validation-scenarios $upstream_branch (${split_rev:0:12})"
merge_flags=(--no-ff --no-commit)
if ! git merge-base HEAD "$split_rev" >/dev/null 2>&1; then
  merge_flags+=(--allow-unrelated-histories)
fi
git merge "${merge_flags[@]}" -m "$merge_msg" "$split_rev" >/dev/null 2>&1 || true
if ! git rev-parse --quiet --verify MERGE_HEAD >/dev/null; then
  echo "Merge did not start; run it manually to see the error: git merge $split_rev" >&2
  exit 1
fi

removed=0
while IFS= read -r path; do
  case "$path" in ''|'#'*) continue ;; esac
  if [ -n "$(git ls-files -- "$path")" ] || [ -e "$path" ]; then
    git rm -r --quiet --force --ignore-unmatch -- "$path"
    rm -rf -- "$path"
    echo "    removed framework-only path: $path"
    removed=1
  fi
done < "$exclude_file"
[ "$removed" -eq 1 ] || echo "    no framework-only paths to remove"

conflicts="$(git diff --name-only --diff-filter=U)"
if [ -n "$conflicts" ]; then
  echo
  echo "Merge has conflicts that need manual resolution:" >&2
  printf '  %s\n' $conflicts >&2
  echo "Resolve them, run tools/validate_package.py, then: git commit --no-edit" >&2
  exit 2
fi

git commit --quiet --no-edit -m "$merge_msg"
echo "==> Merged: $(git --no-pager log --oneline -1)"

echo "==> Validating package"
if python3 -c 'import yaml' 2>/dev/null; then
  python3 tools/validate_package.py || {
    echo "Validation failed. Fix the manifest/scenario-config entries and commit the fix." >&2
    exit 3
  }
else
  echo "    PyYAML not installed; skipping validation (pip install PyYAML)" >&2
fi
echo "Review any WARNING lines above: new tests or scenarios must be added to"
echo "scenario-config.yaml entrypoints and release-manifest.yaml before release."
