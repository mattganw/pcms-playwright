from dataclasses import dataclass
from playwright.sync_api import Page, Locator, expect
import re


class BasePage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.path = ""

    def open(self) -> "BasePage":
        self.page.goto(self.path)
        return self

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(path={self.path})"

    def fill_dropdown(self, dropdown: Locator, value: str, timeout: float = 2_500) -> None:
        """ Fills a PCMS dropdown """
        
        # Open the dropdown if it isn't already expanded
        choice = dropdown.locator("a.select2-choice")
        if "select2-dropdown-open" not in (dropdown.get_attribute("class") or ""):
            choice.click()

        # Target the active Select2 v3 drop overlay (rendered outside the container)
        drop = self.page.locator(".select2-drop-active").last
        expect(drop).to_be_visible()

        search_input = drop.locator("input.select2-input")
        if search_input.count() > 0 and search_input.is_visible():
            search_input.fill(value)

        target = " ".join(value.split())  # trims & collapses internal whitespace
        pattern = re.compile(rf"^\s*{re.escape(target)}\s*$", re.IGNORECASE)
        option = drop.locator(".select2-result-label").filter(has_text=pattern).first
        option.click(timeout=timeout)

        # Verify the chosen label updated from "Select One"
        expect(dropdown.locator("span.select2-chosen")).to_contain_text(
            target, ignore_case=True, timeout=timeout
        )