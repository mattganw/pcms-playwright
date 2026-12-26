import argparse
import importlib
import logging
from pathlib import Path
from typing import Callable

from playwright.sync_api import Playwright, sync_playwright

WorkflowRunner = Callable[[Playwright, bool | None], None]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(funcName)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

def discover_workflows() -> dict[str, WorkflowRunner]:
    workflows: dict[str, WorkflowRunner] = {}
    workflow_dir = Path(__file__).parent / "workflows"

    for file in sorted(workflow_dir.glob("*.py")):
        if file.name.startswith("_"):
            continue
        module = importlib.import_module(f"workflows.{file.stem}")
        runner = getattr(module, "run", None)
        if callable(runner):
            workflows[file.stem] = runner

    return workflows

def build_parser(workflow_names: list[str]) -> argparse.ArgumentParser:
    """ Build parser to accept workflow/*.py and --headless"""
    parser = argparse.ArgumentParser(description="Playwright Automation CLI")
    parser.add_argument("workflow", choices=workflow_names)
    parser.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Override settings.headless (--headless or --no-headless).",
    )
    return parser

def main() -> None:
    workflows = discover_workflows()
    parser = build_parser(list(workflows.keys()))
    args = parser.parse_args()

    print(workflows)
    runner = workflows[args.workflow]
    with sync_playwright() as playwright:
        runner(playwright, args.headless)

if __name__ == "__main__":
    main()