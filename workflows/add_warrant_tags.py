# workflows/add_warrant_tags.py
import logging
from playwright.sync_api import Page
import pandas as pd

from database import Database
from pages.case_information_page import CaseInformationPage

logger = logging.getLogger(__name__)

def prepare() -> pd.DataFrame:
    db = Database(server="dasql2022", database="pcmssuffolk")
    return db.query("AddWarrantTags.sql", is_file=True)

def run(page: Page, df: pd.DataFrame) -> None:
    logger.info("Running add_warrant_tags workflow")

    total = len(df)
    succeeded = 0
    failed = 0
    case_type = ["Warrant Issued"]

    logger.info(f"Found {total} records to process.")
    for _, row in df.iterrows():
        defendant_id = row['PCMSDefendantLink'].split('/')[-2].strip()

        try:
            case_info_page = CaseInformationPage(page=page, defendant_id=defendant_id)
            case_info_page.open()
            case_info_page.add_case_type(case_types=case_type)
            succeeded += 1
        except Exception as e:
            failed += 1
            logger.exception(f"Failed to add {case_type} to defendant_id={defendant_id}: {e}")

    logger.info(f"Finished running add_warrant_tags workflow | total={total} succeeded={succeeded} failed={failed}")