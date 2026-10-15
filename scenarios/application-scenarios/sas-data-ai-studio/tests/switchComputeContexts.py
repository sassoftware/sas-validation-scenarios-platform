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

    
class switchComputeContexts(PlaywrightUser):

    logger = logging.getLogger(__name__)
    multiplier = 1
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG = 60000

    @task
    @pw
    async def switch_compute_contexts(self, page: PageWithRetry):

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

        self.logger.info(f"Starting new switch_compute_contexts for user {self.user}")

        async with event(self, "01: Authentication to /SASLogon"):
            await ldap_auth(page, self.user, self.password)

        async with event(self, "02: Navigating to SAS Data and AI Studio"):
            await sas_studio_nav(page, self.logger, self.user)

        async with event(self, "03: Creating SAS Data and AI Studio compute Context"):
            await create_compute_context(page, self.logger, self.user)
             
        async with event(self, "04: Changing compute context"):
            context = "SAS Model Manager Compute Context"
            await change_compute_context(page=page, logger=self.logger, context=context)
            context1 = "SAS Studio Compute Context"
            await change_compute_context(page=page, logger=self.logger, context=context1)
            context2 = "SAS Studio Compute Context"
            await change_compute_context(page=page, logger=self.logger, context=context2)
            context3 = "SAS Visual Forecasting Compute Context"
            await change_compute_context(page=page, logger=self.logger, context=context3)    
            context4 = "SAS Visual Forecasting Compute Context"
            await change_compute_context(page=page, logger=self.logger, context=context4)  
            context5 = "SAS Model Manager Compute Context"
            await change_compute_context(page=page, logger=self.logger, context=context5)
            context6 = "SAS Studio Compute Context"
            await change_compute_context(page=page, logger=self.logger, context=context6)

        async with event(self, "05: Signing Out"):
            await sign_out(page, self.logger, self.user)