# Changelog

All notable changes to the scenario packages published from this repository are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions follow the cadence release scheme `YYYY.MM[.PATCH]`. `YYYY.MM` is the SAS Viya cadence
the package targets. The first release of a cadence has no patch (e.g. `2026.09`); later fixes add a patch
starting at 1 (`2026.09.1`, `2026.09.2`). Release tags are the version prefixed with `v` (e.g. `v2026.09`).

## [Unreleased]

Development toward SAS Viya cadence **2026.08**. Content synced from `aat/sas-validation-scenarios`
branch `2026-08-Dev`.

### Added

- Initial scenario package. It is split from `validation-scenarios/` in the `sas-validation-scenarios`
  repository with `git subtree split`, so the upstream history is kept and new upstream commits can be merged in
  (`tools/sync-from-framework.sh`).
- Package structure: root `release-manifest.yaml`, `scenarios/`, `workload-definitions/`, `resources/`.
- Package manifest fields (`id`, `display-name`, `runtime`, `entrypoints`, `workload-definitions`,
  `required-resources`) added to each scenario's existing `scenario-config.yaml`.
- Seven registered scenarios: `helloviya-simple`, `helloviya-advanced`, `sas-studio`, `sas-visual-analytics`,
  `sas-viya-cli`, `loadtest-studio-only`, `sas-insurance-cap-mgt`.
- `technology-scenarios/compute` and `loadtest-scenarios/visual-analytics-only` are shipped but not registered
  in the manifest yet because they have no tests.
- SAS Studio tests from 2026-08-Dev: `st_copilot01`, `st_copilot02`, `st_file_server_nav`, `st_switchContexts`.
  They depend on the framework's `studio_actions.py`.
- `tools/validate_package.py` (shared validator), `tools/build_package.sh` (reproducible archive),
  `tools/release_gitlab.sh` (local `glab` release with Generic Package Registry assets, no CI runner needed) and a
  GitHub Actions workflow for mirrors.

### Removed

- Framework-only files from upstream `validation-scenarios/` (workload generation scripts, global config and user
  templates, `locust-commandline/`, setup docs), listed in `tools/sync-exclude.txt`.

### Known issues

- `sas-viya-cli` and `sas-insurance-cap-mgt` workload generation fails resolving their `cli-profile` dependency.
- The ICM workload definition in `workload-definitions/solutions/` is not discovered by name by the framework.
- `1_all-basic` and `3_all-basic` workload definitions share the name `all-basic-scenarios`.
