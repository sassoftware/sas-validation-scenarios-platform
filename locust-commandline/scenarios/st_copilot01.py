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
from locust import runners, user
from studio_actions import *


class st_copilot01(PlaywrightUser):

    logger = logging.getLogger(__name__)
    multiplier = 1
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG = 60000

    @task
    @pw
    async def st_copilot01_test(self, page: PageWithRetry):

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

        async with event(self, "01: Starting New SAS st_copilot01 tests"):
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

    
        async with event(self,"03: Copilot Prompts"):
            self.logger.info("Navigating to SAS Viya Copilot")            
            await page.get_by_role("button", name="Show SAS Viya Copilot side").click()
            await page.get_by_text("SAS Viya Copilot", exact=True).click()
            await page.locator(".sas_components-Layouts-Flow-Flow_flow-horizontal.sas_components-ChatInput-ChatInput_inputWrapper").click()
            await page.get_by_role("gridcell", name="SAS Program Current file,").click()

            input_box = page.get_by_test_id("chatArea-chatPane-input-input-textarea")
            submit_button = page.get_by_test_id("chatArea-chatPane-input-submit-button")
            chat_pane = input_box.locator("xpath=ancestor::*[.//*[contains(@class,'ChatBubble')]][1]")

            bubbles = chat_pane.locator(
                "[class*='ChatBubble-UserBubble_container'], [class*='ChatBubble-AssistantBubble_assistant-bubble']"
            )
            busy = chat_pane.locator("[class*='BusyStateIndicator']").first

            async def send_message_and_get_reply(message: str, busy_timeout: int = 60_000) -> str:
                """
                Send a message to Copilot and return the assistant's reply text.

                busy_timeout: how long (ms) to wait for the busy indicator to disappear.
                              Defaults to 60s; pass a larger value for prompts that
                              generate long/complex responses (e.g. full SAS programs).
                """
                count_before = await bubbles.count()

                await input_box.fill(message)
                await submit_button.click()

                try:
                    await expect(busy).to_be_visible(timeout=10_000)
                except AssertionError:
                    pass  # response may have been too fast to catch the spinner
                await expect(busy).to_be_hidden(timeout=busy_timeout)

                await expect(bubbles).not_to_have_count(count_before, timeout=10_000)
                assert await bubbles.count() >= count_before + 2, "No reply bubble appeared"

                reply = bubbles.last
                await expect(reply).not_to_be_empty()
                response_text = (await reply.inner_text()).strip()
                assert response_text, "Reply bubble was empty"
                assert response_text != message, "Last bubble is still the user's message"
                assert not response_text.startswith("Error:"), f"Copilot returned an error: {response_text}"

                return response_text

            # --- Second message: complex code-generation request (longer timeout) ---
            code_gen_message = ("Write a complete SAS program that simulates 1,000,000 customer records with variables for age, income, region, purchase history, and churn status. Clean the data, handle missing values, and then run PROC MEANS, PROC FREQ, PROC REG, and PROC LOGISTIC analyses. Export the results to Excel, and add detailed comments on every step explaining what it does and why. Use correct SAS syntax and SAS supported functions")
            self.logger.info(f"Sending code generation message to Copilot: {code_gen_message}")

            reply_2 = await send_message_and_get_reply(code_gen_message, busy_timeout=180_000)
            self.logger.info(f"Reply 2: {reply_2}")
            await asyncio.sleep(10)  # wait for the code block to render


        async with event(self,"04: Applying generated code to the editor"):
            self.logger.info("Applying generated code to the editor")
            # --- Apply the generated code to the editor ---
            # The code block's own toolbar (separate from the message-level
            # Copy/Read-aloud toolbar) lives in a container with id="code-block-toolbar"
            # and is empty until hover. The "_event-container" class suggests that
            # wrapper -- not the inner Monaco textbox -- is what listens for hover.
            code_event_container = chat_pane.locator("[class*='CodeEditor_event-container']").last
            await expect(code_event_container).to_be_visible(timeout=10_000)
            await code_event_container.hover()

            code_toolbar = chat_pane.locator("#code-block-toolbar").last
            apply_button = code_toolbar.get_by_role("button", name="Apply", exact=False)

            try:
                await expect(apply_button).to_be_visible(timeout=10_000)
                await apply_button.click()

            except AssertionError:
                # --- FALLBACK DEBUG: dump the toolbar's HTML once hover has fired ---
                toolbar_html = await code_toolbar.inner_html()
                print("=== DEBUG: code-block-toolbar HTML after hover ===")
                print(toolbar_html)
                print("=== END DEBUG ===")
                raise

        async with event(self,"05: Running CoPilot generated code"):
            self.logger.info("Running CoPilot generated code")
            await page.get_by_test_id("tab-group-bar-_root_").get_by_text("SAS Program.sas").click()
            time.sleep(7)
            await page.get_by_test_id("tab-group-bar-left").get_by_text("Code").click()            
            await page.get_by_test_id("programViewPane-toolbar-runButton").click()     
            await expect(page.get_by_test_id("tab-group-bar-_root_").get_by_label("Processing").locator("svg")).not_to_be_visible(timeout=120000)
            await expect(page.get_by_test_id("programViewPane-toolbar-runButton")).to_be_enabled(timeout=180000)
            await expect(page.get_by_test_id("tab-group-bar-right").get_by_text("Results")).to_be_visible(timeout=60000)

            await asyncio.sleep(10)
            await page.get_by_test_id("programViewPane-toolbar-saveButton").click()
            await page.get_by_role("gridcell", name=" My Folder My Folder").dblclick()
            await page.get_by_role("textbox", name="Name:").click()

            timestamp = datetime.now().strftime("%m%d-%H%M%S")
            file_name = f"copilot1_{timestamp}"
            self.logger.info(f"Program Name: {file_name}")
            await page.get_by_role("textbox", name="Name:").fill(file_name)
            await page.get_by_test_id("file-folder-dialog-firstButton").click()
            time.sleep(5)


        async with event(self, "06: Signing Out"):
            try:
                await sign_out(page, self.logger)
            except Exception:
                await exception_handling("Failed to Sign Out", self.user)
                raise

           



 
