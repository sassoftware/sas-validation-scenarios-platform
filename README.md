# sas-validation-scenarios-platform

This is the platform package for the SAS Validation scenarios. 

> [!NOTE]
> This branch of the project is optimized for **2026.08 Viya 4 deployments.**


The [sas-validation-scenarios](https://gitlab.sas.com/aat/sas-validation-scenarios) execution framework consumes this package as a **plugin**. 

This repository holds **scenario content only** which are: 
>     tests
>     workload definitions
>     and the resources those tests use
 
The execution framework, generators, and sas-validation cli stay in the [sas-validation-scenarios](https://gitlab.sas.com/aat/sas-validation-scenarios) framework repository. 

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

## Included scenarios

| ID | Path | Entrypoints |
|---|---|---|
| `helloviya-simple` | `scenarios/helloviya-simple` | 2 |
| `helloviya-advanced` | `scenarios/helloviya-advanced` | 2 |
| `sas-data-ai-studio` | `scenarios/application-scenarios/sas-data-ai-studio` | 6 |
| `sas-visual-analytics` | `scenarios/application-scenarios/sas-visual-analytics` | 1 |

# Workload Definitions

This folder contains the workload-definitions for scenario execution. 
Each scenario has an associated workload-definition for that scenarios. 
mixed, complex and custom workload definitions can be built from these basic definitions. 

###  Scenario workloads

| Scenario         | workload-definitions           | # of concurrent users |
|-------|---------------------------------------------|----| 
| **helloviya-simple** | helloviya-simple-wrkld-def.yaml | 1 | 
| **helloviya-advanced** | helloviya-advanced-wrkld-def.yaml | 1 |
| **sas-data-ai-studio** | sas-data-ai-studio-wrkld-def.yaml | 1|
| **sas-visual-analytics** | sas-visual-analytics-wrkld-def.yaml | 1|
| **all basic workloads** | **1_all-basic-wrkld-def.yaml** | 1|
| **all basic workloads** | **3_all-basic-wrkld-def.yaml** | 3|



# Scenarios
The `scenarios` folder contains the individual use cases used for validation.
Each scenario bundles the required resources and test scripts necessary for execution.
Before running the tests, several prerequisites may need to be completed—such as loading data, creating CAS libraries, importing projects, or generating reports.
Refer to the Resource-Setup section below to finish the pre-requisites before running the tests.

Each scenario represents a specific use case and includes everything needed to configure and validate your SAS Viya environment.
Ensure that your Viya environment is properly set up with all required content before executing any scenario.

If the required setup is incomplete, the tests may fail.  
For example, running a **Visual Analytics** test case without the associated reports, data sources, formats, or dependent objects will result in errors during execution.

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


## Scenario Details

### helloviya-simple

| testcase        | Description                              | cas data  | SAS Content |  Approx runtime  
|------------------|---------------------------------------------|----------|------- | -------|
| **logonoff.py** | Logs on/off from SASLogon | None |  None  |   6 sec   | 
| **createCompute.py** | Creates a compute session in SAS Studio | None | None |  28 sec | 

### helloviya-advanced 

The helloviya-advanced test is a more indepth set of viya end to end tests that goes thru various 
SAS viya aplications and makes sure applications are alive and well.

| testcase        | Details                              | cas data   | SAS Content |  Approx runtime |
|------------------|---------------------------------------------|----------|------- | ------|
| **runSASprogram_helloviya.py** | Runs sas sleep program for 40 sec | None | helloviya.sas |  72 sec |
| **createVAReport.py** | Creates a simple VA report using class data set |  class.csv  | None | 24 sec   | 

### sas-data-ai-studio 

Before you run this scenario, please makes sure to go to the resources section and create the SAS Content necessary to run  this scenario. 

| testcase        | Details                              | cas data | SAS Content |  Approx runtime | 
|------------------|---------------------------------------------|----------|------| ----- | 
| **runSASProgran_helloviya.py** | Runs sas sleep program for 40 sec | None | helloviya.sas |  72 sec  |
| **runDataFlow_analystoptimizeflow.py** | Runs Data Flow flow_from_analyst_optimize.flw Runs for about 2-3 min  |  None (uses sashelp data) | flow_from_analyst_optimize.flw | 2.34 min | 
|**runDataFlow_queryflow.py**  | Runs Data Flow queryFlow.flw Runs for about 3-4 min  | None (uses sashelp data). | queryFlow.flw  | 3.33 min   |
|**runDataFlow_40nodesflow.py** | Runs Data Flow 40nodes.flw Runs for about 3-4 min. | None (uses sashelp data) | 40nodes.flw.  | 3.48 min  |
 |**switchComputeContexts.py** | switches and validates  various compute contexts   |  None | None  | 83 sec |
 |**navigateContentTree.py** | Navigates SAS Server content tree  | None  | None | 40 sec  |


### Visual Analytics 

| testcase        | Details  | data  | SAS Content  |   Approx runtime | 
|------------------|---------------------------------------------|----------|-------|----- | 
| **createVaReport.py** | Creates a simple VA report using class data set |  class.csv | None |  24 sec  | 
  




