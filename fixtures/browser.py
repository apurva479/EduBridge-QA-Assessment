import os
from collections.abc import Callable, Iterator
from typing import cast

import pytest
from playwright.sync_api import BrowserContext, Page, StorageState

from api.models import USERS
from data.factory import Account, Factory
from pages.course import CoursePage
from pages.login import Login
from utils.settings import Credentials, Role, Settings


@pytest.fixture
def role_page(
    new_context: Callable[..., BrowserContext],
    settings: Settings,
    pytestconfig: pytest.Config,
) -> Iterator[Callable[[Role | Account], Page]]:
    states = cast(
        dict[Credentials, StorageState], getattr(pytestconfig, "_edu_states", {})
    )
    setattr(pytestconfig, "_edu_states", states)

    def open_role(role: Role | Account) -> Page:
        credentials = (
            role.credentials
            if isinstance(role, Account)
            else settings.credentials(role)
        )
        if not credentials.password:
            pytest.skip(f"Missing Moodle credentials for {credentials.username}")
        if credentials not in states:
            context = new_context()
            try:
                page = context.new_page()
                login = Login(page, settings.url)
                login.open()
                login.submit(credentials)
                login.expect_dashboard()
                states[credentials] = context.storage_state()
            finally:
                context.close()
        return new_context(storage_state=states[credentials]).new_page()

    yield open_role
    for key in tuple(states):
        if key.username.startswith("edu-"):
            del states[key]


@pytest.fixture
def teacher_course(
    factory: Factory, role_page: Callable[[Role | Account], Page], settings: Settings
) -> Callable[[], tuple[int, CoursePage]]:
    def setup() -> tuple[int, CoursePage]:
        username = settings.credentials("teacher").username
        (teacher,) = factory.api.call(
            "core_user_get_users_by_field",
            USERS,
            {"field": "username", "values[0]": username},
        )
        course = factory.course()
        factory.enrol(course.id, teacher.id, settings.teacher_role)
        view = CoursePage(role_page("teacher"), settings.url)
        view.open(course.id)
        return course.id, view

    return setup


@pytest.fixture
def classroom(
    factory: Factory, teacher_course: Callable[[], tuple[int, CoursePage]]
) -> tuple[int, CoursePage, Account]:
    course, view = teacher_course()
    return course, view, factory.user()


@pytest.fixture(scope="session")
def browser_type_launch_args(
    browser_type_launch_args: dict[str, object],
) -> dict[str, object]:
    configuration = dict(browser_type_launch_args)
    executable = os.getenv("EDU_BROWSER_EXECUTABLE")
    proxy = os.getenv("MOODLE_PROXY")
    if executable:
        configuration["executable_path"] = executable
    if proxy:
        configuration["proxy"] = {"server": proxy}
    return configuration


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, object]) -> dict[str, object]:
    options = dict(browser_context_args)
    if os.getenv("EDU_TEST_PROXY_TLS") == "1":
        options["ignore_https_errors"] = True
    return options
