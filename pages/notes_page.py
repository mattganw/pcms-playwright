from .base_page import BasePage
import logging
from playwright.sync_api import Locator, expect, TimeoutError as PlaywrightTimeoutError

logger = logging.getLogger(__name__)

class NotesPage(BasePage):

    def __init__(self, page, defendant_id: int = 20593190):
        super().__init__(page)
        self.defendant_id = defendant_id
        self.path = f"/Defendant/{defendant_id}/Note/Edit"

        self.note_type_drp : Locator = page.locator("xpath=//div[@id='s2id_NoteTypeID']")
        self.on_behalf_of_drp : Locator = page.locator("xpath=//div[@id='s2id_OnBehalfOfEmployeeID']")
        self.note_title_input : Locator = page.locator("xpath=//input[@id='Title']")
        self.note_body_input: Locator = page.frame_locator("iframe.wysihtml5-sandbox").locator("body")
        self.save_btn : Locator = page.locator("xpath=//button[@class='btn btn-icon btn-primary glyphicons circle_ok']") 

    def add_note(self, note_title: str, note_body: str, note_type: str, on_behalf_of: str | None = None) -> None:
        """ Adds a note to the defendant case """
        try:
            self.fill_dropdown(dropdown=self.note_type_drp, value=note_type)
            self.fill_dropdown(dropdown=self.on_behalf_of_drp, value=on_behalf_of) if on_behalf_of else None
            self.note_title_input.type(text=note_title)
            self.note_body_input.click()
            self.note_body_input.fill(value=note_body)

            # TODO:
            # Save

            logger.info(f"Successfully added note to defendant_id={self.defendant_id}")
        except Exception as e:
            logger.error(f"Error adding note to defendant_id={self.defendant_id}: {e}")
            raise