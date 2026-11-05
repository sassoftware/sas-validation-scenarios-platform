# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from events import *
from exception import *
from locust_plugins.users.playwright import event
import logging
from studio_actions import *
from auth import ldap_auth


class studio_dataflow_flow:
    """Steps only. User/credential handling is done in studio_loadtest.py."""

    logger = logging.getLogger(__name__)
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG = 60000

    async def flow(self, page, user, password):
        page.set_default_timeout(timeout=self.TIMEOUT_LONG)
        self.logger.info(f"Starting studio_dataflow_users_test for user {user}")

        try:
            async with event(self, "01: Authentication to /SASLogon"):
                await ldap_auth(page, user, password)

            async with event(self, "02: Navigating to SAS Studio"):
                await sas_studio_nav(page, self.logger, user)

            async with event(self, "03: Creating SAS Studio compute Context"):
                await create_compute_context(page, self.logger, user)

            async with event(self, "df_04: Running queryFlow.flw Data Flow"):
                await run_flow(page, self.logger, "queryFlow.flw", user)

            async with event(self, "df_05: Running flow_from_analyst_optimize.flw Data Flow"):
                await run_flow(page, self.logger, "flow_from_analyst_optimize.flw", user)

            async with event(self, "df_06: Running 40nodes.flw Data Flow"):
                await run_flow(page, self.logger, "40nodes.flw", user)
        finally:
            # Sign out even if a step failed, so the next iteration starts clean
            try:
                async with event(self, "df_07: Signing Out"):
                    await sign_out(page, self.logger, user)
            except Exception:
                self.logger.exception(f"sign out failed for {user}")
