"""Report each live result as a GitHub annotation, so failures are readable without logs."""

import os
from collections.abc import Generator
from typing import Any

import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item) -> Generator[None, Any, None]:
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not os.environ.get("GITHUB_ACTIONS"):
        return
    level = "notice" if report.passed else "error"
    detail = str(report.longrepr).strip().splitlines()[-1][:300] if report.failed else "ok"
    print(f"\n::{level} title={item.name}::{detail}")  # noqa: T201
