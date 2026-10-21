# sas-validation-scenarios-platform

This is the platform package for the SAS Validation scenario. 
The [sas-validation-scenarios](https://gitlab.sas.com/aat/sas-validation-scenarios) execution framework consumes this package as a plugin. 

This repository holds **scenario content only**: tests, workload definitions, and the resources those tests
use. The execution framework, generators, and CLI stay in the [sas-validation-scenarios](https://gitlab.sas.com/aat/sas-validation-scenarios) framework repository. 
The SAS Validation framework and the plugins releases independently. 
This repository publishes versioned scenario packages, and the framework installs and runs them.


`plugin name: platform`


## Package layout

### plugin name: platform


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
| `helloviya-advanced` | `scenarios/helloviya-advanced` | 2 |
| `sas-data-ai-studio` | `scenarios/application-scenarios/sas-data-ai-studio` | 8 |
| `sas-visual-analytics` | `scenarios/application-scenarios/sas-visual-analytics` | 1 |

`workload-definitions/1_all-basic-wrkld-def.yaml` and `3_all-basic-wrkld-def.yaml` are aggregate
definitions that cover several scenarios, so no single scenario owns them.










- Upstream workload definitions reference task files that don't match the test file names (fix upstream):
  `switchComputeContext.py` (file is `switchComputeContexts.py`) in `sas-studio-wrkld-def.yaml` and both
  `*_all-basic` definitions, and `createCompute.py` (file is `createcompute.py`) in
  `helloviya-simple-wrkld-def.yaml` and both `*_all-basic` definitions.
- The `sas-data-ai-studio` workload definition file is still named `sas-studio-wrkld-def.yaml`, and the scenario's
  legacy `name:` field is still `sas-studio`.

## License

Apache 2.0.
