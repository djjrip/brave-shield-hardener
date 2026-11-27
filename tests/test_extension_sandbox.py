"""Sandbox integration test: verifies the MV3 extension kills koddo.to popups while allowing user new tabs."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

EXT_DIR = str((Path(__file__).resolve().parent.parent / "extension").resolve())


def test_extension_kills_koddo_popups_and_allows_user_tabs() -> None:
    with tempfile.TemporaryDirectory() as user_data:
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(
                user_data,
                headless=False,
                args=[
                    "--headless=new",
                    f"--disable-extensions-except={EXT_DIR}",
                    f"--load-extension={EXT_DIR}",
                ],
            )
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(
                "https://koddo.to/en/watch-tv/m7mdvy9a?season=1&episode=1",
                wait_until="domcontentloaded",
                timeout=20000,
            )
            time.sleep(3)

            # 1. Trigger koddo.to popup click -> must be killed (stays at 1 tab)
            page.mouse.click(640, 360)
            time.sleep(2)
            assert len(ctx.pages) == 1, f"Popup survived: {[pg.url for pg in ctx.pages]}"

            # 2. User opens their own new tab -> must stay open (2 tabs)
            user_tab = ctx.new_page()
            user_tab.goto("https://example.com", wait_until="domcontentloaded", timeout=15000)
            time.sleep(1)
            assert len(ctx.pages) == 2, f"User tab was wrongly closed: {[pg.url for pg in ctx.pages]}"

            urls = [pg.url for pg in ctx.pages]
            ctx.close()
            print(f"SANDBOX_PASS: final_pages=2 urls={urls}")


if __name__ == "__main__":
    test_extension_kills_koddo_popups_and_allows_user_tabs()
