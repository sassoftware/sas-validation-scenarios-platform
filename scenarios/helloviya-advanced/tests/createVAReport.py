# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

from events import *
from auth import *
from exception import *
from locust_plugins.users.playwright import PlaywrightUser, pw, event, PageWithRetry
import traceback
import asyncio
import logging
from locust import runners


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

        async with event(self, "03: Create New Report And Add Data"):
            try:
                self.logger.info(f"Start: Creating New Report and Adding Data")
                time.sleep(5)
                await expect(page.get_by_text("Explore and Visualize", exact=True)).to_be_visible(timeout=30000)
                # await expect(page.locator('[aria-label="SAS Content"]')).to_be_visible(timeout=20000)
                self.logger.info(f"newReport click")
                await page.get_by_test_id("newReportFromHome").click()
                await expect(page.get_by_test_id("dataPane")).to_be_visible(timeout=20000)
                self.logger.info(f"Selecting to add data")
                await page.get_by_text("Select to add data").click()
                await expect(page.get_by_text("Name")).to_be_visible(timeout=30000)
                self.logger.info(f"Searching for CLASS data")
                await page.locator('[placeholder="Search all data"]').fill("CLASS")
                self.logger.info(f"Searching for CLASS data")
                await page.get_by_label("Start search").click()
                await page.wait_for_timeout(3_000)
                await page.get_by_test_id("row-0-checkbox").click()
                await page.get_by_role("button", name="Add", exact=True).click()
                await expect(page.get_by_text("Editing")).to_be_visible()
                await expect(page.get_by_text("Report 1")).to_be_visible()
                await expect(page.get_by_test_id("appLayout-data-tabItem").locator("use")).to_be_visible()
                self.logger.info(f"Finished Creating New Report and Adding Data")
            except:
                await exception_handling("Failed to Create New Report and Adding Data", self.user)
                raise

        async with event(self, "04: Saving the New report"):
            try:
                self.logger.info("Start: Saving MyVA_Report Report")

                await page.get_by_test_id("appMenuButton-button").click()
                await page.get_by_test_id("appMenu-saveAs-text").click()

                # Scope everything to the Save As dialog
                save_as_dialog = page.get_by_label("Save As", exact=True)
                await save_as_dialog.wait_for(state="visible")

                await save_as_dialog.get_by_label("Folder tree").get_by_text("My Folder").dblclick()

                # Create file name
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                filename = f"MyVA_Report_{timestamp}"

                name_field = save_as_dialog.get_by_label("Name:", exact=True)
                await name_field.click()
                await name_field.fill(filename)

                # Click the Save button inside the dialog (not the toolbar one)
                await save_as_dialog.get_by_role("button", name="Save", exact=True).click()

                self.logger.info(f"Saved report as {filename}")
                await expect(page.get_by_text("Saving")).to_be_hidden()
                await expect(page.get_by_test_id("appMenuButton-button")).to_be_visible()
                self.logger.info(f"Finished Saving MyVA_Report Report")
            except:
                await exception_handling("Failed to Save MyVA_Report Report", self.user)
                raise

        async with event(self, "05: Closing New VA Report"):
            try:
                self.logger.info(f"Start: Closing New VA Report")
                await page.get_by_test_id("appMenuButton-button").click()
                await page.get_by_test_id("appMenu-closeReport-text").click()
                self.logger.info(f"Finished Closing New VA Report")
            except:
                await exception_handling("Failed to Close New VA Report", self.user)
                raise

        async with event(self, "06: Logging Out"):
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