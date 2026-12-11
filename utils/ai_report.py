"""Merge parallel AI evaluation metrics into one Markdown report."""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def merge(directory: Path) -> None:
    results: dict[str, list[bool]] = defaultdict(list)
    for artifact in sorted(directory.glob("ai-metrics*.json")):
        for category, values in json.loads(
            artifact.read_text(encoding="utf-8")
        ).items():
            results[category].extend(values)
    if not results:
        raise SystemExit("No AI measurements found")
    report = [
        "# AI evaluation",
        "",
        "| Category | Passed | Checked | Rate |",
        "| --- | ---: | ---: | ---: |",
    ]
    for category, values in sorted(results.items()):
        report.append(
            f"| {category} | {sum(values)} | {len(values)} | {sum(values) / len(values):.0%} |"
        )
    (directory / "ai-evaluation.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    merge(parser.parse_args().directory)
