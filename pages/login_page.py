from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect
from .base_page import BasePage

import logging

logger = logging.getLogger(__name__)

class LoginPage(BasePage):

    def __init__(self, page: Page) -> None:
        super().__init__(page=page)
        self.expected_title: str = "PCMS | Suffolk County"

        self.email_input = page.get_by_role("textbox", name="Enter email address to login")
        self.continue_btn = page.get_by_role("button", name="Continue")
        self.password_input = page.get_by_role("textbox", name="Password")
        self.sign_in_btn = page.get_by_role("button", name="Sign in")
        self.popup_continue_btn = page.locator("button.rz-button")

    def submit_email(self, email: str) -> "LoginPage":
        self.email_input.click()
        self.email_input.fill(email)
        self.continue_btn.click()
        return self

    def submit_password(self, password: str) -> "LoginPage":
        self.password_input.click()
        self.password_input.fill(password)
        self.sign_in_btn.click()
        return self

    def dismiss_optional_popup(self, timeout_ms: int = 3_000) -> bool:
        try:
            self.popup_continue_btn.wait_for(state="visible", timeout=timeout_ms)
            self.popup_continue_btn.click()
            return True
        except PlaywrightTimeoutError:
            return False

    def login(self, email: str, password: str, *, popup_timeout_ms: int = 3_000) -> None:
        logger.info("Logging in to PCMS...")
        try:
            self.submit_email(email)
            self.submit_password(password)
            expect(self.page).to_have_title(self.expected_title)
            self.dismiss_optional_popup(timeout_ms=popup_timeout_ms)
            logger.info("Successfully logged in.")
        except Exception as e:
            logger.error(f"Error logging in: {e}")

    def __repr__(self):
        raise NotImplementedError