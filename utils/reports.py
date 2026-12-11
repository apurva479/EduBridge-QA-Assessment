"""Merge pytest JUnit XML and write a portable HTML index of shard results."""

import argparse
import html
from pathlib import Path
from xml.etree import ElementTree as ET


def merge(root: Path) -> None:
    suites = ET.Element("testsuites")
    for report in sorted(root.rglob("junit.xml")):
        document = ET.parse(report).getroot()
        for suite in [document] if document.tag == "testsuite" else list(document):
            suite.set("name", str(report.parent.relative_to(root)))
            suites.append(suite)
    ET.ElementTree(suites).write(
        root / "merged.xml", encoding="utf-8", xml_declaration=True
    )
    rows = []
    for suite in suites:
        for case in suite.findall("testcase"):
            outcome = next(
                (
                    name
                    for name in ("failure", "error", "skipped")
                    if case.find(name) is not None
                ),
                "passed",
            )
            rows.append(
                f"<tr><td>{html.escape(suite.attrib['name'])}</td>"
                f"<td>{html.escape(case.attrib['name'])}</td><td>{outcome}</td></tr>"
            )
    supplemental = ("login-evidence/README.md", "quality/results.txt")
    supplemental_links = [
        root / item for item in supplemental if (root / item).is_file()
    ]
    supplemental_links.extend(sorted(root.rglob("newman.xml")))
    html_reports = [p for p in sorted(root.rglob("index.html")) if p.parent != root]
    html_reports.extend(sorted(root.rglob("ai-evaluation.md")))
    links = "\n".join(
        f'<li><a href="{html.escape(str(p.relative_to(root)), quote=True)}">{html.escape(str(p.relative_to(root)))}</a></li>'
        for p in dict.fromkeys([*html_reports, *supplemental_links])
    )
    (root / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>EduBridge results</title>'
        "<style>body{font:16px system-ui;margin:2rem}td,th{padding:.4rem;border-bottom:1px solid #ccc}</style>"
        f"<h1>EduBridge merged results</h1><ul>{links}</ul><table><thead><tr>"
        "<th>Suite</th><th>Test</th><th>Outcome</th></tr></thead>"
        f'<tbody>{"".join(rows)}</tbody></table>',
        encoding="utf-8",
    )


if __name__ == "__main__":
    arguments = argparse.ArgumentParser()
    arguments.add_argument("directory", type=Path)
    merge(arguments.parse_args().directory)
