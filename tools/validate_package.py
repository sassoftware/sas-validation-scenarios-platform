#!/usr/bin/env python3
"""Validate the scenario package in this repository.

Checks release-manifest.yaml and every scenario it lists: ids, paths, entrypoints,
workload definitions and required resources. It also warns about scenario directories
and test files that exist on disk but are not registered in the manifest, which is
how content arriving from an upstream sync gets noticed.

Usage:
  tools/validate_package.py [--root DIR] [--tag YYYY.MM.N] [--expected-repository GROUP/NAME]
                            [--strict]

--tag                  also require manifest version == tag and viya-cadence == YYYY.MM
--expected-repository  also require manifest repository to match (skipped when omitted)
--strict               treat warnings as errors
"""
import argparse
import re
import sys
from pathlib import Path

import yaml


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="package root (default: current directory)")
    parser.add_argument("--tag", help="release tag to check the manifest against")
    parser.add_argument("--expected-repository", help="repository path the manifest must declare")
    parser.add_argument("--strict", action="store_true", help="fail on warnings")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    manifest_path = root / "release-manifest.yaml"
    if not manifest_path.is_file():
        print(f"ERROR: {manifest_path} not found", file=sys.stderr)
        return 1
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        print("ERROR: release-manifest.yaml must contain a mapping", file=sys.stderr)
        return 1

    for field in ("name", "version", "viya-cadence", "repository", "scenarios"):
        if field not in manifest:
            errors.append(f"release-manifest.yaml is missing '{field}'")

    version = str(manifest.get("version", ""))
    cadence = str(manifest.get("viya-cadence", ""))
    if version and not re.fullmatch(r"\d{4}\.\d{2}\.\d+", version):
        errors.append(f"Manifest version must be YYYY.MM.PATCH: {version}")
    if version and cadence and ".".join(version.split(".")[:2]) != cadence:
        errors.append(f"Manifest viya-cadence '{cadence}' does not match version '{version}'")

    if args.tag:
        if not re.fullmatch(r"\d{4}\.\d{2}\.\d+", args.tag):
            errors.append(f"Release tag must be YYYY.MM.PATCH: {args.tag}")
        if version != args.tag:
            errors.append(f"Manifest version '{version}' does not match tag '{args.tag}'")

    if args.expected_repository and manifest.get("repository") != args.expected_repository:
        errors.append(
            f"Manifest repository '{manifest.get('repository')}' does not match '{args.expected_repository}'"
        )

    registered_paths: set[Path] = set()
    scenario_ids: set[str] = set()
    for scenario in manifest.get("scenarios") or []:
        if not isinstance(scenario, dict):
            errors.append("Every scenario entry must be a mapping")
            continue
        scenario_id = scenario.get("id")
        scenario_path = scenario.get("path")
        if not isinstance(scenario_id, str) or not scenario_id:
            errors.append("Every scenario must have a non-empty id")
            continue
        if scenario_id in scenario_ids:
            errors.append(f"Duplicate scenario id: {scenario_id}")
        scenario_ids.add(scenario_id)
        if not isinstance(scenario_path, str) or not scenario_path:
            errors.append(f"Scenario '{scenario_id}' has no path")
            continue

        scenario_root = root / scenario_path
        registered_paths.add(scenario_root.resolve())
        config_path = scenario_root / "scenario-config.yaml"
        if not config_path.is_file():
            errors.append(f"Scenario '{scenario_id}' is missing {scenario_path}/scenario-config.yaml")
            continue
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        config = config.get("scenario-config", {}) if isinstance(config, dict) else {}
        if not isinstance(config, dict):
            errors.append(f"{config_path} has no 'scenario-config' mapping")
            continue
        if config.get("id") != scenario_id:
            errors.append(f"Scenario id mismatch in {scenario_path}/scenario-config.yaml "
                          f"(found '{config.get('id')}', expected '{scenario_id}')")

        entrypoints = config.get("entrypoints") or []
        for entrypoint in entrypoints:
            if not (scenario_root / entrypoint).is_file():
                errors.append(f"[{scenario_id}] missing entrypoint: {scenario_path}/{entrypoint}")
        for resource in config.get("required-resources") or []:
            if not (root / resource).exists():
                errors.append(f"[{scenario_id}] missing required resource: {resource}")
        for workload in config.get("workload-definitions") or []:
            if not (root / workload).is_file():
                errors.append(f"[{scenario_id}] missing workload definition: {workload}")

        # Tests on disk that are neither entrypoints nor modules imported by one.
        tests_dir = scenario_root / "tests"
        if tests_dir.is_dir():
            declared = {(scenario_root / e).resolve() for e in entrypoints}
            imported = set()
            for entry in declared:
                if entry.is_file():
                    imported.update(re.findall(r"^\s*(?:from|import)\s+(\w+)", entry.read_text(encoding="utf-8"), re.M))
            for test_file in sorted(tests_dir.glob("*.py")):
                if test_file.resolve() not in declared and test_file.stem not in imported:
                    warnings.append(f"[{scenario_id}] {test_file.relative_to(root)} is not listed in entrypoints")
        if not entrypoints:
            errors.append(f"[{scenario_id}] declares no entrypoints; the framework requires at least one")

    for config_path in sorted((root / "scenarios").rglob("scenario-config.yaml")):
        if config_path.parent.resolve() not in registered_paths:
            warnings.append(f"{config_path.parent.relative_to(root)} is not registered in release-manifest.yaml")

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)

    if errors or (args.strict and warnings):
        print(f"Validation failed: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1
    print(f"Validation passed: {len(scenario_ids)} scenario(s), {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
