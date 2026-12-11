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
    level = "notice" if report.passed else ("warning" if report.skipped else "error")
    crash = getattr(report.longrepr, "reprcrash", None)
    detail = (
        (getattr(crash, "message", "") or str(report.longrepr))[:400]
        if report.failed
        else ("expected failure" if report.skipped else "ok")
    )
    detail = detail.replace("\n", " ")
    print(f"\n::{level} title={item.name}::{detail}")  # noqa: T201
