# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from events import *
from exception import *
from locust_plugins.users.playwright import event
import logging
from studio_actions import *
from auth import ldap_auth


class studio_program_flow:
    """Steps only. User/credential handling is done in studio_loadtest.py."""

    logger = logging.getLogger(__name__)
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG = 60000

    async def flow(self, page, user, password):
        page.set_default_timeout(timeout=self.TIMEOUT_LONG)
        self.logger.info(f"Starting studio_program_users_test for user {user}")

        try:
            async with event(self, "01: Authentication to /SASLogon"):
                await ldap_auth(page, user, password)

            async with event(self, "02: Navigating to SAS Studio"):
                await sas_studio_nav(page, self.logger, user)

            async with event(self, "03: Creating SAS Studio compute Context"):
                await create_compute_context(page, self.logger, user)

            async with event(self, "sp_04: Running sleep_20.sas program"):
                await run_prg(page, self.logger, "sleep_20.sas", user)

            async with event(self, "sp_05: Running sleep_40.sas program"):
                await run_prg(page, self.logger, "sleep_40.sas", user)

            async with event(self, "sp_06: Running sleep_60.sas program"):
                await run_prg(page, self.logger, "sleep_60.sas", user)

            async with event(self, "sp_07: Running sleep_80.sas program"):
                await run_prg(page, self.logger, "sleep_80.sas", user)

            async with event(self, "sp_08: Running sleep_100.sas program"):
                await run_prg(page, self.logger, "sleep_100.sas", user)
        finally:
            try:
                async with event(self, "sp_09: Signing Out"):
                    await sign_out(page, self.logger, user)
            except Exception:
                self.logger.exception(f"sign out failed for {user}")
