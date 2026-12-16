# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import re

from events import *
from auth import *
from exception import *
from locust_plugins.users.playwright import PlaywrightUser, pw, event, PageWithRetry
import traceback
import asyncio
import logging
from locust import runners
from playwright.async_api import Page, Locator, expect

from va_actions import *



class exploreWarrantyAnalysis(PlaywrightUser):

    logger = logging.getLogger(__name__)
    multiplier = 1
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG = 60000

    @task
    @pw
    async def explore_warranty_analysis(self, page: Page, ready: Locator | None = None):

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

        async with event(self, "01: Starting New explore_warranty_analysis tests"):
            try:
                self.logger.info(f"Authenticating to SASLogon")
                await ldap_auth(page, self.user, self.password)
                self.logger.info(f"Authentication Successful")
            except:
                await exception_handling("Failed to Authenticate", self.user)
                raise

        async with event(self, "02: Navigating to SAS Visual Analytics"):
            self.logger.info(f"Navigating to SAS Visual Analytics")
            await page.goto("/SASVisualAnalytics", timeout=60000)
            timestamp = random.randint(1000, 9999)
            self.logger.info(f"Navigating to SAS Visual Analytics")

        async with event(self, "03: File folder Search Navigation"):
            await open_report_via_search(self, page, "Warranty Analysis")

        async with event(self, "04: Opening Warranty Analysis Sample Report"):
            self.logger.info(f"Opening Warranty Analysis Sample Report")
            await settle(page, timeout=60_000)

            # Optional extra readiness check supplied by the caller.
            # Because `ready` is a parameter with a default, it always exists.
            if ready is not None:
                await expect(ready).to_be_visible(timeout=60_000)

            heading = page.get_by_role("heading", name="Warranty Analysis", exact=True)
            # If it's inside an iframe, use instead:
            # heading = page.frame_locator("iframe[...]").get_by_role(
            #     "heading", name="Warranty Analysis", exact=True
            # )
            await expect(heading).to_be_visible(timeout=60_000)
            await heading.click()

            self.logger.info("Finished opening Warranty Analysis Sample Report")

        async with event(self, "05: Warranty Analysis Sample Report Tab Navigation"):
            self.logger.info(f" Warranty Analysis Sample Report Tab Navigation")
            await open_tab(page, page.get_by_role("tab", name="Cost Overview"),
                        ready=page.locator("canvas, table").first)
            await page.wait_for_timeout(3000) 
            await open_tab(page, page.get_by_role("tab", name="Detailed Cost Analysis"))
            await page.wait_for_timeout(3000)
            await open_tab(page, page.get_by_role("tab", name="Labor Details"))
            await page.wait_for_timeout(3000)
            await open_tab(page, page.get_by_role("tab", name="Labor Group Analysis and"))
            await page.wait_for_timeout(3000)

        async with event(self, "06: Closing New VA Report"):
            try:
                self.logger.info(f"Start: Closing New VA Report")
                await page.get_by_test_id("appMenuButton-button").click()
                await page.get_by_test_id("appMenu-closeReport-text").click()
                self.logger.info(f"Finished Closing New VA Report")
            except:
                await exception_handling("Failed to Close New VA Report", self.user)
                raise

        async with event(self, "07: Logging Out"):
            try:
                self.logger.info(f"Start: Logging Out of VA")
                await page.get_by_test_id("VAAppRootBanner-options").click()
                await page.get_by_test_id("VAAppRootBanner-signout-text").click()
                await expect(page.get_by_role("heading", name="You have signed out.")).to_be_visible()
                self.logger.info(f"Finished Logging Out of VA")
                self.logger.info(f"TESTS FINISHED")
            except:
                await exception_handling("Failed to Log Out of VA", self.user)
                raise