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
from playwright.async_api import Page, expect, TimeoutError as PlaywrightTimeoutError
from exception import *

async def sas_studio_nav(page: Page, logger, user):
    logger.info("Navigating to SAS Data and AI Studio")
    try:
        await page.goto("/SASDataAIStudio/", timeout=60000)
        logger.info("Successfully Navigated to SAS Data and AI Studio")
    except Exception:        
        logger.error(f"Failed to Navigate to SAS Data and AI Studio")
        try:
            await exception_handling("Failed to Navigate to SAS Data and AI Studio", user)
        except Exception:
            logger.exception("exception_handling itself failed")
        raise   # indented inside the except

async def create_compute_context(page: Page, logger, user):
    logger.info("Start: Creating compute context")
    try: 
        await expect(
            page.get_by_test_id("appHeaderToolbar-studioActiveServerObjectMarker").locator("svg")
        ).not_to_be_visible(timeout=60000)
        await expect(page.get_by_test_id("appHeaderToolbar-studioActiveServerButton")).to_be_visible(timeout=60000)
        await asyncio.sleep(3)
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
        logger.info("Finished creating compute context")
    except Exception:        
        logger.error(f"Failed to create compute context")
        try:
            await exception_handling("Failed to create compute context", user)
        except Exception:
            logger.exception("exception_handling itself failed")
        raise   # indented inside the except


async def change_compute_context(page: Page, logger, context: str) -> None:
    logger.info(f"Getting ready to change the context to {context}")
    server_button = page.get_by_test_id("appHeaderToolbar-studioActiveServerButton")

    await server_button.click()

    ITEM_SELECTOR = "span.sas_components-List-Item-Item_item-text"
    item = page.locator(ITEM_SELECTOR, has_text=context).first

    for _ in range(20):
        if await item.count():
            break
        await page.locator(ITEM_SELECTOR).last.hover()
        await page.mouse.wheel(0, 400)
        await page.wait_for_timeout(300)

    await item.scroll_into_view_if_needed()
    await item.click()

    # If the context is already active, this menu item won't appear.
    try:
        await page.get_by_text("Change Compute Context").click(timeout=5000)
        logger.info(f"Start: Changing to {context}")
        await page.get_by_role("button", name="Change").click()
        await expect(server_button).to_be_visible(timeout=60000)
    except:
        logger.info(f"Compute context is already at {context}, No change needed")
        await page.keyboard.press("Escape")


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

async def run_prg(page: Page, logger, prg_name, user):
    logger.info(f"Opening {prg_name} program")
    try:
        await page.get_by_test_id("appHeaderToolbar-open").click()
        await page.get_by_role("button", name="SAS Folders SAS Content").dblclick()
        await page.get_by_role("rowgroup").filter(has_text="My FolderMy FavoritesFolder").click()
        await page.get_by_test_id("explorer-dialog-folder-tree").get_by_text("SAS Content", exact=True).first.dblclick()
        await page.get_by_test_id("member-list-grid-wrapper").get_by_text("Public").dblclick()
        await page.get_by_test_id("member-list-grid-wrapper").get_by_text("sas-validation-scenarios").dblclick()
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
    except Exception:      
        logger.error(f"Failed to run {prg_name} program")
        try:
            await exception_handling(f"Failed to run {prg_name} program", user)  
        except Exception:
            logger.exception("exception_handling itself failed")
        raise   # indented inside the except

async def run_flow(page: Page, logger, flow_name, user):
    logger.info(f"Opening {flow_name} Data Flow")    
    try:
        await page.get_by_test_id("appHeaderToolbar-open").click()
        await page.get_by_role("button", name="SAS Folders SAS Content").dblclick()
        await page.get_by_role("rowgroup").filter(has_text="My FolderMy FavoritesFolder").click()
        await page.get_by_test_id("explorer-dialog-folder-tree").get_by_text("SAS Content", exact=True).first.dblclick()
        await page.get_by_test_id("member-list-grid-wrapper").get_by_text("Public").dblclick()
        await page.get_by_test_id("member-list-grid-wrapper").get_by_text("sas-validation-scenarios").dblclick()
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
    except Exception:      
        logger.error(f"Failed to run {flow_name} Data Flow")
        try:
            await exception_handling(f"Failed to run {flow_name} Data Flow", user)  
        except Exception:
            logger.exception("exception_handling itself failed")
        raise   # indented inside the except   

        
async def sign_out(page: Page, logger, user):
    logger.info("Start: Signing Out from SAS Studio")
    try:
        await page.locator(".sas_components-Banner-Banner_avatar-container").click()
        await page.get_by_text("Sign out").click()
        try:
            await page.get_by_role("button", name="Discard and exit").click(timeout=6000)
        except PlaywrightTimeoutError:
            logger.info("No 'Discard and Exit' dialog appeared, continuing.")
        await expect(page.get_by_role("heading", name="You have signed out.")).to_be_visible(timeout=60000)
        logger.info("Successfully Signed Out")
    except Exception:        
        logger.error(f"Failed to Sign Out from SAS Studio")
        try:
            await exception_handling("Failed to Sign Out from SAS Studio", user)
        except Exception:
            logger.exception("exception_handling itself failed")
        raise   # indented inside the except