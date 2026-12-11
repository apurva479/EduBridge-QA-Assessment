import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from playwright.sync_api import APIRequestContext, Playwright, ProxySettings

from api.models import SITE
from api.moodle import Moodle, MoodleError
from data.factory import Factory
from utils.settings import Settings


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="session")
def request_context(
    playwright: Playwright, settings: Settings
) -> Iterator[APIRequestContext]:
    proxy_url = os.getenv("MOODLE_PROXY")
    options: ProxySettings | None = {"server": proxy_url} if proxy_url else None
    context = playwright.request.new_context(base_url=settings.url, proxy=options)
    try:
        yield context
    finally:
        context.dispose()


@pytest.fixture(scope="session")
def client(request_context: APIRequestContext) -> Moodle:
    return Moodle(request_context)


@pytest.fixture(scope="session")
def admin(client: Moodle, settings: Settings) -> Moodle:
    credentials = settings.credentials("admin")
    token = settings.admin_token
    if not token and not credentials.password:
        pytest.skip(
            "Configure MOODLE_ADMIN_TOKEN or administrator credentials and the external service"
        )
    try:
        if not token:
            token = client.authenticate(credentials, settings.admin_service)
        authorized = Moodle(client.request, token)
        site = authorized.call("core_webservice_get_site_info", SITE)
    except MoodleError as error:
        pytest.fail(
            f"Admin service setup failed: {error} "
            "Use an authorized restricted service on dedicated Moodle. See README.md.",
            pytrace=False,
        )
    required = {
        "core_course_create_courses",
        "core_course_delete_courses",
        "core_course_get_courses_by_field",
        "core_course_get_contents",
        "core_user_create_users",
        "core_user_delete_users",
        "core_user_get_users_by_field",
        "core_enrol_get_enrolled_users",
        "enrol_manual_enrol_users",
        "enrol_manual_unenrol_users",
    }
    missing = required.difference(function.name for function in site.functions)
    if missing:
        pytest.fail(
            f"Admin service is missing functions: {', '.join(sorted(missing))}",
            pytrace=False,
        )
    if site.username != credentials.username:
        pytest.fail(
            "Admin service token belongs to a different Moodle user.", pytrace=False
        )
    return authorized


@pytest.fixture
def factory(
    admin: Moodle, settings: Settings, worker_id: str, testrun_uid: str
) -> Iterator[Factory]:
    run = os.getenv("EDU_RUN_ID", testrun_uid[:10])
    data = Factory(admin, settings, f"{run}-{worker_id}-{uuid4().hex[:6]}")
    try:
        yield data
    finally:
        data.close()
