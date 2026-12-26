import logging
import time
from playwright.sync_api import Playwright, sync_playwright

from config.settings import settings
from pages.login_page import LoginPage

logger = logging.getLogger(__name__)


def run(playwright: Playwright, headless: bool | None = None) -> None:
    is_headless = settings.headless if headless is None else headless
    logger.info(f"Running remove_warrant_tags.py (headless={is_headless})")

    browser = playwright.chromium.launch(headless=is_headless)
    context = browser.new_context(base_url=str(settings.base_url))
    page = context.new_page()
    try:
        login_page = LoginPage(page)
        login_page.open().login(
            email=settings.email_address.get_secret_value(),
            password=settings.password.get_secret_value(),
        )
        time.sleep(5)
    finally:
        context.close()
        browser.close()

if __name__ == "__main__":
    run()