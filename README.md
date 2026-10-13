# sas-validation-scenarios-platform

Validation scenario packages for SAS Viya 4. The
[sas-validation-scenarios](https://gitlab.sas.com/aat/sas-validation-scenarios) execution framework consumes them.

This repository holds **scenario content only**: tests, workload definitions, and the resources those tests
use. The execution framework, generators, and CLI stay in the framework repository. The two release
independently. This repository publishes versioned scenario packages, and the framework installs and runs them.

## Package layout

```
release-manifest.yaml        # package identity + list of included scenarios
scenarios/                   # one directory per scenario
workload-definitions/        # Locust/Kubernetes workload specs
resources/                   # shared data, dataflows, SAS programs and solution content
tools/                       # validation, packaging and upstream-sync scripts (not packaged)
```

## Included scenarios

| ID | Path | Entrypoints |
|---|---|---|
| `helloviya-simple` | `scenarios/helloviya-simple` | 2 |
| `helloviya-advanced` | `scenarios/helloviya-advanced` | 3 |
| `sas-studio` | `scenarios/application-scenarios/sas-studio` | 9 |
| `sas-visual-analytics` | `scenarios/application-scenarios/sas-visual-analytics` | 1 |
| `sas-viya-cli` | `scenarios/technology-scenarios/sas-viya-cli` | 1 |
| `loadtest-studio-only` | `scenarios/loadtest-scenarios/studio-only` | 1 (imports 3 user modules) |
| `sas-insurance-cap-mgt` | `scenarios/solution-scenarios/sas-insurance-cap-mgt` | 1 |

`workload-definitions/1_all-basic-wrkld-def.yaml` and `3_all-basic-wrkld-def.yaml` are aggregate
definitions that cover several scenarios, so no single scenario owns them.

`scenarios/technology-scenarios/compute` and `scenarios/loadtest-scenarios/visual-analytics-only` are synced
from upstream and shipped in the archive. They are **not registered** in `release-manifest.yaml` because they
have no tests yet, and the framework requires at least one entrypoint. Register them once tests land. Until
then `tools/validate_package.py` warns that they're unregistered.

## Versioning and cadence

SAS Viya changes between cadences, so scenario content is maintained per cadence:

- **Branch**: a mutable maintenance line for one cadence, e.g. `2026.08`
- **Version**: `YYYY.MM` for the first release of a cadence (e.g. `2026.08`), then `YYYY.MM.N` with N >= 1
  for patches (e.g. `2026.08.1`). `YYYY.MM.0` is not valid; use `YYYY.MM`.
- **Tag**: an immutable release cut from that branch, named `v<version>`, e.g. `v2026.08` or `v2026.08.1`.
  The `v` keeps tags from clashing with the cadence branch names.
- **Release asset**: `sas-validation-scenarios-platform-<version>.tar.gz` plus a SHA-256 checksum, published
  to the project's Generic Package Registry and linked from the GitLab release

Consumers install by version, never by branch. Use the package whose `viya-cadence` matches your SAS Viya deployment.

### Cutting a release

Releases are published from your machine with the GitLab CLI, so no CI runner is needed. One-time setup:

```bash
brew install glab gnu-tar
glab auth login --hostname gitlab.sas.com   # token with the api scope, Developer role or higher
```

1. On the cadence branch, set `version` in `release-manifest.yaml` to the release version, quoted
   (e.g. `version: "2026.08.1"`, or `"2026.08"` for the cadence's first release), and add a `## [2026.08.1]`
   section to `CHANGELOG.md`. That section becomes the release notes.
2. Run `python3 tools/validate_package.py --tag v2026.08.1`.
3. Commit and push the branch. Do not create the tag yourself.
4. Run `tools/release_gitlab.sh 2026.08.1 --dry-run` to check everything, then `tools/release_gitlab.sh 2026.08.1`.
   It validates and builds the package, creates tag `v2026.08.1` on the pushed HEAD commit, uploads the archive and checksum to the
   Generic Package Registry and creates the GitLab release. Set `GITLAB_HOST` to use another GitLab instance.
   Add `--skip-changelog` to release without a `CHANGELOG.md` section; the release notes then default to
   `Scenario package <version>`.

`.github/workflows/release.yml` publishes the same assets when a `v<version>` tag reaches a GitHub mirror.

To build an archive locally (GNU tar required, `brew install gnu-tar` on macOS):

```bash
tools/build_package.sh 2026.08.1 /tmp
```

## Syncing from the framework repository

Scenario development still happens in `aat/sas-validation-scenarios` under `validation-scenarios/`.
This repository shares that folder's history through `git subtree split`, so new upstream commits can be merged
in at any time:

```bash
# From this repository, with a local clone of the framework repository alongside it
tools/sync-from-framework.sh ../sas-validation-scenarios-08-Dev 2026-08-Dev 2026.08
```

The script:

1. fetches the framework repository and splits `validation-scenarios/` from `origin/<upstream-branch>`.
   Splitting is deterministic, so only new commits get merged.
2. merges the split into the target branch.
3. deletes framework-only paths listed in `tools/sync-exclude.txt` again, including modify/delete conflicts on them.
4. stops on any other conflict so you can resolve it by hand. Typically that's a `scenario-config.yaml`
   where upstream and the manifest fields changed the same lines.
5. runs `tools/validate_package.py`. Warnings flag new tests or scenario folders that still need adding to
   `entrypoints` or `release-manifest.yaml`.

Branch mapping: framework `YYYY-MM-Dev` → this repository's `YYYY.MM` (and `main` for the latest cadence).

## Authoring a scenario

While scenario development still happens upstream, write the test code in the framework repository and sync
it here. Only the manifest fields and the `release-manifest.yaml` registration are edited in this repository.

Each scenario directory contains a `scenario-config.yaml` holding both the package manifest fields and
the legacy generator fields:

```yaml
scenario-config:
  id: my-scenario                  # must match the id in release-manifest.yaml
  display-name: My Scenario
  runtime: locust
  entrypoints:                     # relative to the scenario directory
    - tests/my_test.py
  workload-definitions:            # relative to the package root
    - workload-definitions/my-scenario-wrkld-def.yaml
  required-resources: []           # relative to the package root

  name: my-scenario
  description: What this scenario exercises
  dependencies:
    - type: common
      path: framework/execution/common
      file: events.py
```

Then register it in `release-manifest.yaml`:

```yaml
scenarios:
  - id: my-scenario
    path: scenarios/my-scenario
```

Notes:

- The file must stay named `scenario-config.yaml` — workload definitions reference it by path.
- Keep the `dependencies` block. It drives config map generation and is read separately from the
  manifest fields.
- `entrypoints` resolve from the scenario directory; `workload-definitions` and `required-resources`
  resolve from the package root.

### Where resources belong

Two locations serve different mechanisms:

| Location | Consumed by | Purpose |
|---|---|---|
| `resources/` at the package root | resource setup / data transfer | content provisioned into SAS Viya |
| `resources/` inside a scenario | `type: resource` dependencies | files mounted into the test pod |

A `type: resource` dependency resolves relative to the **scenario** directory, and generation fails if
the file is missing there.

Run `python3 tools/validate_package.py` to check the manifest, ids, entrypoints, workload definitions and
required resources.

## Validating changes

Validate every scenario before opening a merge request:

```bash
python3 tools/validate_package.py
# With the framework CLI installed:
for id in $(python3 -c "import yaml;print(' '.join(s['id'] for s in yaml.safe_load(open('release-manifest.yaml'))['scenarios']))"); do
  sas-validation validate . --scenario "$id"
done
```

## Known issues

- `sas-viya-cli` and `sas-insurance-cap-mgt` workload generation fails. Their `cli-profile` dependency points
  to `framework/execution/common/config.json`, which the framework doesn't ship.
- The framework only discovers workload definitions at the top level of `workload-definitions/`.
  `solutions/sas-insu-cap-mgt-wkld-def.yaml` is not listed by name; pass it as a file path instead.
- `1_all-basic-wrkld-def.yaml` and `3_all-basic-wrkld-def.yaml` both declare the workload name
  `all-basic-scenarios`.
- `loadtest-scenarios/studio-only` and `visual-analytics-only` both declare the legacy `name: sas-studio`.

## License

Apache 2.0.
