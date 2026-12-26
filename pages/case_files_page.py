from urllib.parse import urljoin
from playwright.sync_api import FrameLocator, Page, TimeoutError as PlaywrightTimeoutError

from .base_page import BasePage
import logging

logger = logging.getLogger(__name__)

class CaseFilesPage(BasePage):

    IFRAME_SELECTOR = "#documentManagerIframe"
    TABLE_SELECTOR = "table.media-library.table"
    MANAGER_BASE_URL = "https://manager.prod.dems.nypti.org"

    def __init__(self, page: Page, defendant_id: int = 20593190):
        super().__init__(page=page)
        self.defendant_id = defendant_id
        self.path = f"/Defendant/{defendant_id}/Attachment/Index"

    def scrape_root(self) -> None:
        frame = self.page.frame_locator(self.IFRAME_SELECTOR)
        return self._scrape_scope(scope=frame)

    def _scrape_scope(self, scope: Page | FrameLocator) -> None:
        table = scope.locator(self.TABLE_SELECTOR)
        try:
            table.wait_for(state="visible", timeout=2_500)
        except PlaywrightTimeoutError:
            return []

        rows = table.locator("tbody tr").all()
        items = []

        # Parse row and append to items
        for row in rows:
            anchor = row.locator("td.name a").first
            name = anchor.inner_text().strip() if anchor.count() else None
            href = anchor.get_attribute("href") if anchor.count() else None

            icon = row.locator("td.name a i").first
            icon_class = icon.get_attribute("class") or "" if icon.count() else ""
            is_folder = "folder" in icon_class
            is_file = "file" in icon_class

            def _opt_text(selector: str) -> str | None:
                loc = row.locator(selector).first
                if loc.count() == 0:
                    return None
                val = loc.inner_text().strip()
                return val or None

            row_data = {
                "name": name,
                "href": href,
                "is_folder": is_folder,
                "is_file": is_file,
                "disclosed": _opt_text("td.shareState a"),
                "date_uploaded": _opt_text("td.created span time"),
                "online_status": _opt_text("td.onlineStatusForHumans span"),
                "file_type": _opt_text("td.viewerType span"),
                "file_size": _opt_text("td.lengthForHumans span"),
                "children": [] if is_folder else None
            }
            items.append(row_data)

        # Recurse into subfolders and attach returned children to the item node
        for item in items:
            if item["is_folder"] and item["href"]:
                folder_url = urljoin(self.MANAGER_BASE_URL, item["href"])
                sub_page = self.page.context.new_page()
                try:
                    sub_page.goto(folder_url, wait_until="domcontentloaded")
                    if sub_page.locator(self.IFRAME_SELECTOR).count() > 0:
                        target = sub_page.frame_locator(self.IFRAME_SELECTOR)
                    else:
                        target = sub_page
                    item["children"] = self._scrape_scope(scope=target)
                finally:
                    sub_page.close()

        return items

    def print_tree(self, tree: dict, prefix: str ="") -> str:
        """Prints an ASCII tree of folders and files."""

        # Determine total items to handle the "└──" final branch properly
        total = len(tree)
        for index, item in enumerate(tree):

            is_last = index == total - 1
            # Branch characters
            branch = "└── " if is_last else "├── "
            child_prefix = "    " if is_last else "│   "
            name = item.get("name") or "<unknown>"
            # Print folder or file
            if item.get("is_folder"):
                print(f"{prefix}{branch}{name}/")
                children = item.get("children") or []
                # Recurse into children, extending prefix depending on last item
                self.print_tree(children, prefix + child_prefix)
            else:
                print(f"{prefix}{branch}{name}")
        