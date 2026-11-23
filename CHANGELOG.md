# Changelog

All notable changes to the scenario packages published from this repository are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions follow the cadence release scheme `YYYY.MM[.PATCH]`. `YYYY.MM` is the SAS Viya cadence
the package targets. The first release of a cadence has no patch (e.g. `2026.09`); later fixes add a patch
starting at 1 (`2026.09.1`, `2026.09.2`). Release tags are the version prefixed with `v` (e.g. `v2026.09`).

## [Unreleased]

Development toward SAS Viya cadence **2026.08**. Content synced from `aat/sas-validation-scenarios`
branch `2026-08-Dev`.

### Changed

- Synced `2026-08-Dev` up to split commit `c86cf10`:
  - Renamed the `sas-studio` scenario to `sas-data-ai-studio` (package id, path
    `scenarios/application-scenarios/sas-data-ai-studio`, display name "SAS Data and AI Studio").
  - Renamed tests to descriptive names, e.g. `runSASProgram_helloviya`, `runDataFlow_queryflow`,
    `runDataFlow_40nodesflow`, `runDataFlow_analystoptimizeflow`, `switchComputeContexts`, `navigateContentTree`,
    `executeCopilotChat_1`/`_2` and `createVAReport`. Updated `entrypoints` to match.
  - Renamed `resources/sas_program/sleep_40.sas` to `helloviya.sas`. `sas-data-ai-studio` and `helloviya-advanced`
    now require only `helloviya.sas` from `sas_program/`.

### Added

- `tools/release_gitlab.sh --replace [--yes]` republishes a version that was already released. After confirmation
  it deletes the existing release, the tag (if it does not point at HEAD) and the version's Generic Package
  Registry files, then publishes again from HEAD. Without `--replace` the script now fails early when the release
  already exists.
- Initial scenario package. It is split from `validation-scenarios/` in the `sas-validation-scenarios`
  repository with `git subtree split`, so the upstream history is kept and new upstream commits can be merged in
  (`tools/sync-from-framework.sh`).
- Package structure: root `release-manifest.yaml`, `scenarios/`, `workload-definitions/`, `resources/`.
- Package manifest fields (`id`, `display-name`, `runtime`, `entrypoints`, `workload-definitions`,
  `required-resources`) added to each scenario's existing `scenario-config.yaml`.
- Four registered scenarios: `helloviya-simple`, `helloviya-advanced`, `sas-data-ai-studio`,
  `sas-visual-analytics`.
- Re-added and registered `sas-viya-cli` (`scenarios/technology-scenarios/sas-viya-cli`, entrypoint `hello_cli.py`,
  workload definition `sas-viya-cli-wrkld-def.yaml`) and the SAS Studio load test `st-loadtests`
  (`scenarios/loadtest-scenarios`, entrypoint `studio_loadtest.py`, workload definition `st-load-test-wrkld-def.yaml`).
- `sas-visual-analytics` test `exploreWarrantyAnalysis` (added to `entrypoints`).
- SAS Data and AI Studio tests from 2026-08-Dev: `executeCopilotChat_1`, `executeCopilotChat_2`,
  `navigateContentTree`, `switchComputeContexts`.
  They depend on the framework's `studio_actions.py`.
- `tools/validate_package.py` (shared validator), `tools/build_package.sh` (reproducible archive),
  `tools/release_gitlab.sh` (local `glab` release with Generic Package Registry assets, no CI runner needed) and a
  GitHub Actions workflow for mirrors.

### Removed

- Framework-only files from upstream `validation-scenarios/` (workload generation scripts, global config and user
  templates, `locust-commandline/`, setup docs), listed in `tools/sync-exclude.txt`.
- Scenarios removed upstream and unregistered from the manifest: `sas-viya-cli`, `sas-insurance-cap-mgt`,
  `loadtest-studio-only`, plus the unregistered `technology-scenarios/compute` and
  `loadtest-scenarios/visual-analytics-only`. Their workload definitions (`sas-viya-cli`, `load-test`,
  `solutions/sas-insu-cap-mgt`) and the `sas-studio` test `st_runsleep01` were removed too.

### Known issues

- Workload definitions reference `switchComputeContext.py`, but the test file is `switchComputeContexts.py`
  (upstream issue).
- `1_all-basic` and `3_all-basic` workload definitions share the name `all-basic-scenarios`.
