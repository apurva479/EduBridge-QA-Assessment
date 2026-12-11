import json
import os
from collections.abc import Iterator
from pathlib import Path

import allure
import pytest
from fastapi.testclient import TestClient

from ai.service import create_app


@pytest.fixture(scope="session")
def assistant() -> Iterator[TestClient]:
    with TestClient(create_app(os.getenv("AI_MODE", "mock"))) as client:
        yield client


@pytest.fixture(scope="session")
def metrics(pytestconfig: pytest.Config) -> Iterator[dict[str, list[bool]]]:
    results: dict[str, list[bool]] = {}
    yield results
    lines = [
        "# AI evaluation",
        "",
        "| Category | Passed | Checked | Rate |",
        "| --- | ---: | ---: | ---: |",
    ]
    for key, values in sorted(results.items()):
        lines.append(
            f"| {key} | {sum(values)} | {len(values)} | {sum(values) / len(values):.0%} |"
        )
    path = Path(os.getenv("EDU_REPORT_DIR", "reports"))
    path.mkdir(parents=True, exist_ok=True)
    worker = getattr(pytestconfig, "workerinput", {}).get("workerid", "main")
    report = "\n".join(lines) + "\n"
    suffix = "" if worker == "main" else f"-{worker}"
    (path / f"ai-evaluation{suffix}.md").write_text(report, encoding="utf-8")
    (path / f"ai-metrics{suffix}.json").write_text(
        json.dumps(results), encoding="utf-8"
    )


@pytest.fixture
def check(metrics: dict[str, list[bool]]) -> Iterator[dict[str, list[bool]]]:
    before = {key: len(values) for key, values in metrics.items()}
    yield metrics
    current = {
        key: values[before.get(key, 0) :]
        for key, values in metrics.items()
        if len(values) > before.get(key, 0)
    }
    allure.attach(json.dumps(current), "AI checks", allure.attachment_type.JSON)
