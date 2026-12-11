import os
import re
from collections.abc import Callable

import pytest
from playwright.sync_api import Page, expect

from components.moodle import UserMenu
from pages.login import Login
from utils.settings import Credentials, Role, Settings

pytestmark = pytest.mark.ui


@pytest.mark.smoke
@pytest.mark.parametrize("role", ["admin", "teacher", "student"])
def test_login(page: Page, settings: Settings, role: Role) -> None:
    credentials = settings.credentials(role)
    if not credentials.password:
        pytest.skip(f"Missing Moodle credentials for {role}")
    login = Login(page, settings.url)
    login.open()
    login.submit(credentials)
    login.expect_dashboard()
    UserMenu(page).profile()
    defaults = {
        "admin": "Admin User",
        "teacher": "Terri Teacher",
        "student": "Sam Student",
    }
    display_name = os.getenv(f"MOODLE_{role.upper()}_DISPLAY_NAME", defaults[role])
    expect(page.get_by_role("heading", name=display_name, exact=True)).to_be_visible()


@pytest.mark.negative
@pytest.mark.parametrize(
    "case", ["wrong_password", "unknown_user", "empty_username", "empty_password"]
)
def test_login_rejected(page: Page, settings: Settings, case: str) -> None:
    credentials = settings.credentials("student")
    login = Login(page, settings.url)
    login.open()
    submitted = {
        "wrong_password": Credentials(
            credentials.username, "incorrect-password-for-qa"
        ),
        "unknown_user": Credentials(
            "edu-no-such-user-493cf12", "incorrect-password-for-qa"
        ),
        "empty_username": Credentials("", "incorrect-password-for-qa"),
        "empty_password": Credentials(credentials.username, ""),
    }[case]
    login.submit(submitted)
    default_message = "Invalid login, please try again"
    if settings.url == "https://sandbox.moodledemo.net":
        default_message = (
            "Unable to log in Your login info may be incorrect. Please try again."
        )
    expected = os.getenv("MOODLE_INVALID_LOGIN_TEXT") or default_message
    alert = page.get_by_role("main").get_by_role("alert").filter(has_text=expected)
    expect(alert).to_have_text(expected)


@pytest.mark.smoke
def test_logout(page: Page, settings: Settings) -> None:
    credentials = settings.credentials("student")
    if not credentials.password:
        pytest.skip("Missing Moodle student credentials")
    login = Login(page, settings.url)
    login.open()
    login.submit(credentials)
    login.expect_dashboard()
    UserMenu(page).logout()
    page.goto(f"{settings.url}/my/", wait_until="domcontentloaded")
    expect(page).to_have_url(re.compile(r"/login/index\.php"))


@pytest.mark.negative
@pytest.mark.parametrize("path", ["/course/edit.php?category=1", "/admin/search.php"])
def test_student_access_denied(
    role_page: Callable[[Role], Page], settings: Settings, path: str
) -> None:
    page = role_page("student")
    page.goto(settings.url + path)
    expect(page.get_by_role("main")).to_contain_text(
        re.compile("permission|access denied|administrators only", re.I)
    )
