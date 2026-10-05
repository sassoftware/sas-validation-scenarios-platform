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


class studio_program_users(PlaywrightUser):

    logger = logging.getLogger(__name__)
    multiplier = 1
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG = 60000

    @task
    @pw
    async def studio_program_users_test(self, page: PageWithRetry):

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

        self.logger.info(f"Starting new studio_program_users_test for user {self.user}")

        async with event(self, "01: Authentication to /SASLogon"):
            await ldap_auth(page, self.user, self.password)
 
        async with event(self, "02: Navigating to SAS Studio"):
            await sas_studio_nav(page, self.logger, self.user)

        async with event(self, "03: Creating SAS Studio compute Context"):
            await create_compute_context(page, self.logger, self.user)

        async with event(self, "04: Running sleep_20.sas program"):
            prg_name = "sleep_20.sas"
            await run_prg(page, self.logger, prg_name, self.user)

        async with event(self, "05: Running sleep_40.sas program"):
            prg_name = "sleep_40.sas"
            await run_prg(page, self.logger, prg_name, self.user)

        async with event(self, "06: Running sleep_60.sas program"):
            prg_name = "sleep_60.sas"
            await run_prg(page, self.logger, prg_name, self.user)    

        async with event(self, "07: Running sleep_80.sas program"):
            prg_name = "sleep_80.sas"
            await run_prg(page, self.logger, prg_name, self.user)    

        async with event(self, "08: Running sleep_100.sas program"):
            prg_name = "sleep_100.sas"
            await run_prg(page, self.logger, prg_name, self.user)    

        async with event(self, "09: Running sleep_100.sas program"):
            prg_name = "sleep_100.sas"
            await run_prg(page, self.logger, prg_name, self.user)    

        async with event(self, "10: Running sleep_100.sas program"):
            prg_name = "sleep_100.sas"
            await run_prg(page, self.logger, prg_name, self.user)    

        async with event(self, "11: Running sleep_100.sas program"):
            prg_name = "sleep_100.sas"
            await run_prg(page, self.logger, prg_name, self.user)    

        async with event(self, "12: Signing Out"):
            await sign_out(page, self.logger, self.user)
 




 
