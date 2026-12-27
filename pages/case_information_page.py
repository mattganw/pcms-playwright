import logging
from .base_page import BasePage
from playwright.sync_api import Locator, expect, TimeoutError as PlaywrightTimeoutError

class ADANotAssignedError(Exception):
    pass

class ADAAlreadyPrimaryError(Exception):
    pass

logger = logging.getLogger(__name__)

class CaseInformationPage(BasePage):

    def __init__(self, page, defendant_id: int = 20593190):
        super().__init__(page)
        self.defendant_id = defendant_id
        self.path = f"/Defendant/{defendant_id}/General/Edit/{defendant_id}"

        # LOCATORS:

        # Current Jurisdiction
        self.current_jurisdiction_drp = page.locator("xpath=//div[@id='s2id_CurrentCourtID']")
        # Initial Jurisdiction
        self.initial_jurisdiction_drp = page.locator("xpath=//div[@id='s2id_InitialCourtID']")
        # Defendant's Current Status
        self.defendant_current_status_drp = page.locator("xpath=//div[@id='s2id_DefendantStatusID']")
        # Bureau
        self.bureau_drp: Locator = page.locator("xpath=//div[@id='s2id_BureauID']")
        # Case Type
        self.add_case_type_btn: Locator = page.locator(
            "xpath=//a[contains(@href, 'prefix=DefendantCaseTypes')]"
        )
        self.case_types: Locator = page.locator("xpath=//div[contains(@id, 's2id_DefendantCaseTypes')]")
        # Investigator
        self.add_investigator_btn: Locator = page.locator(
            "xpath=//a[contains(@href, 'prefix=DefendantInvestigators')]"
        )
        self.investigators: Locator = page.locator(
            "xpath=//div[contains(@id, 's2id_DefendantInvestigators')]"
        )
        # ADA's
        self.assigned_adas: Locator = page.locator("xpath=//div[contains(@id, 's2id_DefendantADAs')]")
        self.primary_ada: Locator = self.assigned_adas.first
        self.add_ada_btn: Locator = page.locator("xpath=//a[contains(@href, 'prefix=DefendantADAs')]")
        # Confirmation popup
        self.confirmation_popup: Locator = page.locator("xpath=//div[@class='notyfy_message']")
        # Save button
        self.save_btn: Locator = page.locator("xpath=//button[@id='save']")

    def get_case_types(self) -> list[str]:
        """Returns the list of case_types currently recorded on the case as text """
        return [text.strip() for text in self.case_types.all_inner_texts()] 

    def get_investigators(self) -> list[str]:
        """ Returns the list of investigators currently assigned to the case as text """
        return [text.strip() for text in self.investigators.all_inner_texts()] 

    def get_assigned_adas(self) -> list[str]:
        """ Returns the list of ADA's currently assigned to the case as text """
        return [text.strip() for text in self.assigned_adas.all_inner_texts()]

    def add_case_type(self, case_types: list[str]) -> list[str]:
        """Adds one or more case types to the case"""
        logger.info(f"Attempting to add case_types {case_types} to defendant_id={self.defendant_id}")

        added_case_types: list[str] = []
        curr_case_types: set[str] = set(self.get_case_types())

        if not case_types:
            raise ValueError("At least one case type must be entered.")

        for case_type in case_types:
            # If case_type already exists, continue
            if case_type.strip() in curr_case_types:
                logger.warning(f"{case_type} already exists as a case type.")
                continue

            before_count = self.case_types.count()
            self.add_case_type_btn.click()
            expect(self.case_types).to_have_count(before_count + 1)
            
            try:
                self.fill_dropdown(dropdown=self.case_types.last, value=case_type)
                added_case_types.append(case_type)
                curr_case_types.add(case_type)

            except Exception as e:
                logger.error(f"Could not add case type {case_type}: {e}")
                continue

        if not added_case_types:
            logger.info(f"No case types were added to defendant_id={self.defendant_id}")
        else:
            logger.info(f"Added {added_case_types} to defendant_id={self.defendant_id}")

        return added_case_types

    def remove_case_type(self, case_types: list[str]) -> list[str]:
        """ Removes one or more case types """
        logger.info(f"Attempting to removing case types {case_types} from defendant_id={self.defendant_id}")
        
        removed_case_types: list[str] = []
        curr_case_types: list[str] = self.get_case_types()

        if not case_types:
            raise ValueError("At least one case type must be entered.")

        for case_type in case_types:
            # If case type does not exist to remove, continue
            if case_type.strip() not in curr_case_types:
                logger.warning(f"{case_type} does not exist as a case type. Cannot remove.")
                continue

            # Cannot remove if there is only one case type on the case
            count = self.case_types.count()
            if count <= 1:
                logger.error(f"Unable to remove {case_type} because there is only one remaining case type.")
                continue

            for i in range(count):
                dropdown = self.case_types.nth(i)
                if dropdown.inner_text().strip() == case_type:
                    row_div = dropdown.locator("xpath=../../..")
                    remove_button = row_div.locator(".editorrow_btns a").first
                    remove_button.click()
                    try:
                        expect(self.case_types).to_have_count(count - 1)
                        removed_case_types.append(case_type)
                        logger.info(f"Removing case type {case_type}")
                    except PlaywrightTimeoutError as e:
                        logger.warning(
                            f"Failed to remove case type {case_type} for {self.defendant_id}: {e}"
                        )
                    break

        if not removed_case_types:
            logger.info(f"No case types were removed from defendant_id={self.defendant_id}")
        else:
            logger.info(f"Removed case_types {removed_case_types} from defendant_id={self.defendant_id}")

        return removed_case_types

    def add_investigators(self, investigator_names: list[str]) -> list[str]:
        logger.info(f"Adding investigators {investigator_names} to defendant_id={self.defendant_id}")

        added_investigators: list[str] = []
        curr_investigators: list[str] = {name.lower() for name in self.get_investigators()} # normalize to lowercase

        if not investigator_names:
            raise ValueError("At least one investigator_name must be entered.")

        for investigator in investigator_names:
            if investigator.lower() in curr_investigators:
                logger.info(f"{investigator} is already assigned to defendant_id={self.defendant_id}")

            before_count = self.investigators.count()
            self.add_investigator_btn.click()
            expect(self.investigators).to_have_count(before_count + 1)

            try:
                self.fill_dropdown(self.investigators.last, value=investigator)
                added_investigators.append(investigator)
                curr_investigators.add(investigator)
            except Exception as e:
                logger.error(f"Error adding investigator {investigator} to defendant_id={self.defendant_id}: {e}")
                continue

        if not added_investigators:
            logger.info(f"No investigators were added to defendant_id={self.defendant_id}")
        else:
            logger.info(f"Added investigators {added_investigators} to defendant_id={self.defendant_id}")

        return added_investigators

    def add_adas(self, ada_names: list[str]) -> list[str]:

        logger.info(f"Adding ADA's {ada_names} to defendant_id={self.defendant_id}")

        added_adas: list[str] = []
        curr_adas = {name.lower() for name in self.get_assigned_adas()}

        if not ada_names:
            raise ValueError("At least one ADA name must be entered.")

        for ada in ada_names:
            # Check if ADA is already assigned
            if ada.lower() in curr_adas:
                logger.warning(f"{ada} is already assigned. Continuing.")
                continue

            before_count = self.assigned_adas.count()
            self.add_ada_btn.click()
            expect(self.assigned_adas).to_have_count(before_count + 1)

            try:
                self.fill_dropdown(self.assigned_adas.last, ada)
                added_adas.append(ada)
                curr_adas.add(ada)
            except Exception as e:
                logger.error(f"Error adding ADA {ada} to defendant_id={self.defendant_id}: {e}")
                continue

        if not added_adas:
            logger.info(f"No ADA's were added to defendant_id={self.defendant_id}")
        else:
            logger.info(f"Added {added_adas} as ADA's to defendant_id={self.defendant_id}")

        return added_adas

    def reassign_primary_ada(self, ada_name: str) -> None:
        """ Changes the currently assigned primary (first) ADA """
        logger.info(f"Attempting to assign {ada_name} as the primary ADA for defendant_id={self.defendant_id}")
        count = self.assigned_adas.count()
        if count == 0:
            raise ADANotAssignedError(
                f"No ADAs found on defendant_id={self.defendant_id}. Cannot reassign primary ADA."
            )

        primary_ada = self.primary_ada.inner_text().strip()
        if primary_ada.lower() == ada_name.lower():
            raise ValueError(f"Cannot assign {ada_name} as the primary ADA: user is already the primary ADA")

        self.fill_dropdown(dropdown=self.primary_ada, value=ada_name)
        logger.info(f"Primary ADA reassigned to {ada_name} for defendant_id{self.defendant_id}")

    def make_ada_primary(self, ada_name: str) -> None:
        """ Sets an existing assigned ADA as the primary ADA """
        logger.info(f"Attempting to make {ada_name} the primary ADA for {self.defendant_id}")
        count = self.assigned_adas.count()
        if count == 0:
            raise ADANotAssignedError(
                f"Cannot set {ada_name} as the primary ADA. No ADAs are currently assigned to defendant_id={self.defendant_id}"
            )

        ada_texts = [name.lower() for name in self.get_assigned_adas()]
        primary_ada = self.primary_ada.inner_text().strip().lower()

        # Check if the ada_name is an assigned ADA of the case
        if ada_name.lower() not in ada_texts:
            raise ADANotAssignedError(
                f"Cannot make {ada_name} a primary ADA: {ada_name} is not one of the assigned ADA's"
            )

        # Check if ada_name is already the primary ADA
        if ada_name.lower() == primary_ada:
            raise ADAAlreadyPrimaryError(
                f"Cannot make {ada_name} a primary ADA: {ada_name} is already the primary ADA"
            )

        # Make ada_name the primary ADA
        for i in range(count):
            ada_locator = self.assigned_adas.nth(i)
            if ada_locator.inner_text().lower() == ada_name.lower():
                row_div = ada_locator.locator("xpath=../../..")
                make_primary_btn = row_div.locator(
                    "xpath=.//div[@class='hdr_btns']//a[@class='isprimary_lnk']"
                ).first
                make_primary_btn.click()
                expect(self.primary_ada).to_contain_text(ada_name, ignore_case=True)
                break

        logger.info(f"{ada_name} set as the primary ADA of {self.defendant_id}")

    def set_current_jurisdiction(self, jurisdiction: str) -> None:
        """ Sets the current jurisdiction of the defendant case. """
        self.fill_dropdown(dropdown=self.current_jurisdiction_drp, value=jurisdiction)
        logger.info(f"Current Jurisdiction set to {jurisdiction} for defendant_id={self.defendant_id}")

    def set_initial_jurisdiction(self, jurisdiction: str) -> None:
        """ Sets the initial jurisdiction of the defendant case. """
        self.fill_dropdown(dropdown=self.initial_jurisdiction_drp, value=jurisdiction)
        logger.info(f"Initial Jurisdiction set to {jurisdiction} for defendant_id={self.defendant_id}")

    def set_defendant_current_status(self, status: str) -> None:
        """ Sets Defendant's Current Status """
        self.fill_dropdown(dropdown=self.defendant_current_status_drp, value=status)
        logger.info(f"Defendant's Current Status set to {status} for defendant_id={self.defendant_id}")

    def set_bureau(self, bureau: str) -> None:
        """ Sets the bureau for the defendant case. """
        self.fill_dropdown(dropdown=self.bureau_drp, value=bureau)
        logger.info(f"Defendant's Current Status set to {bureau} for defendant_id={self.defendant_id}")

    def wait_for_confirmation_popup(self, timeout: float = 10_000) -> None:
        """ Waits for the confirmation popup to be visible on screen. """
        expect(self.confirmation_popup.first).to_be_visible(timeout=timeout)

    def save(self) -> None:
        """ Clicks save and waits for the confirmation popup. """
        self.save_btn.click()
        self.wait_for_confirmation_popup()
        logger.info(f"Successfully saved defendant_id={self.defendant_id}")


        
    