import json
import os
import re
from collections.abc import Callable

import allure
import pytest
from playwright.sync_api import Page, expect

from components.moodle import choose
from data.factory import Account, Factory
from pages.assignment import SUBMITTED, UNSUBMITTED, Assignment
from pages.course import CoursePage
from utils.settings import ROOT, Role, Settings

Classroom = tuple[int, CoursePage, Account]
RolePage = Callable[[Role | Account], Page]
pytestmark = [pytest.mark.ui, pytest.mark.regression]


@pytest.fixture
def assignment(classroom: Classroom, factory: Factory) -> tuple[int, int, Account]:
    course, teacher, learner = classroom
    factory.enrol(course, learner.id, factory.settings.student_role)
    title = factory.unique("assignment")
    return course, teacher.assignment(title), learner


def test_api_course_visible(classroom: Classroom, factory: Factory) -> None:
    course, teacher, _ = classroom
    from api.models import COURSES

    (record,) = factory.api.call(
        "core_course_get_courses_by_field", COURSES, {"field": "id", "value": course}
    ).courses
    expect(teacher.page.get_by_role("heading", name=record.fullname)).to_be_visible()
    teacher.page.goto(f"{teacher.base}/course/edit.php?id={course}")
    expect(teacher.page.get_by_role("textbox", name="Course short name")).to_have_value(
        record.shortname
    )
    category = teacher.page.locator('[name="category"]')
    expect(category).to_have_value(str(record.categoryid))


def test_teacher_creates_assignment(classroom: Classroom, factory: Factory) -> None:
    _, teacher, _ = classroom
    title = factory.unique("assignment")
    teacher.assignment(title, validate=True)
    expect(teacher.page.get_by_role("heading", name=title, exact=True)).to_be_visible()
    expect(teacher.page.get_by_text("Due:", exact=False).first).to_be_visible()


def test_teacher_enrols_student(
    classroom: Classroom, role_page: RolePage, factory: Factory, settings: Settings
) -> None:
    course, teacher, learner = classroom
    from api.models import COURSES

    (record,) = factory.api.call(
        "core_course_get_courses_by_field", COURSES, {"field": "id", "value": course}
    ).courses
    teacher.enrol(learner.fullname)
    student = role_page(learner)
    student.goto(f"{settings.url}/my/courses.php")
    expect(
        student.get_by_role("link", name=record.fullname, exact=True)
    ).to_be_visible()


def test_teacher_creates_quiz(classroom: Classroom, factory: Factory) -> None:
    _, teacher, _ = classroom
    teacher.quiz(factory.unique("quiz"))
    for name in ("Regression", "Boundary"):
        expect(teacher.page.get_by_text(name, exact=True)).to_be_visible()


@pytest.mark.smoke
def test_student_submits(
    assignment: tuple[int, int, Account], role_page: RolePage, settings: Settings
) -> None:
    _, activity, learner = assignment
    submission = Assignment(role_page(learner), settings.url)
    submission.open(activity)
    submission.form()
    submission.save("Boundary value analysis tests values at the limits.")
    submission.expect_status(SUBMITTED)


@pytest.mark.negative
def test_empty_submission(
    assignment: tuple[int, int, Account], role_page: RolePage, settings: Settings
) -> None:
    _, activity, learner = assignment
    submission = Assignment(role_page(learner), settings.url)
    submission.open(activity)
    submission.expect_status(UNSUBMITTED)
    submission.form()
    submission.save()
    expect(
        submission.page.get_by_text(
            re.compile(r"nothing (?:to submit|was submitted)|required", re.I)
        ).first
    ).to_be_visible()
    submission.open(activity)
    submission.expect_status(UNSUBMITTED)


def test_quiz_partial_score(
    classroom: Classroom, role_page: RolePage, factory: Factory
) -> None:
    course, teacher, learner = classroom
    factory.enrol(course, learner.id, factory.settings.student_role)
    marks = (1, 1)
    quiz = teacher.quiz(factory.unique("quiz"), marks)
    maximum = teacher.page.get_by_role(
        "textbox", name=re.compile("Maximum grade", re.I)
    )
    expect(maximum).to_have_value(re.compile(r"^\d+(?:[.,]\d+)?$"))
    max_grade = float(maximum.input_value().replace(",", "."))
    expected = max_grade * marks[0] / sum(marks)
    student = role_page(learner)
    student.goto(f"{teacher.base}/mod/quiz/view.php?id={quiz}")
    choose(student, "Attempt quiz").click()
    student.get_by_role("radio", name="True", exact=True).check()
    choose(student, "Next page").click()
    student.get_by_role("radio", name=re.compile("Middle")).check()
    student.get_by_role("button", name=re.compile("Finish attempt")).click()
    student.wait_for_function(
        "() => window.requirejs?.defined('mod_quiz/submission_confirmation') === true"
    )
    choose(student, "Submit all and finish").click()
    student.get_by_role("dialog").get_by_role(
        "button", name="Submit all and finish"
    ).click()
    expect(student.get_by_role("row", name=re.compile("Grade"))).to_contain_text(
        f"{expected:.2f}"
    )


def test_completion_progress(
    classroom: Classroom, role_page: RolePage, factory: Factory
) -> None:
    course, teacher, learner = classroom
    factory.enrol(course, learner.id, factory.settings.student_role)
    activity = teacher.assignment(
        factory.unique("manual-completion"), manual_completion=True
    )
    from api.models import COURSES

    (record,) = factory.api.call(
        "core_course_get_courses_by_field", COURSES, {"field": "id", "value": course}
    ).courses
    page = role_page(learner)
    assignment_page = Assignment(page, teacher.base)
    assignment_page.open(activity)
    page.get_by_role("button", name=re.compile(r"Mark (?:.+ )?as done", re.I)).click()
    expect(
        page.get_by_role("button", name=re.compile(r"^Done$|is marked as done", re.I))
    ).to_be_visible()
    page.goto(f"{teacher.base}/my/courses.php")
    # Moodle course cards expose the title, but have no accessible enclosing card role.
    card = page.locator('[data-region="course-content"]').filter(
        has_text=record.fullname
    )
    expect(card.get_by_text(re.compile(r"100\s*%.*complete", re.I))).to_be_visible()


def test_grade_and_feedback(
    classroom: Classroom, assignment: tuple[int, int, Account], role_page: RolePage
) -> None:
    course, teacher, _ = classroom
    _, activity, learner = assignment
    student = Assignment(role_page(learner), teacher.base)
    student.open(activity)
    student.form()
    student.save("A regression test checks that existing behavior still works.")
    student.expect_status(SUBMITTED)
    grader = Assignment(teacher.page, teacher.base)
    grader.open(activity)
    feedback = "Correct, with a good explanation."
    grader.grade(learner.fullname, 85, feedback)
    student.page.goto(f"{teacher.base}/grade/report/user/index.php?id={course}")
    expect(student.page.get_by_role("cell", name=feedback)).to_be_visible()
    expect(
        student.page.get_by_role("cell", name=re.compile(r"^85(?:\.00)?$")).first
    ).to_be_visible()


def test_announcement_access(
    classroom: Classroom, factory: Factory, role_page: RolePage
) -> None:
    course, teacher, learner = classroom
    factory.enrol(course, learner.id, factory.settings.student_role)
    outsider = factory.user()
    subject = factory.unique("announcement")
    url = teacher.announcement(subject, "Review the boundary value lesson.")
    enrolled = role_page(learner)
    enrolled.goto(url)
    expect(
        enrolled.get_by_role("main").get_by_role(
            "heading", level=2, name=subject, exact=True
        )
    ).to_be_visible()
    denied = role_page(outsider)
    denied.goto(url)
    expect(denied.get_by_role("main")).to_contain_text(
        re.compile("enrol|permission|access", re.I)
    )
    expect(denied.get_by_role("heading", name=subject, exact=True)).to_have_count(0)


@pytest.mark.a11y
def test_accessibility(
    page: Page,
    classroom: Classroom,
    assignment: tuple[int, int, Account],
    role_page: RolePage,
    settings: Settings,
) -> None:
    script = ROOT / os.getenv("AXE_SCRIPT", "node_modules/axe-core/axe.min.js")
    if not script.is_file():
        pytest.skip("Install axe-core or configure AXE_SCRIPT")
    course, teacher, _ = classroom
    _, activity, learner = assignment
    page.goto(f"{settings.url}/login/index.php")
    teacher.open(course)
    submission = Assignment(role_page(learner), settings.url)
    submission.open(activity)
    submission.form()
    baseline: dict[str, list[str]] = json.loads(
        (ROOT / "data/a11y_baseline.json").read_text()
    )
    new_critical = []
    for surface, target in (
        ("login", page),
        ("course", teacher.page),
        ("submission", submission.page),
    ):
        target.add_script_tag(path=script)
        findings = target.evaluate("async () => (await axe.run()).violations")
        allure.attach(
            json.dumps(findings, indent=2), surface, allure.attachment_type.JSON
        )
        for violation in findings:
            for node in violation["nodes"]:
                fingerprint = f"{violation['id']}:{json.dumps(node['target'], separators=(',', ':'))}"
                if violation[
                    "impact"
                ] == "critical" and fingerprint not in baseline.get(surface, []):
                    new_critical.append((surface, fingerprint))
    assert not new_critical
