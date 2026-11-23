# sas-validation-scenarios-platform

This is the platform package for the SAS Validation scenarios. 

> [!NOTE]
> This branch of the project is optimized for **2026.09 Viya 4 deployments.**


The [sas-validation-scenarios](https://github.com/sassoftware/sas-validation-scenarios) execution framework consumes this package as a **plugin**. 

This repository holds **scenario content only** which are: 
>     tests
>     workload definitions
>     and the resources those tests use
 
The execution framework, generators, and sas-validation cli stay in the [sas-validation-scenarios](https://github.com/sassoftware/sas-validation-scenarios) framework repository. 

The SAS Validation Scenarios framework and the plugins releases independently. They are not dependent on each other. This separation of framework and plugins gives us ability to keep things clean, organised and release as and when packages become available.   

This sas-validation-scenarios-platform repository publishes versioned scenario packages which can be installed and executed/run using the sas-validation cli.

## Package layout

### plugin name: platform


```
release-manifest.yaml        # package identity + list of included scenarios
scenarios/                   # one directory per scenario
workload-definitions/        # locust/kubernetes workload specs
resources/                   # shared data, dataflows, SAS programs etc
tools/                       # validation, packaging and upstream-sync scripts (not packaged)
```

# Scenarios
The `scenarios` folder contains the individual use cases used for validation.
Each scenario bundles the required resources and test scripts necessary for execution.
Before running the tests, several prerequisites may need to be completed—such as loading data, creating CAS libraries, importing projects, or generating reports.
Refer to the Resource-Setup section below to finish the pre-requisites before running the tests.

Each scenario represents a specific use case and includes everything needed to configure and validate your SAS Viya environment.
Ensure that your Viya environment is properly set up with all required content before executing any scenario.

If the required setup is incomplete, the tests may fail.  
For example, running a **Visual Analytics** test case without the associated reports, data sources, formats, or dependent objects will result in errors during execution.

For a cpmlete list and details of available scenarios, refer to [LIST OF AVAILABLE SCENARIOS](./documentation/AVAILABLE-SCENARIOS.md)

# Workload Definitions

This folder contains the workload-definitions for scenario execution. 
Each scenario has an associated workload-definition for that scenarios. 
mixed, complex and custom workload definitions can be built from these basic definitions. 

For a complete list and details of available scenarios under each workload, refer to [LIST OF AVAILABLE SCENARIOS](./documentation/AVAILABLE-SCENARIOS.md)

###   Single Scenario workloads

| Scenario         | workload-definitions           | # of concurrent users |
|-------|---------------------------------------------|----| 
| **helloviya-simple** | helloviya-simple-wrkld-def.yaml | 1 | 
| **helloviya-advanced** | helloviya-advanced-wrkld-def.yaml | 1 |
| **sas-data-ai-studio** | sas-data-ai-studio-wrkld-def.yaml | 1|
| **sas-visual-analytics** | sas-visual-analytics-wrkld-def.yaml | 1|
| **1-all basic workloads** | **1_all-basic-wrkld-def.yaml** | 1|
| **3-all basic workloads** | **3_all-basic-wrkld-def.yaml** | 1|
| **sas-viya-cli-batch** | **sas-viya-cli-wrkld-def.yaml** | 1|

### Load Test Scenario workloads
| Scenario         | workload-definitions           | # of concurrent users |
|-------|---------------------------------------------|----| 
| **st-loadtests** | **load-test-wrkld-def.yaml** | 10|


## Resource-Setup

The scenarios expect contents such as data, sas studio flows, va reports, sas programs and other items in order to run successfully. 
These resources are all available in the [resources](./resources) folder. 

### Very Important: 
The tests expects the content that it needs to be in the following location. **Imp: Please create this directory on your viya SAS Content folder**

**`SAS Content --> Public --> sas-validation-scenarios`** 

They need to be uploaded to the viya system before the tests can be run successfully. 

Currently the process to load SAS Content is a manual process by the user loading them into their system themselves.
This step however is going to be automated soon. 

| Content Type       | Details                              | Location  |  
|------------------|---------------------------------------------|----------|
| data| datasets that needs to be loaded to cas  |  CAS Public Library | 
| dataflows|SAS Studio Flows (Use SAS Studio to upload)  | SAS Content --> Public --> sas-validation-scenarios |  
| sas_program | sas programs (Use SAS Studio to upload)  | SAS Content--> Public --> sas-validation-scenarios 






