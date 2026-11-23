
| ID | Path | Entrypoints |
|---|---|---|
| `helloviya-simple` | `scenarios/helloviya-simple` | 2 |
| `helloviya-advanced` | `scenarios/helloviya-advanced` | 2 |
| `sas-data-ai-studio` | `scenarios/application-scenarios/sas-data-ai-studio` | 6 |
| `sas-visual-analytics` | `scenarios/application-scenarios/sas-visual-analytics` | 1 |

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

### application-scenarios/sas-data-ai-studio 

Before you run this scenario, please makes sure to go to the resources section and create the SAS Content necessary to run  this scenario. 

| testcase        | Details                              | cas data | SAS Content |  Approx runtime | 
|------------------|---------------------------------------------|----------|------| ----- | 
| **runSASProgran_helloviya.py** | Runs sas sleep program for 40 sec | None | helloviya.sas |  72 sec  |
| **runDataFlow_analystoptimizeflow.py** | Runs Data Flow flow_from_analyst_optimize.flw Runs for about 2-3 min  |  None (uses sashelp data) | flow_from_analyst_optimize.flw | 2.34 min | 
|**runDataFlow_queryflow.py**  | Runs Data Flow queryFlow.flw Runs for about 3-4 min  | None (uses sashelp data). | queryFlow.flw  | 3.33 min   |
|**runDataFlow_40nodesflow.py** | Runs Data Flow 40nodes.flw Runs for about 3-4 min. | None (uses sashelp data) | 40nodes.flw.  | 3.48 min  |
 |**switchComputeContexts.py** | switches and validates  various compute contexts   |  None | None  | 83 sec |
 |**navigateContentTree.py** | Navigates SAS Server content tree  | None  | None | 40 sec  |


### applocation-scenarios/sas-visual-analytics 

| testcase        | Details  | data  | SAS Content  |   Approx runtime | 
|------------------|---------------------------------------------|----------|-------|----- | 
| **createVaReport.py** | Creates a simple VA report using class data set |  class.csv | None |  24 sec  | 
|**exploreWarrantyAnalysis.py**| opens and explores various pages and objects in the  WarrantyAnalysis sample report | None | None | |
  

### technology-scenarios/sas-viya-cli

### loadtest-scenarios


