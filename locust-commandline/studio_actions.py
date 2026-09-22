# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Individual SAS Studio UI action sequences.

These were originally inlined in NewStudio_test's task body. Pulling them
out into plain async functions (page, logger) -> None makes each step
independently readable/testable and keeps the main locustfile focused on
orchestration + user-list logic.
"""

import time
from playwright.async_api import Page, expect, TimeoutError as PlaywrightTimeoutError


async def create_compute_context(page: Page, logger):
    logger.info("Start: Creating Studio Compute Context")
    await expect(
        page.get_by_test_id("appHeaderToolbar-studioActiveServerObjectMarker").locator("svg")
    ).not_to_be_visible(timeout=60000)
    await expect(page.get_by_test_id("appHeaderToolbar-studioActiveServerButton")).to_be_visible(timeout=60000)
    time.sleep(3)
    logger.info("Closing the Start Page Tab")
    await page.get_by_test_id("tab-0").get_by_text("Start Page").click()
    await page.locator(
        ".sas-icon.sas_components-SVG-SVG_svg.sas_components-SVG-SVG_icon.sas_components-Icon-Icon_icon > .CloseTab"
    ).click()
    logger.info("Opening the New SAS Program Tab")
    await page.get_by_test_id("appHeaderToolbar-new-button").click()
    await page.get_by_test_id("appHeaderToolbar-sascode-text").click()
    await page.get_by_test_id("tab-group-bar-_root_").get_by_text("SAS Program.sas").click()
    await page.locator(".view-line").first.click()
    logger.info("Waiting for runButton to be enabled")
    await expect(page.get_by_test_id("programViewPane-toolbar-runButton")).to_be_enabled(timeout=60000)
    logger.info("Finished Creating Studio Compute Context")


async def file_upload_dialog(page: Page, logger):
    logger.info("File upload started")
    tab = page.get_by_test_id("studioPropertiesLayout-sasContent-tabItem")
    await tab.wait_for(state="visible")
    is_open = await tab.get_attribute("aria-selected") == "true"

    if not is_open:
        await tab.click()
        await expect(tab).to_have_attribute("aria-selected", "true")
    time.sleep(5)

    await page.get_by_test_id("sascontentNavPane-agGrid").get_by_text("SAS Content").dblclick()
    time.sleep(5)
    await page.get_by_test_id("sascontentNavPane-agGrid").get_by_text("Public").click()
    await page.get_by_test_id("sascontentNavPane-uploadButton").click()
    time.sleep(5)
    await page.get_by_label("Upload Files", exact=True).get_by_role("button", name="Cancel").click()


async def server_navigation(page: Page, logger):
    logger.info("Server Navigation started")
    tab = page.get_by_test_id("studioPropertiesLayout-sasServer-tabItem")
    await tab.wait_for(state="visible")
    is_open = await tab.get_attribute("aria-selected") == "true"
    if not is_open:
        await tab.click()
        await expect(tab).to_have_attribute("aria-selected", "true")
    time.sleep(7)
    await page.get_by_test_id("sasserverNavPane-agGrid").get_by_text("SAS Server").dblclick()
    time.sleep(5)
    await page.get_by_text("Home").dblclick()
    await page.get_by_text("sashelp").dblclick()
    await page.get_by_text("sasuser").dblclick()
    await page.get_by_text("SASUtilities").dblclick()
    await page.get_by_text("usr").dblclick()

async def run_prg(page: Page, logger, prg_name):
    logger.info(f"Opening {prg_name} program")
    await page.get_by_test_id("appHeaderToolbar-open").click()
    await page.get_by_role("button", name="SAS Folders SAS Content").dblclick()

    await page.get_by_role("rowgroup").filter(has_text="My FolderMy FavoritesFolder").click()
    await page.get_by_test_id("explorer-dialog-folder-tree").get_by_text("SAS Content", exact=True).first.dblclick()

    await page.get_by_test_id("member-list-grid-wrapper").get_by_text("Public").dblclick()
    await page.get_by_test_id("member-list-grid-wrapper").get_by_text(prg_name).click()
    await page.get_by_test_id("file-folder-dialog-firstButton").click()
    logger.info(f"Finished opening {prg_name} program")
    await page.get_by_test_id("tab-group-bar-_root_").get_by_text(prg_name).click()
    await page.get_by_test_id("tab-group-bar-left").get_by_text("Code").click()            
    await page.get_by_test_id("programViewPane-toolbar-runButton").click()     
    await expect(page.get_by_test_id("tab-group-bar-_root_").get_by_label("Processing").locator("svg")).not_to_be_visible(timeout=120000)
    await expect(page.get_by_test_id("programViewPane-toolbar-runButton")).to_be_enabled(timeout=120000)
    await expect(page.get_by_test_id("tab-group-bar-right").get_by_text("Results")).to_be_visible(timeout=60000)
    time.sleep(2)
    logger.info(f"Finished Running {prg_name} SAS Program")


async def run_flow(page: Page, logger, flow_name):
    await page.get_by_test_id("appHeaderToolbar-open").click()
    await page.get_by_role("button", name="SAS Folders SAS Content").dblclick()

    await page.get_by_role("rowgroup").filter(has_text="My FolderMy FavoritesFolder").click()
    await page.get_by_test_id("explorer-dialog-folder-tree").get_by_text("SAS Content", exact=True).first.dblclick()

    await page.get_by_test_id("member-list-grid-wrapper").get_by_text("Public").dblclick()
    await page.get_by_test_id("member-list-grid-wrapper").get_by_text(flow_name).click()
    await page.get_by_test_id("file-folder-dialog-firstButton").click()
    logger.info(f"Finished opening {flow_name} program")
    logger.info(f"Data Flow: {flow_name} successfully opened")

    await page.get_by_role("tablist").get_by_text(flow_name, exact=True).click()
    await page.get_by_test_id("flowtoolbar-runButton").click()
    logger.info("Clicked on Run to run the data flow")
    time.sleep(3)

    tab = page.get_by_role("tab").filter(has_text=flow_name)
    processing_indicator = tab.get_by_label("Processing").locator("svg")
    await expect(processing_indicator).not_to_be_visible(timeout=500000)
    await expect(page.get_by_test_id("flowtoolbar-runButton")).to_be_visible(timeout=120000)
    logger.info("Data Flow progress bar is no longer visible")
    logger.info(f"Data Flow: {flow_name} successfully completed")   
    
async def sign_out(page: Page, logger):
    logger.info("Start: Signing Out from SAS Studio")
    await page.locator(".sas_components-Banner-Banner_avatar-container").click()
    await page.get_by_text("Sign out").click()
    try:
        await page.get_by_role("button", name="Discard and exit").click(timeout=6000)
    except PlaywrightTimeoutError:
        logger.info("No 'Discard and Exit' dialog appeared, continuing.")
    await expect(page.get_by_role("heading", name="You have signed out.")).to_be_visible(timeout=60000)
    logger.info("Successfully Signed Out")
