"""Sandbox integration test: verifies the MV3 extension kills koddo.to popup tabs live."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

EXT_DIR = str((Path(__file__).resolve().parent.parent / "extension").resolve())


def test_extension_kills_koddo_popups() -> None:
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
            initial_pages = len(ctx.pages)
            page.mouse.click(640, 360)
            time.sleep(2)
            final_pages = len(ctx.pages)
            urls = [pg.url for pg in ctx.pages]
            ctx.close()
            print(f"SANDBOX_RESULT: initial_pages={initial_pages} final_pages={final_pages} urls={urls}")
            assert final_pages == 1, f"Expected 1 tab after popup kill, got {final_pages}: {urls}"


if __name__ == "__main__":
    test_extension_kills_koddo_popups()
