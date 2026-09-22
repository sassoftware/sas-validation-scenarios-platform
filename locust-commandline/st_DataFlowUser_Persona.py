# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from events import *
from auth import *
from exception import *
from locust_plugins.users.playwright import PlaywrightUser, pw, event, PageWithRetry
import traceback
import asyncio
import logging
from locust import runners, user
from studio_actions import *


class st_Persona1(PlaywrightUser):

    logger = logging.getLogger(__name__)
    multiplier = 1
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG = 60000

    @task
    @pw
    async def st_Persona1(self, page: PageWithRetry):

        # Lazily assign a user/password once per browser session, the first
        # time this session's task executes. We do this here (rather than in
        # on_start) because this Playwright plugin executes on_start and the
        # @pw-decorated task on two different underlying objects — an
        # instance attribute set in on_start is not visible from the task.
        # The hasattr check means each session still only picks a username
        # once and reuses it across subsequent iterations of the same task.
        if not hasattr(self, "user"):
            with usernames_lock:
                if len(usernames) == 0:
                    self.logger.info("No more users in the list, skipping this run")
                    return
                user_ray = usernames.pop(random.randrange(len(usernames)))
            self.user = user_ray[0]
            self.password = user_ray[1]

        browser = self.browser
        context = self.browser_context

        page.set_default_timeout(timeout=self.TIMEOUT_LONG)

        async with event(self, "01: Starting New SAS st_Persona1 tests"):
            try:
                self.logger.info("Authenticating to SASLogon")
                await ldap_auth(page, self.user, self.password)
                self.logger.info("Authentication Successful")
            except Exception:
                await exception_handling("Failed to Authenticate", self.user)
                raise

        async with event(self, "02: Navigating to SAS Studio"):
            self.logger.info("Navigating to SAS Studio")
            await page.goto("/SASStudio/", timeout=60000)

        async with event(self, "03: Creating SAS Studio compute Context"):
            try:
                await create_compute_context(page, self.logger)
            except Exception:
                await exception_handling("Failed to create compute context", self.user)
                raise

        async with event(self, "04: Running flow_from_analyst_optimize.flw Data Flow"):
            flow_name = "flow_from_analyst_optimize.flw"
            try:
                await run_flow(page, self.logger, flow_name)
            except Exception:
                await exception_handling(f"Failed to run {flow_name} Data Flow", self.user)
                raise
        
        async with event(self, "04: 40nodes.flw Data Flow"):
            flow_name = "40nodes.flw"
            try:
                await run_flow(page, self.logger, flow_name)
            except Exception:
                await exception_handling(f"Failed to run {flow_name} Data Flow", self.user)
                raise        

        async with event(self, "06: Signing Out"):
            try:
                await sign_out(page, self.logger)
            except Exception:
                await exception_handling("Failed to Sign Out", self.user)
                raise

           
 




 
