#!/usr/bin/env bash
# Build the release archive and checksum for a version:
#   tools/build_package.sh <version> [output-dir]
# Produces sas-validation-scenarios-platform-<version>.tar.gz and .sha256.
# Needs GNU tar for reproducible archives ("gtar" on macOS: brew install gnu-tar).
set -euo pipefail

version="${1:?usage: $0 <version> [output-dir]}"
out_dir="$(cd "${2:-.}" && pwd)"
repo_root="$(cd "$(dirname "$0")/.." && pwd)"
package="sas-validation-scenarios-platform-${version}"

tar_bin=tar
if command -v gtar >/dev/null 2>&1; then tar_bin=gtar; fi
if ! "$tar_bin" --version 2>/dev/null | grep -q 'GNU tar'; then
  echo "GNU tar is required (install gnu-tar)" >&2
  exit 1
fi
if command -v sha256sum >/dev/null 2>&1; then sha=(sha256sum); else sha=(shasum -a 256); fi

staging="$(mktemp -d)"
trap 'rm -rf "$staging"' EXIT
mkdir "$staging/$package"
(cd "$repo_root" && cp release-manifest.yaml README.md CHANGELOG.md "$staging/$package" \
  && cp -R scenarios workload-definitions resources "$staging/$package")
find "$staging/$package" \( -name .DS_Store -o -name __pycache__ -o -name '*.pyc' \) -prune -exec rm -rf {} +

(cd "$staging" && "$tar_bin" --sort=name --mtime='UTC 2020-01-01' --owner=0 --group=0 --numeric-owner \
  -czf "$out_dir/${package}.tar.gz" "$package")
(cd "$out_dir" && "${sha[@]}" "${package}.tar.gz" > "${package}.tar.gz.sha256")

listing="$("$tar_bin" -tzf "$out_dir/${package}.tar.gz")"
if ! grep -qx "${package}/release-manifest.yaml" <<<"$listing"; then
  echo "Archive is missing release-manifest.yaml" >&2
  exit 1
fi
(cd "$out_dir" && "${sha[@]}" -c "${package}.tar.gz.sha256")
echo "Built $out_dir/${package}.tar.gz"
