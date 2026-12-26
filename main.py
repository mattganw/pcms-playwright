import argparse
import importlib
import logging
from contextlib import contextmanager

from playwright.sync_api import Page, sync_playwright

from config.settings import settings
from pages.login_page import LoginPage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(funcName)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

@contextmanager
def logged_in_page(headless: bool):
    """ Yield an authenticated Playwright page and close browser resources on exit. """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(base_url=str(settings.base_url))
        page: Page = context.new_page()
        try:
            LoginPage(page).open().login(
                email=settings.email_address.get_secret_value(),
                password=settings.password.get_secret_value(),
            )
            yield page
        finally:
            context.close()
            browser.close()

def run_workflow(workflow_name: str, headless: bool) -> None:
    """ Import and execute a workflow module using an authenticated page. """
    module = importlib.import_module(f"workflows.{workflow_name}")
    with logged_in_page(headless=headless) as page:
        module.run(page=page)

def main() -> None:
    """Parse CLI arguments and run the requested workflow."""
    parser = argparse.ArgumentParser(description="Run a workflow.")
    parser.add_argument("workflow", help="Module name under workflows/, e.g. add_warrant_tags")
    parser.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Override HEADLESS from .env (--headless or --no-headless).",
    )
    args = parser.parse_args()
    is_headless = settings.headless if args.headless is None else args.headless
    run_workflow(args.workflow, headless=is_headless)

if __name__ == "__main__":
    main()