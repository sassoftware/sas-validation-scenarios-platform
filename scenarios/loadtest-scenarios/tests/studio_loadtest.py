# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import asyncio
import random

from locust import task
from locust.exception import StopUser
from locust_plugins.users.playwright import PlaywrightUser, pw, PageWithRetry

# usernames / usernames_lock / the test_start listeners live in auth.py
from events import *
from auth import *

from studio_dataflow_users import studio_dataflow_flow
from studio_program_users import studio_program_flow
from studio_switchcontext_users import studio_switchcontext_flow


class StudioBaseUser(PlaywrightUser):
    """Owns all credential handling. Subclasses get a flow(page, user, password)
    from the flow classes and never touch the username pool themselves."""

    abstract = True

    POOL_WAIT_TRIES = 30      # wait up to POOL_WAIT_TRIES * POOL_WAIT_SECS for the
    POOL_WAIT_SECS = 2        # pool to be filled by the master's test_users message

    @task
    @pw
    async def run_flow_with_user(self, page: PageWithRetry): 
        # Check out a credential for this iteration (not stored on self, because
        # the plugin runs on_start and the @pw task on different objects).
        creds = None
        for _ in range(self.POOL_WAIT_TRIES):
            with usernames_lock:
                if usernames:
                    creds = usernames.pop(random.randrange(len(usernames)))
                    break
            await asyncio.sleep(self.POOL_WAIT_SECS)

        if creds is None:
            self.logger.warning("No credentials available, stopping this user")
            raise StopUser()

        user, password = creds[0], creds[1]
        try:
            await self.flow(page, user, password)
        finally:
            # Always hand the account back so the pool never drains
            with usernames_lock:
                usernames.append(creds)


# The flow class comes first in the bases so its flow() is the one used.
class studio_dataflow_users(studio_dataflow_flow, StudioBaseUser):
    weight = 30


class studio_program_users(studio_program_flow, StudioBaseUser):
    weight = 30


class studio_switchcontext_users(studio_switchcontext_flow, StudioBaseUser):
    weight = 40
