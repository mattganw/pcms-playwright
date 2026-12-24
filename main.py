from playwright.sync_api import Playwright, sync_playwright
from config.settings import settings
from pages.login_page import LoginPage


def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False, slow_mo=1000)
    context = browser.new_context()
    page = context.new_page()

    login_page = LoginPage(page)
    login_page.open(str(settings.base_url)).login(
        email=settings.email_address.get_secret_value(),
        password=settings.password.get_secret_value(),
    )

    context.close()
    browser.close()

with sync_playwright() as playwright:
    run(playwright)