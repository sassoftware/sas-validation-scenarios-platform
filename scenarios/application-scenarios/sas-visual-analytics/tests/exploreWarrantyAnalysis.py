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


LOADERS = ".spinner, .loading, .skeleton, [aria-busy='true'], [role='progressbar']"

async def settle(page: Page, timeout: int = 30_000):
    """Wait until the page has stopped loading things."""
    # 1. Network quiet (best effort; don't fail if a poller keeps it busy)
    try:
        await page.wait_for_load_state("networkidle", timeout=timeout)
    except Exception:
        pass

    # 2. Every loader/spinner currently in the DOM is gone
    loaders = page.locator(LOADERS)
    for i in range(await loaders.count()):
        await loaders.nth(i).wait_for(state="hidden", timeout=timeout)

    # 3. Images and fonts finished
    await page.wait_for_function(
        "() => Array.from(document.images).every(i => i.complete)",
        timeout=timeout,
    )
    await page.evaluate("document.fonts.ready")

async def open_tab(page: Page, tab: Locator, ready: Locator | None = None, timeout: int = 30_000):
    await tab.click()
    # Confirm the tab actually switched (works if your tabs use aria-selected)
    try:
        await expect(tab).to_have_attribute("aria-selected", "true", timeout=5_000)
    except AssertionError:
        pass  # not an ARIA tab; rely on the checks below
    await settle(page, timeout)
    if ready is not None:
        await expect(ready).to_be_visible(timeout=timeout)


class createVAReport(PlaywrightUser):

    logger = logging.getLogger(__name__)
    multiplier = 1
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG = 60000

    @task
    @pw
    async def create_va_report(self, page: PageWithRetry):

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

        async with event(self, "01: Starting New create_va_report tests"):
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
            self.logger.info("File folder Search Navigation")

            await page.get_by_test_id("newReportFromHome").click()
            await page.get_by_test_id("appMenuButton-button").click()
            await page.get_by_test_id("appMenu-quickStart").click()

            await page.locator("#sas_RC-dialog-header-1").get_by_text("Open").click()

            # Scope everything to the Open dialog
            dialog = page.get_by_role("dialog").filter(
                has=page.locator("#sas_RC-dialog-header-1")
            )

            # Run the search
            search_box = dialog.get_by_role("textbox", name="Search")
            await search_box.click()
            await search_box.fill("Warranty Analysis")
            await expect(search_box).to_have_value("Warranty Analysis")
            await dialog.get_by_role("button", name="Start search").click()

            # Sync point: the dialog switches to the "Search Results" view
            await expect(
                dialog.get_by_text("Search Results", exact=True)
            ).to_be_visible(timeout=30000)

            # The grid is no longer in region "Folder contents", so scope to the dialog
            grid = dialog.get_by_role("grid")
            await expect(grid).to_be_visible(timeout=30000)

            # Find the result by name (row header, label, or plain text, whichever matches)
            result = (
                grid.get_by_role("rowheader").filter(has_text="Warranty Analysis")
                .or_(grid.get_by_label(re.compile(r"Warranty Analysis")))
                .or_(grid.get_by_text("Warranty Analysis", exact=True))
            ).first

            await expect(result).to_be_visible(timeout=30000)
            await result.dblclick()



        async with event(self, "04: Opening Warranty Analysis Sample Report"):
            self.logger.info(f"Opening Warranty Analysis Sample Report")
            # await page.get_by_role("button", name="Open", exact=True).click()
            # await expect(page.get_by_text("Opening report...")).not_to_be_visible(timeout=30000)

            
            await page.get_by_role("heading", name="Warranty Analysis").click()
            self.logger.info(f"Finished opening Sample Report")

        async with event(self, "05: Warranty Analysis Sample Report Tab Navigation"):
            self.logger.info(f" Warranty Analysis Sample Report Tab Navigation")


            await open_tab(page, page.get_by_role("tab", name="Cost Overview"),
                        ready=page.locator("canvas, table").first)

            await open_tab(page, page.get_by_role("tab", name="Detailed Cost Analysis"))

            await open_tab(page, page.get_by_role("tab", name="Labor Details"))

            await open_tab(page, page.get_by_role("tab", name="Labor Group Analysis and"))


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