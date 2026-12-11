"""Run Newman with a temporary, untracked environment file."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from utils.settings import ROOT, Settings


def main() -> int:
    settings = Settings()
    admin = settings.credentials("admin")
    if not admin.password and not settings.admin_token:
        raise SystemExit("Set MOODLE_ADMIN_TOKEN or MOODLE_ADMIN_PASSWORD.")
    values = {
        "baseUrl": settings.url,
        "adminUsername": admin.username,
        "adminPassword": admin.password,
        "adminToken": settings.admin_token,
        "adminService": settings.admin_service,
        "categoryId": str(settings.category),
    }
    reports = ROOT / os.getenv("EDU_REPORT_DIR", "reports")
    reports.mkdir(parents=True, exist_ok=True)
    local = ROOT / "node_modules/.bin/newman"
    command = (
        [str(local)]
        if local.is_file() and os.name != "nt"
        else [shutil.which("npx") or "npx", "--yes", "newman@6.2.1"]
    )
    with tempfile.TemporaryDirectory(prefix="edu-newman-") as folder:
        environment = Path(folder) / "environment.json"
        environment.write_text(
            json.dumps(
                {
                    "name": "EduBridge runtime",
                    "values": [
                        {"key": key, "value": value, "enabled": True}
                        for key, value in values.items()
                    ],
                }
            ),
            encoding="utf-8",
        )
        return subprocess.run(
            [
                *command,
                "run",
                str(ROOT / "postman/moodle.postman_collection.json"),
                "-e",
                str(environment),
                "--timeout-request",
                "20000",
                "--reporters",
                "cli,junit",
                "--reporter-junit-export",
                str(reports / "newman.xml"),
            ],
            cwd=ROOT,
            check=False,
        ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
