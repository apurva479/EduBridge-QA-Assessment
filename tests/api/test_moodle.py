import os
from collections.abc import Callable

import pytest

from api.models import ASSIGNMENTS, CONTENTS, COURSES, SITE
from api.moodle import Moodle, MoodleError
from data.factory import Factory
from pages.course import CoursePage
from utils.settings import Credentials, Settings

pytestmark = pytest.mark.api


@pytest.mark.smoke
def test_student_token(client: Moodle, settings: Settings) -> None:
    student = settings.credentials("student")
    if not student.password:
        pytest.skip("Configure MOODLE_STUDENT_PASSWORD")
    assert client.authenticate(student, settings.student_service)
    with pytest.raises(MoodleError) as error:
        client.authenticate(
            Credentials(student.username, "incorrect-password-for-qa"),
            settings.student_service,
        )
    assert error.value.code == "invalidlogin"


def test_site_info(admin: Moodle, settings: Settings) -> None:
    site = admin.call("core_webservice_get_site_info", SITE)
    assert site.username == settings.credentials("admin").username
    assert {"core_course_create_courses", "core_user_create_users"} <= {
        item.name for item in site.functions
    }


@pytest.mark.negative
def test_moodle_http_200_errors(client: Moodle, admin: Moodle) -> None:
    with pytest.raises(MoodleError) as invalid:
        Moodle(client.request, "invalid-qa-token").call(
            "core_webservice_get_site_info", SITE
        )
    assert (invalid.value.status, invalid.value.code) == (200, "invalidtoken")
    with pytest.raises(MoodleError) as restricted:
        admin.call("core_user_get_users", SITE)
    assert (restricted.value.status, restricted.value.code) == (200, "accessexception")


@pytest.mark.smoke
def test_create_and_retrieve_course(factory: Factory) -> None:
    key = factory.unique("course")
    created = factory.course(key, key)
    (course,) = factory.api.call(
        "core_course_get_courses_by_field",
        COURSES,
        {"field": "shortname", "value": key},
    ).courses
    assert course.id == created.id
    assert course.enablecompletion == 1
    assert (course.fullname, course.shortname, course.categoryid, course.summary) == (
        key,
        key,
        factory.settings.category,
        "Software Testing QA fixture",
    )


@pytest.mark.negative
def test_course_duplicate_and_boundary(factory: Factory) -> None:
    key = factory.unique("boundary")
    site = factory.api.call("core_webservice_get_site_info", SITE)
    major = site.release.split(".", 1)[0]
    maximum = int(
        os.getenv("MOODLE_COURSE_FULLNAME_MAX", "1333" if major == "5" else "254")
    )
    limit = key.ljust(maximum, "x")
    created = factory.course(limit, key)
    (at_limit,) = factory.api.call(
        "core_course_get_courses_by_field",
        COURSES,
        {"field": "id", "value": created.id},
    ).courses
    assert at_limit.fullname == limit
    with pytest.raises(MoodleError) as duplicate:
        factory.course(limit, key)
    assert duplicate.value.code == "shortnametaken"
    with pytest.raises(MoodleError) as rejected:
        factory.course(limit + "x")
    assert rejected.value.status == 200
    assert rejected.value.code in {
        "invalidparameter",
        "invaliddata",
        "dmlwriteexception",
    }


def test_create_user_and_password_policy(factory: Factory) -> None:
    from api.models import USERS

    user = factory.user()
    (result,) = factory.api.call(
        "core_user_get_users_by_field",
        USERS,
        {"field": "username", "values[0]": user.credentials.username},
    )
    assert result.id == user.id
    with pytest.raises(MoodleError) as password:
        factory.user("a")
    assert password.value.status == 200
    assert (
        password.value.code == "invalidpassword"
        or "Passwords must be at least" in password.value.code
    )


def test_enrol_and_unenrol(factory: Factory) -> None:
    course, user = factory.course(), factory.user()
    role = factory.settings.student_role
    factory.enrol(course.id, user.id, role)
    assert factory.enrolled(course.id)[user.id] == {role}
    factory.enrol(course.id, user.id, role, remove=True)
    assert user.id not in factory.enrolled(course.id)


def test_course_contents(
    factory: Factory, teacher_course: Callable[[], tuple[int, CoursePage]]
) -> None:
    course, teacher = teacher_course()
    title = factory.unique("content")
    activity = teacher.assignment(title)
    sections = factory.api.call(
        "core_course_get_contents", CONTENTS, {"courseid": course}
    )
    matches = [
        module
        for section in sections
        for module in section.modules
        if module.id == activity
    ]
    assert len(matches) == 1
    assert (matches[0].modname, matches[0].name) == ("assign", title)


def test_student_assignment_permissions(
    factory: Factory,
    client: Moodle,
    settings: Settings,
    teacher_course: Callable[[], tuple[int, CoursePage]],
) -> None:
    student = factory.user()
    enrolled, enrolled_teacher = teacher_course()
    restricted, restricted_teacher = teacher_course()
    enrolled_teacher.assignment(factory.unique("permitted"))
    restricted_teacher.assignment(factory.unique("restricted"))
    factory.enrol(enrolled, student.id, settings.student_role)
    token = client.authenticate(student.credentials, settings.student_service)
    learner = Moodle(client.request, token)
    outcomes = learner.call("mod_assign_get_assignments", ASSIGNMENTS)
    assert {item.id for item in outcomes.courses} == {enrolled}
    assert len(outcomes.courses[0].assignments) == 1


def test_factory_cleanup(factory: Factory) -> None:
    factory.course()
    factory.user()
    factory.close()
    assert not factory.cleanup
