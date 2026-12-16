# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Individual SAS Studio UI action sequences.

These were originally inlined in NewStudio_test's task body. Pulling them
out into plain async functions (page, logger) -> None makes each step
independently readable/testable and keeps the main locustfile focused on
orchestration + user-list logic.
"""

import asyncio
import logging
import time
from playwright.async_api import Page, Locator, expect, TimeoutError as PlaywrightTimeoutError
from exception import *

LOADERS = ".spinner, .loading, .skeleton, [aria-busy='true'], [role='progressbar']"

async def settle(page: Page, timeout: int = 60_000):
    """Wait until the page has stopped loading things."""
    # 1. Network quiet (best effort; don't fail if a poller keeps it busy)
    try:
        await page.wait_for_load_state("networkidle", timeout=timeout)
    except Exception:
        pass

    # 2. All loaders/spinners gone (safe with multiple matches)
    await expect(page.locator(LOADERS)).to_have_count(0, timeout=timeout)

    # 3. Images finished
    await page.wait_for_function(
        "() => Array.from(document.images).every(i => i.complete)",
        timeout=timeout,
    )

    # 4. Fonts finished (returns undefined so it serializes cleanly)
    await page.evaluate("document.fonts.ready.then(() => undefined)")

async def open_tab(page: Page, tab: Locator, ready: Locator | None = None, timeout: int = 60_000):
    await tab.click()
    # Confirm the tab actually switched (works if your tabs use aria-selected)
    try:
        await expect(tab).to_have_attribute("aria-selected", "true", timeout=5_000)
    except AssertionError:
        pass  # not an ARIA tab; rely on the checks below
    await settle(page, timeout)
    if ready is not None:
        await expect(ready).to_be_visible(timeout=timeout)

async def open_report_via_search(self, page, report_name):
        self.logger.info(f"File folder Search Navigation: {report_name}")

        await page.get_by_test_id("newReportFromHome").click()
        await page.get_by_test_id("appMenuButton-button").click()
        await page.get_by_test_id("appMenu-quickStart").click()
        await page.locator("#sas_RC-dialog-header-1").get_by_text("Open").click()

        dialog = page.get_by_role("dialog", name="Open")
        search = dialog.get_by_role("textbox", name="Search")

        await search.focus()
        await page.keyboard.insert_text(report_name)
        await expect(search).to_have_value(report_name)  # proves the full text landed
        await page.wait_for_timeout(2000)                # just so you can see it

        await dialog.get_by_role("button", name="Start search").click()

        # Wait for the actual result instead of a header label
        result = (
            dialog.get_by_role("grid")
            .get_by_role("rowheader")
            .filter(has_text=report_name)
        ).first

        await expect(result).to_be_visible(timeout=30000)
        await result.dblclick()