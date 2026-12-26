import logging
from playwright.sync_api import Page

logger = logging.getLogger(__name__)

def run(page: Page) -> None:
    logger.info("Running template_workflow workflow")