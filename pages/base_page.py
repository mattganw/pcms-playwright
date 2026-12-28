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

    def fill_dropdown(self, dropdown: Locator, value: str, timeout: float = 5_000) -> None:
        """ Fills a PCMS dropdown """
        
        # Open the dropdown
        choice = dropdown.locator("a.select2-choice")
        choice.click()

        # Target the active Select2 v3 drop overlay (rendered outside the container)
        drop = self.page.locator(".select2-drop-active").last
        expect(drop).to_be_visible(timeout=timeout)

        search_input = drop.locator("input.select2-input")
        search_input.fill(value)

        target = " ".join(value.split())  # trims & collapses internal whitespace
        pattern = re.compile(rf"^\s*{re.escape(target)}\s*$", re.IGNORECASE)

        options = drop.locator(".select2-result-label")
        expect(options.first).to_be_visible(timeout=timeout)

        target_option = options.filter(has_text=pattern).first
        target_option.click(timeout=timeout)