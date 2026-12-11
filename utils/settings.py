import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
Role = Literal["admin", "teacher", "student"]


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class Settings:
    url: str = os.getenv("MOODLE_URL", "https://sandbox.moodledemo.net").rstrip("/")
    admin_token: str = field(default=os.getenv("MOODLE_ADMIN_TOKEN", ""), repr=False)
    admin_service: str = os.getenv("MOODLE_ADMIN_SERVICE", "edubridge_qa")
    student_service: str = os.getenv("MOODLE_STUDENT_SERVICE", "moodle_mobile_app")
    category: int = int(os.getenv("MOODLE_CATEGORY_ID", "1"))
    teacher_role: int = int(os.getenv("MOODLE_TEACHER_ROLE_ID", "3"))
    student_role: int = int(os.getenv("MOODLE_STUDENT_ROLE_ID", "5"))

    def credentials(self, role: Role) -> Credentials:
        prefix = f"MOODLE_{role.upper()}"
        return Credentials(
            os.getenv(f"{prefix}_USERNAME", role), os.getenv(f"{prefix}_PASSWORD", "")
        )
