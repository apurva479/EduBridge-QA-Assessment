import re

from playwright.sync_api import Page, expect

from components.moodle import Editor, choose

SUBMITTED = "Submitted for grading"
UNSUBMITTED = re.compile(
    r"No submissions have been made(?: yet)?|Nothing has been submitted for this assignment|^No submission$"
)


class Assignment:
    def __init__(self, page: Page, base: str):
        self.page, self.base = page, base

    def open(self, activity: int) -> None:
        self.page.goto(f"{self.base}/mod/assign/view.php?id={activity}")

    def form(self) -> None:
        choose(self.page, "Add submission").click()
        # TinyMCE initializes dynamic controls, including the word-count button,
        # before its accessibility tree is ready for a scan.
        expect(self.page.locator("textarea#id_onlinetext_editor")).to_have_attribute(
            "data-fieldtype", "editor", timeout=15_000
        )

    def save(self, text: str = "") -> None:
        if text:
            Editor(self.page).fill("onlinetext_editor", text)
        self.page.get_by_role("button", name="Save changes", exact=True).click()

    def expect_status(self, status: str | re.Pattern[str]) -> None:
        expect(self.page.get_by_role("cell", name=status, exact=True)).to_be_visible()

    def grade(self, learner: str, score: int, feedback: str) -> None:
        choose(self.page, "View all submissions").or_(
            choose(self.page, "Submissions")
        ).click()
        row = self.page.get_by_role("row", name=re.compile(re.escape(learner)))
        # Moodle 5 puts the per-student action in a Bootstrap Grade actions menu.
        self.page.wait_for_function(
            "() => window.requirejs?.defined('theme_boost/loader') === true"
        )
        grade = row.locator('a[href*="action=grader"]:visible')
        actions = choose(row, "Grade actions")
        expect(grade.or_(actions).first).to_be_visible()
        if not grade.count():
            actions.click()
        grade.click()
        self.page.get_by_role("textbox", name=re.compile("Grade out of")).or_(
            self.page.get_by_role("spinbutton", name=re.compile("Grade out of"))
        ).fill(str(score))
        Editor(self.page).fill("assignfeedbackcomments_editor", feedback)
        self.page.get_by_role("button", name="Save changes", exact=True).click()
        expect(
            self.page.get_by_text(re.compile("changes.*saved", re.I))
        ).to_be_visible()
