#--------------------------------------------------#
# Index (search for the following strings to jump to key points in this module):
#   def _debugprint
#   def epu_locust_argparse         @events.init_command_line_parser.add_listener
#   def write_raw_results_to_file   @events.request.add_listener
#   class EnhancedPlaywrightUser
#       def __init__
#       def __setattr__
#       def printMyInfo
#       def getMyItemFromListParam  DEPRECATED
#       def context
#       def nowdttm
#       def print
#       def uniqueuserstr
#       def pageAndContextAreHealthy
#       async def read_cmd_line_args
#       async def get_vuserid
#       async def pwtraceStart
#       async def pwtraceStop
#       async def interIterationDelay
#   USER_ASKING_FOR_VUSERID:Literal                 for get_vuserid
#   HERE_IS_YOUR_VUSERID:Literal                    for get_vuserid
#   vuserstartuporder:list[str]                     for get_vuserid
#   vuseridsbyuserclass:dict[str,dict[str,int]]     for get_vuserid
#   def locust_init     @events.init.add_listener   for get_vuserid
#   def _user_asking_for_vuserid                    for get_vuserid
#   def _here_is_your_vuserid                       for get_vuserid
#   def perf
#       def on_stop_perf_wrapper
#       def on_start_perf_wrapper
#       def task_perf_wrapper
#   async def txn
#--------------------------------------------------#
# https://stackoverflow.com/questions/39740632/python-type-hinting-without-cyclic-imports
from __future__ import annotations  # must be first line in file
from typing import TYPE_CHECKING    # always False at runtime so the import won't be evaluated (and cause a cyclic import), but type-checking tools will evaluate the contents of that block
if TYPE_CHECKING:
    from locust.env import Environment
    from locust_plugins.users.playwright import PageWithRetry
#--------------------------------------------------#
DEBUGGING = False
def _debugprint(x):
    """ standardized format for printing debug messages within this module, can add context as needed. """
    if DEBUGGING:
        print(f"COMMON_EPU.PY\t\t{x}")
#--------------------------------------------------#
import threading, uuid, pprint, random, os, time, re, asyncio, inspect, secrets
from datetime import datetime
from playwright.async_api import Locator, Frame
from locust_plugins.users.playwright import PlaywrightUser
from playwright.async_api._generated import Page
from locust.runners import Runner, LocalRunner, WorkerRunner, MasterRunner
from locust import events

#--------------------------------------------------#
from locust.argument_parser import LocustArgumentParser
@events.init_command_line_parser.add_listener
def epu_locust_argparse(parser:LocustArgumentParser, **kwargs):
    """
    Event that can be used to add command line args to Locust; obtainable as follows from the Environment member variable of each locust user:
        user.XYZ = user.environment.parsed_options.XYZ
    You can access these parsed args any time after init, like:
        - environment.runner related hooks like @events.test_start
        - inside locust User class definition, on_start() or tasks
    These parsed args are not yet available in:
        - EnhancedPlaywrightUser.__init__
    """
    _debugprint(f"epu_locust_argparse > parser({parser})")
    _debugprint(f"epu_locust_argparse > kwargs({kwargs})")
    parser.add_argument("--resultsdir"      , default="")   # user.environment.parsed_options.resultsdir        (LOCUSTARGS+="--resultsdir $RELATIVE_PATH_TO_RESULTS_DIR" or "$relpathtoresultsdir" or "$RESULTS_DIR") (RESULTS_DIR is specified by ./runtest.sh.*.sh arg, OR in runtest.sh > RESULTS_DIR=$( realpath $RESULTSDIRPREFIX.$NOWDTTM.$MODE ))
    parser.add_argument("--runmode"         , default="")   # user.environment.parsed_options.runmode           ( "local", "localcontainers", "k8spods", "k8sjob" )
    parser.add_argument("--parameters_yaml" , default="")   # user.environment.parsed_options.parameters_yaml   (LOCUSTARGS+="--parameters_yaml=$globalconfigyaml")
    parser.add_argument("--log_role"        , default="")   # user.environment.parsed_options.log_role          (role hint for realtime pvc log filenames)
    parser.add_argument("--vuserid")                        # user.environment.parsed_options.vuserid           (optional if you want to override the auto assigned vuserid for debugging)


#--------------------------------------------------#
from datetime import timezone
@events.request.add_listener
def write_raw_results_to_file( request_type:str, name:str, response_time:float, response_length:int, exception:Exception, **_kwargs ):
    """ This method runs each time a request (aka "txn") is completed in order to write the individual transaction response time to the WorkerRunner log. """
    also_print_to_stdout = True  # easy way to get raw_results live during k8spods & k8sjob run mode
    try:

        context:dict = _kwargs.pop('context', None) # from User.context() (users.py:221) that I override in my PlaywrightUser class in order to store the contextual info for each vuser
        if context is None:
            iteration, vuserid, script, myclass, mytask = None, None, None, None, None
        else:
            iteration      = context["iteration"]
            vuserid        = context["vuserid"]
            script         = context["currentscript"]
            myclass        = context["currentclass"]
            mytask         = context["currenttask"]
            RESULTSDIR     = context["RESULTSDIR"]

        # request_type = "event" or "TASK" (string), where "event" is synonomous with "transaction" or "txn"

        txnname = name

        elapsed_milliseconds = response_time

        # response_length = Content-length of the response (int)

        if exception:
            passfailstatus = "fail"
        else:
            passfailstatus = "pass"

        # Convert seconds since epoch to datetime with timezone
        start_time_epoch:float  = _kwargs.pop('start_time', None)    # time in seconds since the epoch, from start_time = time.time(), like 1745599619.385938
        start_time_dt:datetime  = datetime.fromtimestamp(start_time_epoch, tz=timezone.utc)
        start_time:str          = start_time_dt.strftime('%Y-%m-%d %H:%M:%S.%f %Z')       

        # Calculate transaction end_time as start_time + elapsed_milliseconds
        end_time_epoch:float    = start_time_epoch + (elapsed_milliseconds / 1000.0)
        end_time_dt:datetime    = datetime.fromtimestamp(end_time_epoch, tz=timezone.utc)
        end_time:str            = end_time_dt.strftime('%Y-%m-%d %H:%M:%S.%f %Z')

        url:str = _kwargs.pop('url', None) # not using this for now, but could be useful for debugging

        # Ensure the raw results file exists, create it with a header if it doesn't, give it a guaranteed unique name for this Test/Scenario/Job
        # Ensure output directory exists when provided
        if RESULTSDIR and str(RESULTSDIR).strip():
            try:
                os.makedirs(RESULTSDIR, exist_ok=True)
            except Exception as _eee:
                _debugprint(f"os.makedirs({RESULTSDIR}) failed: {_eee}")
        # Compose path (if RESULTSDIR is empty string, this will produce just the filename)
        raw_results_file = os.path.join( RESULTSDIR, f"raw_results.class_{myclass}.vuserid_{vuserid}.csv" )

        _debugprint(f"raw_results_file({raw_results_file})")
        if not os.path.exists(raw_results_file):
            with open(raw_results_file, "w") as file:
                header = "request_type,txnname,passfailstatus,elapsed_milliseconds,start_time,end_time,vuserid,iteration,script,myclass,mytask"
                file.write(f"{header}\n")
                if also_print_to_stdout:
                    print(f"RAWRESULTS,{header}")

        with open(raw_results_file, "a") as file:
            line = f"{request_type},{txnname},{passfailstatus},{elapsed_milliseconds},{start_time},{end_time},{vuserid},{iteration},{script},{myclass},{mytask}"
            file.write(line + "\n")
            if also_print_to_stdout:
                print(f"RAWRESULTS,{line}")

    except Exception as eee:
        print(f"write_raw_results_to_file > exception > {eee}")
        try:
            print(f"write_raw_results_to_file > IN >  type(request_type)={type(request_type)}        \t  request_type={request_type}        " )
            print(f"write_raw_results_to_file > IN >  type(name)={type(name)}                        \t  name={name}                        " )
            print(f"write_raw_results_to_file > IN >  type(response_time)={type(response_time)}      \t  response_time={response_time}      " )
            print(f"write_raw_results_to_file > IN >  type(response_length)={type(response_length)}  \t  response_length={response_length}  " )
            print(f"write_raw_results_to_file > IN >  type(exception)={type(exception)}              \t  exception={exception}              " )
            print(f"write_raw_results_to_file > IN >  type(start_time)={type(start_time)}            \t  start_time={start_time}            " )
            print(f"write_raw_results_to_file > IN >  type(end_time)={type(end_time)}                \t  end_time={end_time}                " )
            print(f"write_raw_results_to_file > IN >  type(url)={type(url)}                          \t  url={url}                          " )
            print(f"write_raw_results_to_file > IN >  type(context)={type(context)}                  \t  context={context}                  " )
            print(f"write_raw_results_to_file > IN >  type(_kwargs)={type(_kwargs)}                  \t  _kwargs={_kwargs}                  " )
        except:
            pass


#--------------------------------------------------#
# Extend PlaywrightUser class with member variables & methods we find useful in our testing
class EnhancedPlaywrightUser(PlaywrightUser):
    abstract = True
    """ set this explicitly here because it is not inherited from PlaywrightUser """

    # Global member variables that you can modify in any instance of this class you create, for example to disable PWTRACE collection once a test is solid.
    PWTRACE:bool = True
    """ (boolean) True or False do you want to create playwright trace files; one per failure and one for the most recent successful iteration """
    GET_DOM_XML:str = "none"
    """ (string) Controls DOM snapshot capture: 'none' (skip), 'all' (all vusers), 'onlyForVuser0' (vuser 0 only), 'onlyForVuser0Iteration0' (vuser 0, iteration 0 only) """
    TXNTIMEOUT:float = 30000
    """ TXNTIMEOUT in ms (30000 -> 30 seconds), default 5000 -> 5s is too short """
    INTERACTION_TIMEOUT:float = 15000
    """ Time in milliseconds to wait for the vuser to interact with a locator. For example: page.get_by_role("button", name="Log In").click( timeout=INTERACTION_TIMEOUT ). Default 60s (60000ms) is too long when we use test-assertions to end transaction timers. https://playwright.dev/docs/locators """
    INTER_ITERATION_DELAY_AVG:float = 2
    """ Average delay in seconds between iterations """
    INTER_ITERATION_DELAY_FUZ:float = 0.5
    """ INTER_ITERATION_DELAY will be range from (1-FUZ)*AVG to (1+FUZ)*AVG """
    ABORT_ITERATION_WHEN_TXN_FAILS:bool = True
    """ By default (False) the PlaywrightUser locust User class will continue running a task after a txn/event has failed. Set this to True to cause the vuser who has failed a txn to stop running a task, drop into except block, and proceed to the next iteration. """
    END_OF_TEST_PAUSE_SEC:float = 3600 # 3600 seconds = 1 hour # TODO describe what happens for k8spods & k8sjob to M&W pods after test is done
    """ await asyncio.sleep(END_OF_TEST_PAUSE_SEC) in on_stop at end of test. (only useful for mode = k8spods). Useful for giving time to download final pwtrace file at end of test before pod exits, or giving a buffer at end of test (prior to job termination hard stop) where pod remains up for debug purposes. """
    RESULTSDIR:str = ""
    """ Specified via locust command line arg "--resultsdir", this is where pwtrace*zip and raw_results* files are stored (raw_results* output is also printed to log so pwtrace is the main thing of concern here). Default (if arg not provided) will attempt to use current directory (so writing files doesnt fail). """
    runmode:str = ""
    """ Specified via locust command line arg "--runmode". e.g. local, localcontaineres, k8spods, k8sjob """
    parameters_yaml:str = ""
    """ Specified via locust command line arg "--parameters_yaml", this is a file where you have defined script parameters. e.g. example_GLOBAL_config.yaml """

    # (varying) Contextual metadata, changes during test execution
    currenttask:str|None                = None
    """ Dynamic string holding the name of the locust task currently being executed by this vuser. """
    iteration:int                       = -1
    """ Dynamic int holding the iteration number (e.g. 0, 1, 2, ...) currently being executed by this vuser. """
    currenttxn:str|None                 = None
    """ Dynamic string holding the name of the locust task currently being executed by this vuser. """
    iteration_start_timestamp:str       = str(int(time.time()*1000000))
    """ Dynamic string (e.g. '1717691234123456') holding the current iteration start time in microseconds (millionths of a second) since 1Jan1970 (i.e. the 'Unix epoch'). Mainly for internal use like OTEL header, filename substr, etc. """

    # (static) Contexutal metadata, set once at the start (in __init__ constructor for the locust User class)
    my_runner_client_id:str|None        = None
    """ "client_id" string of the the locust worker process where this vuser thread is running. Used internally as a 'return mailing address' when sending messages to the MasterRunner process. """
    vuser_uuid:str                      = str(uuid.uuid4())
    """ Static uuid string assigned to each vuser (aka virtual user, aka locust user). Has a one to one relationship with user.startuporderid """
    currentscript:str|None              = None
    """ Static string (e.g. "script01.py") holding the name of the script (aka module) where the locust User class (of this vuser) is defined. """
    currentclass:str|None               = None
    """ Static string (e.g. "Script01Persona") holding the name of the locust User class assigned to this virtual user (aka locust user, aka vuser) """
    startuporderid:int|None             = None
    """ Static sequence integer (e.g. 0, 1, 2, 3, ...) assigned to each Locust User (aka vuser) in the order in which they request a vuserid from the MasterRunner|LocalRunner. """
    vuserid:int                         = -99
    """ Static sequence integer (e.g. 0, 1, 2, ...) assigned to each Locust User (aka vuser) that is unique within their assigned locust User class. Default value -99 represents 'undefined vuserid' """
    myrandomseed:int|None               = None
    """ Static seed for pseudorandom number generator with default=user.vuserid (i.e. seed = 0, 1, 2, ...) so it is unique within a Locust User class """

    # Convience member variables & other internal variables
    BASEURL:str                         = ""
    """ Convenience member variable to hold the BASEURL in use by this vuser, making it easier to compartmentalize your script into methods (for readability and for maintainability) by passing in only the 'user' object as an arg. """
    locBaseFrame:Frame|Page|None        = None
    """ Convenience member variable used in common_viya module """
    locAppMenu:Locator|None             = None
    """ Convenience member variable used in common_viya module """
    locAppOptions:Locator|None          = None
    """ Convenience member variable used in common_viya module """
    iterationAllTxnPassed:bool|None     = None
    """ Internal boolean used when creating pwtrace file (e.g. successful-iteration, failed txn, or failed iteration where txn failed but ABORT_ITERATION_WHEN_TXN_FAILS=False ) """
    uniqueLogonUsername:str|None        = None
    """ Convenience member variable to hold the logon userid currently in use by this vuser, making it easier to compartmentalize your script into methods (for readability and for maintainability) by passing in only the 'user' object as an arg. """

    # internal variables
    flag__on_start_completed = False
    """ If there is an exception in the @perf decorator (for on_start) or if exception in on_start() method, then this will remain False.
    Becomes True once the wrapper HEADER has completed and on_start() has completed, then can get set back to False if there is an exception in the FOOTER.
    Then this var is used in @perf decorator (for 'tasks') to short circuit (fail fast) by raising an exception,
    instead of trying to run tasks with improperly initialized vuser.

    NOTE: This is because I do not know how to have a PlaywrightUser permanently exit (e.g. if there are not enough elements in the LOGONUSERIDS array for its vuserid).
    Thus far, attempts at having a vuser exit or stop itself have resulted with the LocustRunner/LocustMaster process re-starting the user apparently because
    the --run-time or --iterations have not yet been reached, as if it assumes the user exited or crashed accidentally. 
    """

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def __init__(self, parent):
        """ init constructor that runs when an instance of this class is created """
        _debugprint(f"__init__ > TOP")
        _debugprint(f"__init__ > pid({os.getpid()})\ttid({threading.get_ident()})")

        _debugprint(f"__init__ > 'self.__dict__'='{self.__dict__}'") # self.environment does not exist yet, so lets see what does
        _debugprint(f"__init__ > 'type(parent)'='{type(parent)}'")

        parentenv:Environment = parent # worker process / main thread
        if DEBUGGING:
            _debugprint(f"parentenv.__dict__:")
            pprint.pprint(parentenv.__dict__)

        parentrunner:LocalRunner|WorkerRunner = parentenv.runner
        if not isinstance(parentenv.runner, LocalRunner) and not isinstance(parentenv.runner, WorkerRunner):
            print(f"\nWARNING: Unexpected situation -> 'type(self.environment.runner)'='{type(parentenv.runner)}' is not in (LocalRunner, WorkerRunner)\n")

        self.my_runner_client_id = parentrunner.client_id

        self.printMyInfo("__init__")
        _debugprint(f"__init__ > BOT 1")

        # NOTE: The parent constructor copies this instance into "multiplier=1" sub-users (same pid different threads)
        #   so I run the following line AFTER setting all the variables common across the "multiplier=?" locust users.
        super().__init__(parent)
        _debugprint(f"__init__ > BOT 2")


    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def __setattr__(self, name, value):
        """ extend parent class __setattr__ method in order to disallow changing value of self.multiplier (default = 1) """
        lockedValueList = ('multiplier') # optionally lock this from being set
        lockedValueList = ()
        if name in lockedValueList and value is not None:
            # _debugprint(f"__setattr__ > preventing setting locked attribute name({name}) to value({value})")
            raise AttributeError(f"Cannot modify locked attribute '{name}' (value={value})")
        else:
            # Allow attribute creation & modification
            # _debugprint(f"__setattr__ > setting name({name}) to value({value})")
            super().__setattr__(name, value)


    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def printMyInfo(self, printprefix:str):
        """ customizable method that prints a snapshot of extended contextual info for your instance of this class  """
        if not DEBUGGING:
            return
        print(f"{printprefix} > #----~----~----~----~----~----~----~----~----~----~----~----~----~----~----~")
        print(f"{printprefix} >                                                                                    ")
        print(f"{printprefix} >                                       self({self})                                 ")
        print(f"{printprefix} >                                   id(self)({id(self)})                             ")
        print(f"{printprefix} >                                        pid({os.getpid()})                          ")
        print(f"{printprefix} >                                        tid({threading.get_ident()})                ")
        print(f"{printprefix} >                                thread name({threading.current_thread().name})      ")
        print(f"{printprefix} >                                 self.tasks({getattr(self, 'tasks', None)})         ")
        try:
            print(f"{printprefix} >                           self.environment({self.environment})                           ")
            print(f"{printprefix} >                  self.environment.__dict__({self.environment.__dict__})                  ")
            print(f"{printprefix} > self.environment.parsed_options.resultsdir({self.environment.parsed_options.resultsdir}) ")
            print(f"{printprefix} >    self.environment.parsed_options.runmode({self.environment.parsed_options.runmode})    ")
        except:
            print(f"{printprefix} >                    self.environment(... attribute does not exist ...)                    ")
        print(f"{printprefix} >                                                                                    ")
        print(f"{printprefix} >                               self.PWTRACE({self.PWTRACE})                         ")
        print(f"{printprefix} >                            self.TXNTIMEOUT({self.TXNTIMEOUT})                      ")
        print(f"{printprefix} >                   self.INTERACTION_TIMEOUT({self.INTERACTION_TIMEOUT})             ")
        print(f"{printprefix} >             self.INTER_ITERATION_DELAY_AVG({self.INTER_ITERATION_DELAY_AVG})       ")
        print(f"{printprefix} >             self.INTER_ITERATION_DELAY_FUZ({self.INTER_ITERATION_DELAY_FUZ})       ")
        print(f"{printprefix} >        self.ABORT_ITERATION_WHEN_TXN_FAILS({self.ABORT_ITERATION_WHEN_TXN_FAILS})  ")
        print(f"{printprefix} >                 self.END_OF_TEST_PAUSE_SEC({self.END_OF_TEST_PAUSE_SEC})           ")
        print(f"{printprefix} >                            self.RESULTSDIR({self.RESULTSDIR})                      ")
        print(f"{printprefix} >                                                                                    ")
        print(f"{printprefix} >                   self.my_runner_client_id({self.my_runner_client_id})             ")
        print(f"{printprefix} >                            self.vuser_uuid({self.vuser_uuid})                      ")
        print(f"{printprefix} >                                                                                    ")
        print(f"{printprefix} >                         self.currentscript({self.currentscript})                   ")
        print(f"{printprefix} >                          self.currentclass({self.currentclass})                    ")
        print(f"{printprefix} >                        self.startuporderid({self.startuporderid})                  ")
        print(f"{printprefix} >                               self.vuserid({self.vuserid})                         ")
        print(f"{printprefix} >                          self.myrandomseed({self.myrandomseed})                    ")
        print(f"{printprefix} >                   self.uniqueLogonUsername({self.uniqueLogonUsername})             ")
        print(f"{printprefix} >                                                                                    ")
        print(f"{printprefix} >                             self.iteration({self.iteration})                       ")
        print(f"{printprefix} >             self.iteration_start_timestamp({self.iteration_start_timestamp})       ")
        print(f"{printprefix} >                           self.currenttask({self.currenttask})                     ")
        print(f"{printprefix} >                            self.currenttxn({self.currenttxn})                      ")
        print(f"{printprefix} >                                                                                    ")
        # print(f"{printprefix} >                    parent.runner.client_id({parent.runner.client_id})              ") # this is consistent value printed from __init__ or from a task
        # print(f"{printprefix} >                            self.idontexist({self.idontexist})                      ") # e.g. AttributeError: 'ViyaViewer' object has no attribute 'idontexist'
        print(f"{printprefix} >                                                                             ")
        print(f"{printprefix} > #----~----~----~----~----~----~----~----~----~----~----~----~----~----~----~")


    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def getMyItemFromListParam(self, listparameter:tuple|list, vuserid:int=-99, randomize=False):
        """
        DEPRECATED
        
        NOTE: this was used for a prior version as a cleaner way to retrieve input parameters from parameters.py file(s), but now we use input yaml files to enable easier transition to sas-validation-scenarios and the "get parameter from GLOBAL yaml" code is directly in the "on_start" method of each persona py script files.
        
        <br><br><br><br>

        Safe & concise helper method to get "this vuser's" item from a list variable defined in the script's parameter file.
        - Safe because validation & error handling: e.g. if not enough items are in the list, then I will raise an IndexException with message clarifying that you need more items in the list parameter to support more vusers.<br>
        - Concise because it is one line in your script to get/set a parameter with all the validation & error handling in the method instead of in the script (improves script readability and maintainability by encapsulating redundant code).<br>

        <br>

        :param self: Since this is a member method of a class (in this case the EnhancedPlaywrightUser class), the first parameter is automatically reserved for Self@EnhancedPlaywrightUser, which is "passed in" like arg1.getMyItemFromListParam(arg2,arg3) instead of as an actual arg within the parenthesis.
        :param listparameter: A list of strings, ints, lists of strings, etc... potentially defined in *parameters*.py, or in the script itself.
        :param vuserid: Lookup index into the listparameter list. Default value is self.vuserid (which is distinct across locust users assigned to a given locust User class (aka persona)). Also, self.startup
        :return listparameter[vuserid] | exception:

        <br>

        Example 1: Use lookup index "self.<b><u>startuporderid</u></b>" to ensure each locust User (regardless of their 'locust User class') gets a unique logon id:

            LOGONUSERIDS = [ "rdtest0000", "rdtest0001", "rdtest0002", "rdtest0003", "rdtest0004", ]
            # ...
            myUniqueLogonId = self.getMyItemFromListParam(LOGONUSERIDS, self.startuporderid)

        <br>

        Example 2: Use lookup index "self.<b><u>vuserid</u></b>" to ensure users get their unique logon id from a particular list of ids pre-configured with persona based roles/permissions:

            LOGONUSERIDS_CasualAdmin         = [ "rdtest0000" ] # can support up to 1 locust User running this persona
            LOGONUSERIDS_CasualDataScientist = [ "rdtest0100", "rdtest0101", "rdtest0102", ] # supports up to 3 locust users
            LOGONUSERIDS_CasualAnalyst       = [ "rdtest0200", "rdtest0201", "rdtest0202", "rdtest0203", "rdtest0204", ] # supports up to 5 locust users

            class CasualAdmin(EnhancedPlaywrightUser):
                @pw
                @perf
                async def on_start(self:EnhancedPlaywrightUser, page: Page):
                    self.uniqueLogonUsername = self.getMyItemFromListParam(LOGONUSERIDS_CasualAdmin, self.vuserid)
            # ...
            class CasualDataScientist(EnhancedPlaywrightUser):
                @pw
                @perf
                async def on_start(self:EnhancedPlaywrightUser, page: Page):
                    self.uniqueLogonUsername = self.getMyItemFromListParam(LOGONUSERIDS_CasualDataScientist, self.vuserid)
            # ...
            class CasualAnalyst(EnhancedPlaywrightUser):
                @pw
                @perf
                async def on_start(self:EnhancedPlaywrightUser, page: Page):
                    self.uniqueLogonUsername = self.getMyItemFromListParam(LOGONUSERIDS_CasualAnalyst, self.vuserid)
            # ...

        """
        _debugprint(f"getMyItemFromListParam > TOP")
        if vuserid == -99:
            vuserid = self.vuserid  # Default to self.vuserid if no value is provided
        try:
            _debugprint(f"getMyItemFromListParam( self={self}, listparameter={listparameter}, vuserid={vuserid} )")
            _debugprint(f"getMyItemFromListParam > BOT")
            if randomize:
                return secrets.choice(listparameter)
            return listparameter[vuserid]
        except TypeError as eee:
            mymsg = f"TypeError: 'vuserid'='{vuserid}' not suitable as list lookup (e.g. listparameter[{vuserid}])."
        except IndexError as eee:
            mymsg = f"IndexError: Not enough values in list 'len(listparameter)'='{len(listparameter)}' for vuser with 'vuserid'='{vuserid}' to get their own distinct value."
        except Exception as eee:
            mymsg = f"Exception: 'type(eee).__name__'='{type(eee).__name__}' occurred, eee={eee}"
        self.print(f"getMyItemFromListParam > {mymsg}")
        _debugprint(f"getMyItemFromListParam > BOT")
        raise Exception (mymsg)

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def context(self) -> dict:
        """
        Member method of PlaywrightUser sub-class used in the 'txn' (aka 'event') method to get contextual metadata attached to each txn timing.<br>
        Critical for getting raw results (aka individual txn response times) in 'request' event listener method to write to log txn time along with useful context info.<br>
        """
        mycontext = super().context() # get the parent context first
        mycontext["startuporderid"]       = self.startuporderid
        mycontext["vuser_uuid"]           = self.vuser_uuid
        mycontext["my_runner_client_id"]  = self.my_runner_client_id
        mycontext["currentscript"]        = self.currentscript
        mycontext["currentclass"]         = self.currentclass
        mycontext["vuserid"]              = self.vuserid
        mycontext["iteration"]            = self.iteration
        mycontext["currenttask"]          = self.currenttask
        mycontext["currenttxn"]           = self.currenttxn
        mycontext["RESULTSDIR"]           = self.RESULTSDIR
        return mycontext

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def nowdttm(self) -> str:
        """ Consistently formatted datetime/timestamp string like "2024-10-15_161150.311" for log messages and file names like pwtrace*.zip """
        return datetime.now().strftime("%Y-%m-%d_%H%M%S.%f")[:-3]  # 2024-10-15_161150.311

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def print(self, value: str = ""): # formerly "pprint", now self.print(f"hello world with self context")
        """ Use this member method to print log messages with line prefixed by standardized contextual info, improving readability of logs
        and usable by status.sh script to get & print a listing of what each vuser is currently doing. Use this method as follows in any
        task or on_start/on_stop method:

            self.print(f"hello")
        """
        # print(f"print_with_perf_context TOP")
        print(f"{self.nowdttm()}\t{self.uniqueuserstr()}\t{value}")
        # print(f"print_with_perf_context BOT")

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def uniqueuserstr(self) -> str:
        """
        Returns a unique string for each vuser that also includes (after the "_") the current iteration, task & txn.

        f"{STARTUPID}.{VUSERUUID}.{WORKERID}.{USERCLASS}.{VUSERID}._.{ITERATION}.{TASK}.{TXN}"\n
        * STARTUPID = 0,1,2,... generated by the MasterRunner for a vuser (aka virtual user) when they request a 'vuserid'; indicates order in which vuserids were requested
        * VUSERUUID = uuid generated by a vuser during 'on_start > userinit()' to help the MasterRunner keep track of vuserids; unique for each vuser
        * WORKERID = client_id of the WorkerRunner a vuser is running on
        * USERCLASS = locust User class (aka script) assigned to the vuser
        * VUSERID = 0,1,2,... unique id within a given USERCLASS; can be used by a vuser to obtain a unique logon userid from a list (aka array) defined in the script's parameter file
        * ITERATION = 0,1,2,... number of times a vuser has completed one full iteration of its USERCLASS
        * TASK = the current task (within a USERCLASS) being run; at the start of each "iteration" the vuser randomly selects a task (from its USERCLASS) to run
        * TXN = name of the current transaction (aka "action", aka "locust event") that a vuser is running
        """
        # All of these EnhancedPlaywrightUser member variables are declared with default value of None, so I can simplify to return the string directly instead of using a series of try/except blocks to confirm variables are defined

        # static for the test run duration
        STARTUPID   = str(self.startuporderid)
        WORKERID    = str(self.my_runner_client_id)
        SCRIPT      = str(self.currentscript)
        USERCLASS   = str(self.currentclass)
        VUSERUUID   = str(self.vuser_uuid)
        VUSERID     = str(f"vuser_{self.vuserid}")
        # can change
        ITERATION   = str(f"iter_{self.iteration}")
        TASK        = str(self.currenttask)
        TXN         = str(self.currenttxn)
        # output options
        # NOTE: this is parsed from worker logs in status.sh to get live status of each vuser                               # syncpoint001
        # CONCISECONTEXT  = f"{USERCLASS}.{VUSERID}._.{ITERATION}.{TASK}.{TXN}"                                             # syncpoint001
        # FULLCONTEXT     = f"{STARTUPID}.{WORKERID}.{SCRIPT}.{USERCLASS}.{VUSERUUID}.{VUSERID}._.{ITERATION}.{TASK}.{TXN}" # syncpoint001
        FULLCONTEXT     = f"{STARTUPID}.{VUSERUUID}.{WORKERID}.{USERCLASS}.{VUSERID}._.{ITERATION}.{TASK}.{TXN}"            # syncpoint001
        return FULLCONTEXT
    # Last line of class EnhancedPlaywrightUser

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    def pageAndContextAreHealthy(self, debugprefix:str="") -> bool:
        """ Thorough test to determine if we ("self") have a healthy page and context; has ample debug logging if needed. """
        goodtogo = True
        if hasattr(self,"page") and self.page is not None:
            _debugprint(f"{debugprefix} INFO: Page exists and is not None...")
            # Page
            if self.page.is_closed():
                goodtogo = False
                _debugprint(f"{debugprefix} WARNING: Unable to stop tracing because > Page has been closed (self.page.is_closed() == True)")
            else:
                _debugprint(f"{debugprefix} INFO: Page is not closed, diving deeper to look at self.page.context")
                if hasattr(self.page,"context") and self.page.context is not None:
                    _debugprint(f"{debugprefix} INFO: Context exists and is not None...")
                    # Context
                    if hasattr(self.page.context,"_impl_obj") and hasattr(self.page.context._impl_obj,"_disposed"):
                        if self.page.context._impl_obj._disposed:
                            goodtogo = False
                            _debugprint(f"{debugprefix} WARNING: Unable to stop tracing because > Context has been closed (self.page.context._impl_obj._disposed == True)")
                        else:
                            _debugprint(f"{debugprefix} INFO: Context looks good (self.page.context._impl_obj._disposed is not True)")
                    else:
                        _debugprint(f"{debugprefix} INFO: Context looks good (self.page.context._impl_obj._disposed not defined)")
                else:
                    goodtogo = False
                    _debugprint(f"{debugprefix} WARNING: Unable to stop tracing because > self.page.context attribute doesnt exist or equals None")
        else:
            goodtogo = False
            _debugprint(f"{debugprefix} WARNING: Unable to stop tracing because > self.page attribute doesnt exist or equals None")
        return goodtogo

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    async def read_cmd_line_args(self):
        """
        Central method to read in cmd line args, then I can move when I call it if needed.
        """
        if self.RESULTSDIR == "":
            try:
                self.RESULTSDIR = self.environment.parsed_options.resultsdir
                _debugprint(f"DEBUG: read_cmd_line_args > self.RESULTSDIR({self.RESULTSDIR})")
            except Exception as eee:
                _debugprint(f"DEBUG: read_cmd_line_args > self.RESULTSDIR=...parsed_options...  eee({eee})")
        if self.runmode == "":
            try:
                self.runmode = self.environment.parsed_options.runmode
                _debugprint(f"DEBUG: read_cmd_line_args > self.runmode({self.runmode})")
            except Exception as eee:
                _debugprint(f"DEBUG: read_cmd_line_args > self.runmode=...parsed_options...  eee({eee})")
        if self.parameters_yaml == "":
            try:
                self.parameters_yaml = self.environment.parsed_options.parameters_yaml
                _debugprint(f"DEBUG: read_cmd_line_args > self.parameters_yaml({self.parameters_yaml})")

                # handle path variance depending on run mode by attempting to find it in the expected location for each mode
                #   if found then update self.parameters_yaml
                #   if not found raise exception
                if os.path.exists(         f"{self.parameters_yaml}"): # local & localcontainers
                    self.parameters_yaml = f"{self.parameters_yaml}"
                elif os.path.exists(       f"/lotest/src/{self.parameters_yaml}"): # k8spods
                    self.parameters_yaml = f"/lotest/src/{self.parameters_yaml}"
                else:
                    raise FileNotFoundError(f"{self.parameters_yaml} not found in expected locations.")

            except Exception as eee:
                _debugprint(f"DEBUG: read_cmd_line_args > self.parameters_yaml=...parsed_options...  eee({eee})")



    #--------------------------------------------------#
    async def get_vuserid(self):
        """
        TLDR; sets user.vuserid, user.currentclass, & user.currentscript

        Request a vuserid from the {Master,Local}Runner
        that is distinct across all vusers (virtual users)
        within each locust User class (e.g. script1.py > "class Script01(PlaywrightUser)")
        in your test (e.g. "locustfile.script01solo.py" > "from script1 import Script01").
        <br>
        Where a 1 vuser is equivalent to 1 locust user process when User.multiplier=1,
        or when multiplier=3 where you have 3 vusers per 1 locust user process.
        <br>
        What do you get by running this method:
        <ul>
            <li>
                user.vuserid: available after running this method in 'on_start', useful for various things such as 
                obtaining a unique logon id that no other vuser running the script will be using by adding this line
                at the top of a @task -> unique_logon_username = LOGONUSERIDS[user.vuserid], where
                LOGONUSERIDS is defined in a global parameter file
            </li>
            <li>
                user.myrandomseed: unique value across ALL vusers in the current test (based on script name and vuserid),
                in this method I also run 'random.seed( user.myrandomseed )' to ensure REPEATABLE pseudorandom number sequences
            </li>
        </ul>
        """
        _debugprint(f"get_vuserid 000")
        global vuseridsbyuserclass
        global vuserstartuporder
        myenv:Environment = self.environment
        if myenv.parsed_options is None:
            raise Exception("in common_epu > EnhancedPlaywrightUser > get_vuserid(): myenv.parsed_options is None, it should at least be an empty dictionary")

        # initialize locust User class variables that this method will set
        self.startuporderid = -1
        self.vuserid = -1
        # initialize STATIC locust User class variables that this method needs, unless they have been set elsewhere
        if not hasattr(self, 'vuser_uuid') or self.vuser_uuid is None:
            self.vuser_uuid = str(uuid.uuid4())
        if not hasattr(self, 'currentscript') or self.currentscript is None:
            self.currentscript = f"{self.__module__}.py"  # Name of python script (aka module) this locust user was assigned to (e.g. script01.py or myScriptA.py) 
        if not hasattr(self, 'currentclass') or self.currentclass is None:
            self.currentclass = self.__class__.__name__   # Name of User class (e.g. Script01 in script01.py, or MyUserClass01 in myScriptA.py)

        _debugprint(f"get_vuserid 020    user.vuser_uuid({self.vuser_uuid})")
        _debugprint(f"get_vuserid 020 user.currentscript({self.currentscript})")
        _debugprint(f"get_vuserid 020  user.currentclass({self.currentclass})")

        # debug output
        try:
            _debugprint(f"DEBUG: myenv.parsed_options._get_kwargs()({myenv.parsed_options._get_kwargs()})")
        except:
            pass

        try:
            # If vuserid is passed in as cmd line arg, then use that value
            self.vuserid = myenv.parsed_options.vuserid
            
            if self.vuserid is not None and isinstance(self.vuserid, int) and self.vuserid >= 0:
                print(f"INFO: user.vuserid({self.vuserid}) <- set from cmd line arg")
                return
            else:
                print(f"INFO: Locust cmd line arg --vuserid='{self.vuserid}' was not specified (or was not an integer >=0). So, I will request a vuserid from the locust leader (LocalRunner or MasterRunner).")
        except:
            print(f"INFO: --vuserid locust cmd line arg not specified, so I will proceed with my unique vuserid per User class allocation that works well with 'locust distributed mode'")

        #####
        # vuserid allocation approach for 'locust distributed mode'
        _debugprint(f"get_vuserid 099")
        _debugprint(f"vuser_uuid({self.vuser_uuid}) > userinit > vuseridsbyuserclass BEFORE > (id(vuseridsbyuserclass)={id(vuseridsbyuserclass)})  {vuseridsbyuserclass}")
        formSS5 = {
            "event_type"                : USER_ASKING_FOR_VUSERID,
            "vuser_uuid"                : self.vuser_uuid,
            "currentscript"             : self.currentscript,
            "currentclass"              : self.currentclass,
            "RETURN_ADDRESS_WORKER_ID"  : self.environment.runner.client_id, # id of WorkerRunner (or LocalRunner) where this vuser/locust_user is running
        }
        _debugprint(f"get_vuserid 100 formSS5({formSS5})")
        if isinstance(self.environment.runner, LocalRunner):
            _debugprint(f"get_vuserid 200")
            mylocalrunner:LocalRunner = self.environment.runner                         # strict typing gets me improved code autocomplete
            mylocalrunner.send_message(msg_type=USER_ASKING_FOR_VUSERID, data=formSS5)  # vuser sends request for vuserid to Master
            _debugprint(f"get_vuserid 250")
            # Originally I thought there was no need to wait for the master (i.e. LocalRunner) to update the data structure that is global and in shared memory with all vuser threads
            # but... 'send_message' is async and on rare occasion I have seen *this* code proceed to the next line before that message was received & processed, which led to a weird state
            # so, lets poll/wait similar to what I do below when running in distributed mode
            #user.vuserid = vuseridsbyuserclass[user.currentclass][user.vuser_uuid]
            #user.startuporderid = vuserstartuporder.index(user.vuser_uuid)
        elif isinstance(self.environment.runner, WorkerRunner):
            _debugprint(f"get_vuserid 300")
            myworkerrunner:WorkerRunner = self.environment.runner                       # strict typing gets me improved code autocomplete
            myworkerrunner.send_message(msg_type=USER_ASKING_FOR_VUSERID, data=formSS5) # vuser sends request for vuserid to Master
            _debugprint(f"get_vuserid 350")
        # Loop until data structure is updated by my WorkerRunner so that I (the vuser thread) can get my vuserid
        gotMyVuserId = False
        _debugprint(f"get_vuserid 500")
        for iii in range(0,600):
            _debugprint(f"get_vuserid 555")
            _debugprint(f"POLLING: vuser_uuid({self.vuser_uuid}) waiting for vuserid; vuseridsbyuserclass = {vuseridsbyuserclass}")
            try:
                _debugprint(f"get_vuserid 556")
                self.vuserid = vuseridsbyuserclass[self.currentclass][self.vuser_uuid]
                _debugprint(f"get_vuserid 557")
                self.startuporderid = vuserstartuporder.index(self.vuser_uuid)
                _debugprint(f"get_vuserid 558")
                gotMyVuserId = True
                break
            except:
                await asyncio.sleep(0.1) # 600 * 0.1 = 60 second timeout
        _debugprint(f"get_vuserid 700")
        
        if not gotMyVuserId:
            raise Exception(f"I am vuser with uuid({self.vuser_uuid}). I waited 60 seconds but never got the vuserid I requested...")

        _debugprint(f"get_vuserid 800")
        # random.seed( userclass*100000 + vuserid*1)
        # get index (positive integer) of my userclass
        # vuseridsbyuserclass # TODO commented this line ... not sure what it was for, doesnt Seem to be needed
        myenv:Environment = self.environment
        self.myrandomseed = None
        for classindex, classvalue in enumerate(myenv.user_classes):
            if self.currentclass in classvalue.__name__:
                self.myrandomseed = (classindex+1)*100000 + self.vuserid*1
                _debugprint(f"vuser_uuid({self.vuser_uuid}) > user.myrandomseed = {self.myrandomseed}\tfor classindex({classindex}),classvalue({classvalue})")
                random.seed( self.myrandomseed )
        _debugprint(f"get_vuserid 900")


    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    async def pwtraceStart(self):
        debugprefix = f"pwtraceStart(self={self}) >"
        _debugprint(f"{debugprefix} TOP")
        try:
            if self.PWTRACE:
                _debugprint(f"{debugprefix} Entering self.page.context.tracing.start")
                # await self.page.context.tracing.start(screenshots=True, snapshots=True, sources=True)
                await self.page.context.tracing.start(screenshots=False, snapshots=True, sources=True)
                _debugprint(f"{debugprefix} Exiting  self.page.context.tracing.start")
        except Exception as eee:
            _debugprint(f"{debugprefix} IGNORING Exception eee({eee})")
        _debugprint(f"{debugprefix} BOT")

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    async def pwtraceStop(self):
        debugprefix = f"pwtraceStop(self={self}) >"
        _debugprint(f"{debugprefix} TOP")
        try:
            if self.PWTRACE:
                output_dir = self.RESULTSDIR if self.RESULTSDIR else "."
                os.makedirs(output_dir, exist_ok=True)

                # Part 1: get a pwtracefilename (one per "successful-iteration", & one per failed txn/iteration)
                _debugprint(f"{debugprefix} self.PWTRACE == True")
                if self.iterationAllTxnPassed:
                    pwtracefilename = os.path.join( output_dir, f"pwtrace.successful-iteration.{self.currentclass}.{self.currenttask}.zip" )
                else:
                    # NOTE: if self.currenttxn = None in the pwtrace file name it may be due to ABORT_ITERATION_WHEN_TXN_FAILS = False, and at least one failed txn during the iteration
                    pwtracefilename = os.path.join( output_dir, f"pwtrace.s{self.startuporderid}.{self.currentclass}.{self.currenttask}.{self.currenttxn}.v{self.vuserid}.i{self.iteration}.zip" )
                temptracefname = os.path.join( output_dir, f"write_temp_trace_{self.vuser_uuid}.zip" )


                # Part 2: If page & context are still available, then stop tracing and write pwtrace file out
                if self.pageAndContextAreHealthy(debugprefix=f"{debugprefix} "):
                    with threading.Lock(): # makes this set of lines "atomic" so that once started they(i.e. LocustWorker) will not be interrupted/killed by the LocustRunner or LocustMaster like when stopping the locust test.
                        _debugprint(f"{debugprefix} await self.page.context.tracing.stop( path={temptracefname} )")
                        await self.page.context.tracing.stop( path=temptracefname )
                        if os.path.exists(pwtracefilename):
                            _debugprint(f"{debugprefix} os.remove({pwtracefilename})")
                            os.remove(pwtracefilename)
                        _debugprint(f"{debugprefix} os.rename({temptracefname}, {pwtracefilename})")
                        os.rename(temptracefname, pwtracefilename)
                        _debugprint(f"{debugprefix} DONE creating pwtracefile({pwtracefilename})")

                _debugprint(f"{debugprefix} done with 'pwtracefile stop' section")
                self.currenttxn = None
            else:
                _debugprint(f"{debugprefix} self.PWTRACE == False")
        except Exception as eee:
            _debugprint(f"{debugprefix} IGNORING Exception eee({eee}) ")
        _debugprint(f"{debugprefix} BOT")

    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    async def interIterationDelay(self):
        debugprefix = f"interIterationDelay(self={self}) >"
        _debugprint(f"{debugprefix} TOP")
        try:
            # Only run inter-iteration delay if self has the required attributes
            if hasattr(self, "INTER_ITERATION_DELAY_AVG") and hasattr(self, "INTER_ITERATION_DELAY_FUZ"):
                async with txn(self, "NAV999-InterIterationDelay"):
                    thinkTime_s = random.uniform( (1-self.INTER_ITERATION_DELAY_FUZ)*self.INTER_ITERATION_DELAY_AVG, (1+self.INTER_ITERATION_DELAY_FUZ)*self.INTER_ITERATION_DELAY_AVG )
                    self.print(f"self.INTER_ITERATION_DELAY_AVG({self.INTER_ITERATION_DELAY_AVG}), self.INTER_ITERATION_DELAY_FUZ({self.INTER_ITERATION_DELAY_FUZ}), thinkTime_s({thinkTime_s})")
                    await asyncio.sleep( thinkTime_s ) # I DO want this idle time included in the timer, so I use this instead of await self.page.wait_for_timeout( thinkTime_s*1000 )
        except Exception as eee:
            _debugprint(f"{debugprefix} IGNORING Exception eee({eee}) ")
        _debugprint(f"{debugprefix} BOT")


    #--------------------------------------------------#
    #--------------------------------------------------#
    #--------------------------------------------------#
    _dom_snapshot_counter:int = -1
    """ (int) Sequence number for dom snapshot filename """
    async def get_latest_dom_content(self) -> str:
        """
            Return DOM markup from page.content() with transient live-region containers removed so we dont see any old values.<br>
            For example, if I want to scrape the search results count after applying a filter in VI, I dont want it to also get the pre-filtered value (stored in the transient live-region containers).
        """
        # The following triple quoted text is the normal way to embed multiline javascript in python
        try:
            return await self.page.evaluate(
                """
                () => {
                    const root = document.documentElement.cloneNode(true);
                    const selectorsToRemove = [
                        '#sas-a11y-container',
                        '.sas_components-DirectSpeech-DirectSpeech_speech-container'
                    ];

                    for (const selector of selectorsToRemove) {
                        for (const element of root.querySelectorAll(selector)) {
                            element.remove();
                        }
                    }

                    return root.outerHTML;
                }
                """
            )
        except Exception as eee:
            msg = f"ERROR: Exception in get_latest_dom_content: {type(eee).__name__}: {eee}"
            eee.add_note(f"(exception occurred in method get_latest_dom_content)")
            _debugprint(msg)
            _debugprint(eee)
            #raise # TODO consider not raising exception since I dont want this to break scripts (it is primarily used for copilot assistance and debug output in log)
            return ""

    async def save_dom_xml_to_file(self):
        """
        After txn completes, capture DOM xml to file with name like this:
        <pre>
        dom_snapshot.{self.startuporderid}.{self._dom_snapshot_counter:06d}.{self.currentclass}.{self.iteration}.{self.currenttask}.{self.currenttxn}.xml
        dom_snapshot.0.000000.SearchPersona.0.SearchTask.001-OpenLoginPage.xml
        dom_snapshot.0.000001.SearchPersona.0.SearchTask.002-SignIn.xml
        dom_snapshot.0.000002.SearchPersona.0.SearchTask.003-WaitForHomePageToFullyLoad.xml
        NOTE: startuporderid is like a vuser id that is unique across all vusers, vuserid is unique within a class
        </pre>
        """
        # Check GET_DOM_XML setting to determine if DOM snapshot should be saved
        if self.GET_DOM_XML == "none":
            return
        elif self.GET_DOM_XML == "onlyForVuser0":
            if self.vuserid != 0:
                return
        elif self.GET_DOM_XML == "onlyForVuser0Iteration0":
            if self.vuserid != 0 or self.iteration != 0:
                return
        elif self.GET_DOM_XML != "all":
            _debugprint(f"Unknown GET_DOM_XML value: {self.GET_DOM_XML}, defaulting to 'none'")
            return
        
        try:
            self._dom_snapshot_counter += 1
            dom_content = await self.get_latest_dom_content()
            dom_filename = os.path.join(self.RESULTSDIR, f"dom_snapshot.{self.startuporderid}.{self._dom_snapshot_counter:06d}.{self.currentclass}.{self.iteration}.{self.currenttask}.{self.currenttxn}.xml")
            with open(dom_filename, "w", encoding="utf-8") as f:
                f.write(dom_content)
            _debugprint(f"DOM snapshot saved to {dom_filename}")
        except Exception as eee:
            _debugprint(f"DOM snapshot failed with: {eee}")


#--------------------------------------------------#
#--------------------------------------------------#
#--------------------------------------------------#
# Global variables, event hook method, & message handler methods
#   used for async requesting/assigning unique sequential vuserid to each locust user
from locust.rpc.protocol import Message
USER_ASKING_FOR_VUSERID="_user_asking_for_vuserid"
HERE_IS_YOUR_VUSERID="_here_is_your_vuserid"
vuserstartuporder:list[str] = []
"""
Global variable primarily maintained on the locust MasterRunner, propagated down to WorkerRunner(s) as needed.\n
vuserstartuporder[0] = user.vuser_uuid of 1st vuser to request a vuserid\n
vuserstartuporder[1] = user.vuser_uuid of 2nd vuser to request a vuserid\n
vuserstartuporder[2] = user.vuser_uuid of 3rd vuser to request a vuserid\n
"""
vuseridsbyuserclass:dict[str,dict[str,int]] = {}
"""
Global variable primarily maintained on the locust MasterRunner, propagated down to WorkerRunner(s) as needed.\n
vuseridsbyuserclass[user.currentclass][user.vuser_uuid] returns vuserid that is distinct within the User class.\n
Contents look something like this:\n
    {
        "MyPlaywrightUiBasedPersona01": {
            "096c0e98-cc6c-11ef-a697-0a0027000009": 0,
            "096c27b6-cc6c-11ef-bc46-0a0027000009": 1,
            "096c3cce-cc6c-11ef-9691-0a0027000009": 2,
        },
        "MyRestApiUserClass01": {
            "096c5952-cc6c-11ef-9a2c-0a0027000009": 0,
            "096c732e-cc6c-11ef-a8d9-0a0027000009": 1,
            "096c8864-cc6c-11ef-96fc-0a0027000009": 2,
        },
        "MyGatlingLikeStressScript01": {
            "096c9c0a-cc6c-11ef-a1d6-0a0027000009": 0,
            "096cac7c-cc6c-11ef-b054-0a0027000009": 1,
            "096ccd24-cc6c-11ef-9690-0a0027000009": 2,
        },
    }
"""


@events.init.add_listener
def locust_init(environment:Environment, **kw):
    """ 'init' event hook method that runs when Locust is started, after the Environment instance and locust runner instance have been created. """
    _debugprint(f"locust_init > environment.runner({environment.runner}) > TOP")
    if environment is not None and environment.runner is not None:
        environment.runner.register_message( USER_ASKING_FOR_VUSERID, _user_asking_for_vuserid )
        environment.runner.register_message( HERE_IS_YOUR_VUSERID, _here_is_your_vuserid )
        # initialize vuseridsbyuserclass with an empty dict for each User class in this test
        global vuseridsbyuserclass
        if environment.available_user_classes is not None:
            for key_userclass in environment.available_user_classes:
                vuseridsbyuserclass[key_userclass] = {}
        _debugprint(f"locust_init > environment.runner({environment.runner}) > BOT")


def _user_asking_for_vuserid(environment:Environment, msg:Message, **kw):
    """ message handler method used by worker to async request a vuserid from the locust master. Each locust user (aka vuser) asks for a unique sequential vuserid (eg 0,1,2,3,4,...) in userinit() (in on_start) that can be used in various ways such as seed for a pseudorandom number generator, index into a parameter file list variable, as part of a unqiue name for a resource in the AUT. """
    _debugprint(f"_user_asking_for_vuserid > MasterRunner checking...")
    # sent from locust user via its {Worker,Local}Runner
    # recieved and handled here by {Master,Local}Runner
    if isinstance(environment.runner, LocalRunner) or isinstance(environment.runner, MasterRunner):
        _debugprint(f"_user_asking_for_vuserid > environment.runner({environment.runner}) > isinstance")
        _debugprint(f"_user_asking_for_vuserid > msg.data = {msg.data}")
        msgdatafrom_locustuser = msg.data
        event_type:str                  = msgdatafrom_locustuser["event_type"]
        currentscript:str               = msgdatafrom_locustuser["currentscript"]
        currentclass:str                = msgdatafrom_locustuser["currentclass"]
        vuser_uuid:str                  = msgdatafrom_locustuser["vuser_uuid"]
        RETURN_ADDRESS_WORKER_ID:str    = msgdatafrom_locustuser["RETURN_ADDRESS_WORKER_ID"]

        def _get_next_vuserid(userclass:str = "Script01"):
            nextvuserid = 0
            global vuseridsbyuserclass
            for uuidstring in vuseridsbyuserclass[userclass]:
                thisvuserid = vuseridsbyuserclass[userclass][uuidstring]
                if thisvuserid >= nextvuserid:
                    nextvuserid = thisvuserid + 1
            return nextvuserid

        _debugprint(f"_user_asking_for_vuserid > _get_next_vuserid(userclass={currentclass})")
        nextvuserid = _get_next_vuserid(userclass=currentclass)
        global vuseridsbyuserclass
        global vuserstartuporder
        _debugprint(f"_user_asking_for_vuserid > environment.runner({environment.runner}) > BEFORE > vuseridsbyuserclass (id(vuseridsbyuserclass)={id(vuseridsbyuserclass)})  {vuseridsbyuserclass}")
        vuseridsbyuserclass[currentclass][vuser_uuid] = nextvuserid
        vuserstartuporder.append(vuser_uuid)
        _debugprint(f"_user_asking_for_vuserid > environment.runner({environment.runner}) > AFTER  > vuseridsbyuserclass (id(vuseridsbyuserclass)={id(vuseridsbyuserclass)})  {vuseridsbyuserclass}")
        
        RETURN_ADDRESS_MASTER_ID = "noreply-locust@MasterRunner"
        if isinstance(environment.runner, LocalRunner):
            RETURN_ADDRESS_MASTER_ID = environment.runner.client_id
        replytouser = {
            "event_type"                : HERE_IS_YOUR_VUSERID,
            "currentscript"             : currentscript,
            "currentclass"              : currentclass,
            "vuser_uuid"                : vuser_uuid,
            "vuserid"                   : nextvuserid,
            "vuseridsbyuserclass"       : vuseridsbyuserclass, # send the entire updated data structure back to the {Worker,Local}Runner
            "vuserstartuporder"         : vuserstartuporder,   # send this too
            "RETURN_ADDRESS_MASTER_ID"  : RETURN_ADDRESS_MASTER_ID,
        }
        environment.runner.send_message(msg_type=HERE_IS_YOUR_VUSERID, data=replytouser, client_id=RETURN_ADDRESS_WORKER_ID )

        # Validate that there are no duplicate vuseridsbyuserclass for any User class
        for key_userclass in vuseridsbyuserclass:
            vlist = vuseridsbyuserclass[key_userclass]
            for key_A in vlist:
                vuserid_A = vlist[key_A]
                for key_B in vlist:
                    vuserid_B = vlist[key_B]
                    if vuserid_A == vuserid_B and key_A != key_B:
                        _debugprint(f"\n\nERROR: Somehow I created duplicate vuserids ->  vuseridsbyuserclass[{key_userclass}][{key_A}]={vuserid_A}  &  vuseridsbyuserclass[{key_userclass}][{key_B}]={vuserid_B}\n\n")
    _debugprint(f"_user_asking_for_vuserid > MasterRunner gave vuser with uuid({vuser_uuid}) vuserid({nextvuserid}) within userclass({currentclass})")


def _here_is_your_vuserid(environment:Environment, msg:Message, **kw):
    """ message handler method used by the locust master to async send a vuserid back to the worker that requested it. """
    _debugprint(f"{HERE_IS_YOUR_VUSERID} > environment.runner({environment.runner}) > TOP")
    # sent from {Master,Local}Runner
    # recieved and handled here by {Worker,Local}Runner, where locust user can get it
    if isinstance(environment.runner, LocalRunner) or isinstance(environment.runner, WorkerRunner):
        # _debugprint(f"{HERE_IS_YOUR_VUSERID} > environment.runner({environment.runner}) > isinstance")
        msgdatafrom_locustmaster = msg.data
        event_type:str                          = msgdatafrom_locustmaster["event_type"]
        vuserid:int                             = msgdatafrom_locustmaster["vuserid"]
        updated_vlist:dict[str,dict[str,int]]   = msgdatafrom_locustmaster["vuseridsbyuserclass"]
        updated_startorder:list[str]            = msgdatafrom_locustmaster["vuserstartuporder"]
        currentscript:str                       = msgdatafrom_locustmaster["currentscript"]
        currentclass:str                        = msgdatafrom_locustmaster["currentclass"]
        vuser_uuid:str                          = msgdatafrom_locustmaster["vuser_uuid"]
        RETURN_ADDRESS_MASTER_ID:str            = msgdatafrom_locustmaster["RETURN_ADDRESS_MASTER_ID"]

        global vuseridsbyuserclass
        global vuserstartuporder
        # _debugprint(f"{HERE_IS_YOUR_VUSERID} > environment.runner({environment.runner}) > BEFORE > vuseridsbyuserclass (id(vuseridsbyuserclass)={id(vuseridsbyuserclass)})  {vuseridsbyuserclass}")
        vuseridsbyuserclass = updated_vlist
        vuserstartuporder = updated_startorder
        # _debugprint(f"{HERE_IS_YOUR_VUSERID} > environment.runner({environment.runner}) > AFTER  > vuseridsbyuserclass (id(vuseridsbyuserclass)={id(vuseridsbyuserclass)})  {vuseridsbyuserclass}")
    _debugprint(f"{HERE_IS_YOUR_VUSERID} > environment.runner({environment.runner}) > BOT")



#--------------------------------------------------#
#--------------------------------------------------#
#--------------------------------------------------#
def perf(func):
    """
    Decorator (aka "wrapper") for locust-playwright-python "on_start" and "Task" methods to facilitate "pre" and "post" operations for the wrapped method:
    - For "on_start()" it handles one time vuser (aka "Locust User") initilization that cant be handled in the EnhancedPlaywrightUser __init__ constructor such as: requesting a vuserid from the leader (LocalRunner or MasterRunner) if not already obtained via --vuserid cmd line arg.
    - For "@task" methods it handles "taskinit" context refresh such as increment the self.iteration counter, set self.iteration_start_timestamp, update self.currenttask, and reset some self.* variables.
    - For "@task" methods it handles the try/except/finally code required for raising exceptions to locust for inclusion in the results, also handles pwtrace file creation (start in pre, stop in post/finally).
    
    NOTE: Decorator order matters; here is a valid syntax example:

        @pw
        @perf
        async def on_start(self:EnhancedPlaywrightUser, page: Page):
            self.printMyInfo("on_start")
            self.uniqueLogonUsername = self.getMyItemFromListParam(example_parameters.LOGONUSERIDS)

        @task
        @pw
        @perf
        async def SfdPriorityAlertTriagePersona( self:EnhancedPlaywrightUser, page:PageWithRetry ):
            async with txn(self, "NAV001-OpenLoginPage"):
                await ViyaOpenLoginPage(self, BASEURL)
            # ...
    """
    modulename = inspect.stack()[1][1].split("/")[-1]
    userclass  = inspect.stack()[1][3]
    wrappedFunctionName = func.__name__ # i.e. on_start or the 'task method name', requires @perf to be the inner most wrapper method
    
    prefix = f"perfdecorator({modulename},{userclass},{wrappedFunctionName}) >"
    _debugprint(f"{prefix} TOP (of perf method)")


    async def on_stop_perf_wrapper(self:EnhancedPlaywrightUser, *args, **kwargs):
        _debugprint(f"{prefix}VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV")
        _debugprint(f"{prefix} HEADER > nothing to do... yet...")
        _debugprint(f"{prefix}   CORE > Entering {getattr(func, '__name__', '???')}")
        result = await func(self, *args, **kwargs)  # <-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-= decorator-core
        _debugprint(f"{prefix}   CORE > Exiting  {getattr(func, '__name__', '???')}")
        _debugprint(f"{prefix} FOOTER > nothing to do... yet...")
        _debugprint(f"{prefix}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^")
        return result                               # <-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-= decorator-core


    async def on_start_perf_wrapper(self:EnhancedPlaywrightUser, *args, **kwargs):
        _debugprint(f"{prefix}VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV")
        try:
            self.flag__on_start_completed = False
            _debugprint(f"{prefix} HEADER > TOP")
            _debugprint(f"{prefix} HEADER > get_vuserid")
            await self.get_vuserid()
            _debugprint(f"{prefix} HEADER > self.read_cmd_line_args()")
            await self.read_cmd_line_args()
            _debugprint(f"{prefix} HEADER > self.RESULTSDIR({self.RESULTSDIR})")
            _debugprint(f"{prefix} HEADER >    self.runmode({self.runmode})")
            _debugprint(f"{prefix} HEADER > random.seed( self.myrandomseed = self.vuserid )")
            self.myrandomseed = self.vuserid
            random.seed( self.myrandomseed )
            _debugprint(f"{prefix} HEADER > BOT")
        except Exception as eee:
            self.flag__on_start_completed = False
            _debugprint(f"{prefix} HEADER > IGNORING Exception eee({eee})")

        _debugprint(f"{prefix}   CORE > Entering {getattr(func, '__name__', '???')}")
        result = await func(self, *args, **kwargs)  # <-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-= decorator-core
        self.flag__on_start_completed = True
        _debugprint(f"{prefix}   CORE > Exiting  {getattr(func, '__name__', '???')}")

        try:
            _debugprint(f"{prefix} FOOTER > nothing to do... yet...")
        except Exception as eee:
            self.flag__on_start_completed = False
            _debugprint(f"{prefix} FOOTER > IGNORING Exception eee({eee})")
        _debugprint(f"{prefix}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^")
        return result                               # <-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-= decorator-core


    async def task_perf_wrapper(self:EnhancedPlaywrightUser, *args, **kwargs):
        _debugprint(f"{prefix}VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV")
        _debugprint(f"{prefix} HEADER > TOP")
        try:
            if not self.flag__on_start_completed:
                # NOTE: This "short circuit / fail fast" code path is required because I do not know how to have a PlaywrightUser permanently exit (e.g. if there are not enough elements in the LOGONUSERIDS array for its vuserid). Thus far, attempts at having a vuser exit or stop itself have resulted with the LocustRunner/LocustMaster process re-starting the user apparently because the --run-time or --iterations have not yet been reached, as if it assumes the user exited or crashed accidentally.
                msg = f"ERROR: self.perf_on_start_completed=False, which means my internal state is not fully formed, and I will abstain from running tasks. Context:"
                msg = f"{msg} startuporderid({getattr(self,'startuporderid',None)})"
                msg = f"{msg} currentclass({getattr(self,'currentclass',None)})"
                msg = f"{msg} vuserid({getattr(self,'vuserid',None)})"
                msg = f"{msg} currenttask({getattr(func,'__name__',None)})"
                print(msg)
                await self.page.wait_for_timeout(5000) # Avoid rapidly firing this short circuit (fail fast) code path
                raise Exception(msg)
            self.iteration_start_timestamp = str(int(time.time()*1000000))
            self.iteration += 1                 # increment by 1 at the start of task, __init__ value is 0 so first iteration is 1
            self.iterationAllTxnPassed = True   # Assume all is well until proven otherwise
            self.currenttask   = wrappedFunctionName
            self.currenttxn    = None
            # Avoid contamination from previous iteration by resetting self.loc* back to None
            self.locBaseFrame  = None 
            self.locAppMenu    = None
            self.locAppOptions = None
            _debugprint(f"{prefix} HEADER > self.currenttask({self.currenttask})")
            _debugprint(f"{prefix} HEADER > self.pwtraceStart() > entering")
            await self.pwtraceStart()
            _debugprint(f"{prefix} HEADER > self.pwtraceStart() > done")
        except Exception as eee:
            self.iterationAllTxnPassed = False
            _debugprint(f"{prefix} HEADER > raise Exception eee({eee})")
            raise # raise exception to task so that we proceed to the next iteration
        _debugprint(f"{prefix} HEADER > BOT")

        core_func_completed_successfully = False
        func_exception_msg = ""
        try:
            _debugprint(f"{prefix}   CORE > Entering {getattr(func, '__name__', '???')}")
            result = await func(self, *args, **kwargs)  # <-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-= decorator-core
            _debugprint(f"{prefix}   CORE > Exiting  {getattr(func, '__name__', '???')}")
            core_func_completed_successfully = True
        except Exception as eee:
            # hold on to exception until I have attempted the 'pseudo-finally' code
            core_func_completed_successfully = False
            func_exception_msg = eee
            
        _debugprint(f"{prefix} FOOTER > TOP")
        try: # 'pseudo-finally'
            _debugprint(f"{prefix} FOOTER > Entering self.pwtraceStop()")
            await self.pwtraceStop()
            _debugprint(f"{prefix} FOOTER > Exiting  self.pwtraceStop()")
        except Exception as eee:
            func_exception_msg = f"{func_exception_msg}\n{eee}"
            _debugprint(f"{prefix} FOOTER > Exception... I have added the msg to func_exception_msg({func_exception_msg})")
        try: # 'pseudo-finally'
            _debugprint(f"{prefix} FOOTER > Entering self.interIterationDelay()")
            await self.interIterationDelay()
            _debugprint(f"{prefix} FOOTER > Exiting  self.interIterationDelay()")
        except Exception as eee:
            func_exception_msg = f"{func_exception_msg}\n{eee}"
            _debugprint(f"{prefix} FOOTER > Exception... I have added the msg to func_exception_msg({func_exception_msg})")
        _debugprint(f"{prefix} FOOTER > BOT")

        if func_exception_msg != "":
            # Print the exception messages to log. Two cases possible:
            # 1. core ran fine but one or more 'pseudo-finally' blocks raised an Exception, I will want to see these print() to the log, especially since the txn will not fail since I wont be raising Exception from this wrapper.
            # 2. core returned an Exception, in which case the next conditional will raise that exception to the caller, essentially failing the txn, still useful to see the exception msg in the log at the point which it happened.
            print(f"\nERROR: Exceptions encountered in task_perf_wrapper():\n{func_exception_msg}\n")
        if not core_func_completed_successfully:
            # Now its time to raise the exception if the decorator-core func call returned an Exception
            raise Exception(func_exception_msg)
        _debugprint(f"{prefix}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^")
        return result                               # <-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-= decorator-core


    _debugprint(f"{prefix} BOT (of perf method... return one of 3 wrapper methods based on wrappedFunctionName({wrappedFunctionName}) being on_start, on_stop, or anything else")
    if wrappedFunctionName == "on_start":
        return on_start_perf_wrapper
    elif wrappedFunctionName == "on_stop":
        return on_stop_perf_wrapper
    else:
        return task_perf_wrapper
    # Last line of "def perf"












#--------------------------------------------------#
#--------------------------------------------------#
#--------------------------------------------------#
# Override "event" method with "txn" method:
#   from locust_plugins.users.playwright import event
#   from locust_plugins.users.playwright import PlaywrightUser
#   from locust.user import User
# Goal is to make some modifications:
# 1. rename to "txn" (i.e "transaction") which is the traditional term used in peformance testing, so script reads like -> async with txn(self, "02-SignIn"):
# 2. exclude failed txn response times from locust summary (which I have reverted now that getrawresults module separates passed from failed txn timings)
# 3. set User/self.currenttxn EPU member var which is used for context(); For example, if a txn fails then I can create a pwtrace file name containing txn name for faster debugging
# 4. rename screenshot png file created by locust on error (disabled for now because ss are typically blank and pwtrace file provides superior info for debugging)
#--------------------------------------------------#
from contextlib import asynccontextmanager
from locust.exception import CatchResponseError
@asynccontextmanager
async def txn( self:EnhancedPlaywrightUser|PlaywrightUser, name="unnamed", request_type="event" ):
    # # TODO temporary pause to see if the vuser's inhumanly fast speed is tripping an uncommon race condition 
    # await self.page.wait_for_timeout( 10 * 1000 ) # 10 seconds

    start_time = time.time()
    if isinstance(self, EnhancedPlaywrightUser):
        self.currenttxn = name  # <-- auto capture transaction name here for use later as needed (e.g. log messages, trace or screenshot file name)
        self.print(f"txn > TOP")
        # OTEL Header (see https://gitlab.sas.com/sasbbw/playwright-otel)
        await self.page.set_extra_http_headers({
            'step'          : str(self.currenttxn),                             # keys likely should not be changed, but the values could be changed, like for "user" you could use "logonid" instead of "vuserid"
            'user'          : str(f"vuser{self.vuserid}"),                      # all these values must strings
            'script'        : str(f"{self.currentclass}_{self.currenttask}"),   # locust User class + task name is the best identifier here since currentscript might contain multiple User classes which in turn contain 1 or more tasks
            'timestamp'     : str(self.iteration_start_timestamp), 
            'steptimestamp' : str(int(start_time*1000000)), 
        })

    start_perf_counter = time.perf_counter()
    try:
        yield
        self.environment.events.request.fire(
            request_type=request_type,
            name=name,
            start_time=start_time,
            response_time=(time.perf_counter() - start_perf_counter) * 1000,
            response_length=0,
            context={**self.context()},
            url=self.page.url if self.page else None,
            exception=None,
        )
    except Exception as eee:
        if isinstance(self, EnhancedPlaywrightUser):
            self.print(f"txn > failed")
            self.print(f"txn > {type(eee).__name__}: {eee}")
            self.iterationAllTxnPassed = False
        try:
            error = CatchResponseError(re.sub("=======*", "", str(eee)).replace("\n", "").replace(" logs ", " ")[:500])
        except:
            error = eee  # never mind
        if not self.error_screenshot_made:
            self.error_screenshot_made = True  # dont spam screenshots...
            if self.page:  # in ScriptUser runs we have no reference to the page so...
                # filename = os.path.join(self.RESULTSDIR, f"screenshot.{self.uniqueuserstr()}.png")
                # await self.page.screenshot( path=filename, full_page=False )
                #NOTE: I am disabling screenshots here since often they are blank or just cause issues
                pass
        self.environment.events.request.fire(
            request_type=request_type,
            name=name,
            start_time=start_time,
            response_time=(time.perf_counter() - start_perf_counter) * 1000, # with "common_getrawresults.py" I can exclude response time of failed txns from main summary but still show how long each took to fail
            # response_time=None, # This will exclude the failed txn response time from the locust summary
            response_length=0,
            url=self.page.url if self.page else None,
            context={**self.context()},
            exception=error,
        )
        if isinstance(self, EnhancedPlaywrightUser):
            if self.ABORT_ITERATION_WHEN_TXN_FAILS:
                # self.currenttxn = None  # txn done because it failed, but I want to retain the currenttxn name so I can put it in the pwtrace file name, I will set it to None after that (in the finally block)
                raise
    await asyncio.sleep(0.1)
    if isinstance(self, EnhancedPlaywrightUser):
        self.print(f"txn > BOT")
        await self.save_dom_xml_to_file()
        self.currenttxn = None  # txn done, unset this variable
        self.print(f"")         # print another blank msg just to get the pprint context for the status script to show txn=None so you can watch when vusers are in between txns
    # Last line of async def txn



#--------------------------------------------------#
#--------------------------------------------------#
#--------------------------------------------------#

