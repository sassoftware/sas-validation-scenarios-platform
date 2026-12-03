# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from events import *
from auth import *
from exception import *
from locust_plugins.users.playwright import PlaywrightUser, pw, event, PageWithRetry
import asyncio
import logging
import random

from viyacli_actions import run_sas_batch_job


class hello_cli(PlaywrightUser):

    logger = logging.getLogger(__name__)
    multiplier = 1
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG =  60000

    @task
    @pw
    async def hello_cli_test(self, page: PageWithRetry):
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

        self.logger.info(f"Starting new hello_cli test for user {self.user}")
 
        async with event(self, "01: Starting New hello_viya cli batch tests"):
            try:
                result = await asyncio.to_thread(
                    run_sas_batch_job,
                    "/lotest/src/hello_cli.sas",
                    self.user,
                    self.password,
                )
                if result.returncode != 0:
                    self.logger.error(f"{self.user}: job failed with code {result.returncode}")
            except Exception:
                self.logger.exception(f"{self.user}: batch test failed")
                raise