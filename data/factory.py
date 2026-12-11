import logging
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import uuid4

from api.models import COURSE_DELETION, COURSES, ENROLLED, RECORDS, USERS, VOID, Record
from api.moodle import Moodle, Scalar
from utils.settings import Credentials, Settings


@dataclass(frozen=True)
class Account:
    id: int
    credentials: Credentials
    fullname: str


@dataclass
class Factory:
    api: Moodle
    settings: Settings
    run: str
    cleanup: list[Callable[[], None]] = field(default_factory=list)

    def unique(self, label: str) -> str:
        return f"edu-{self.run}-{label}-{uuid4().hex[:8]}"

    def course_fields(
        self, fullname: str = "", shortname: str = ""
    ) -> dict[str, Scalar]:
        key = shortname or self.unique("course")
        return {
            "courses[0][fullname]": fullname or key,
            "courses[0][shortname]": key,
            "courses[0][categoryid]": self.settings.category,
            "courses[0][summary]": "Software Testing QA fixture",
            "courses[0][enablecompletion]": 1,
        }

    def course(self, fullname: str = "", shortname: str = "") -> Record:
        (result,) = self.api.call(
            "core_course_create_courses",
            RECORDS,
            self.course_fields(fullname, shortname),
        )
        self.cleanup.append(lambda: self.delete_course(result.id))
        return result

    def user_fields(
        self, password: str | None = None
    ) -> tuple[dict[str, Scalar], Credentials, str]:
        name = self.unique("learner")
        creds = Credentials(
            name, password if password is not None else f"Qx2!{secrets.token_hex(12)}"
        )
        return (
            {
                "users[0][username]": name,
                "users[0][firstname]": "Learner",
                "users[0][lastname]": name,
                "users[0][email]": f"{name}@example.invalid",
                "users[0][password]": creds.password,
                "users[0][auth]": "manual",
            },
            creds,
            f"Learner {name}",
        )

    def user(self, password: str | None = None) -> Account:
        fields, creds, fullname = self.user_fields(password)
        (result,) = self.api.call("core_user_create_users", USERS, fields)
        self.cleanup.append(lambda: self.delete_user(result.id, creds.username))
        return Account(result.id, creds, fullname)

    def enrol(self, course: int, user: int, role: int, remove: bool = False) -> None:
        action = "unenrol" if remove else "enrol"
        fields = {
            "enrolments[0][courseid]": course,
            "enrolments[0][userid]": user,
        }
        if not remove:
            fields["enrolments[0][roleid]"] = role
        self.api.call(f"enrol_manual_{action}_users", VOID, fields)

    def delete_course(self, course: int) -> None:
        deletion = self.api.call(
            "core_course_delete_courses", COURSE_DELETION, {"courseids[0]": course}
        )
        assert deletion is None or not deletion.warnings, deletion
        assert not self.api.call(
            "core_course_get_courses_by_field",
            COURSES,
            {"field": "id", "value": course},
        ).courses
        logging.info("Verified course %s removed", course)

    def delete_user(self, user: int, username: str) -> None:
        self.api.call("core_user_delete_users", VOID, {"userids[0]": user})
        assert not self.api.call(
            "core_user_get_users_by_field",
            USERS,
            {"field": "username", "values[0]": username},
        )
        logging.info("Verified user %s removed", user)

    def enrolled(self, course: int) -> dict[int, set[int]]:
        users = self.api.call(
            "core_enrol_get_enrolled_users", ENROLLED, {"courseid": course}
        )
        return {user.id: {role.roleid for role in user.roles} for user in users}

    def close(self) -> None:
        errors: list[Exception] = []
        while self.cleanup:
            try:
                self.cleanup.pop()()
            except Exception as error:
                errors.append(error)
        if errors:
            raise ExceptionGroup("Cleanup could not be verified", errors)
