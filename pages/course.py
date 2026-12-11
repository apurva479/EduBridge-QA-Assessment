import re
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import Page, expect

from components.moodle import ActivityChooser, Editor, choose, dismiss_tour


def url_id(url: str) -> int:
    return int(parse_qs(urlparse(url).query)["id"][0])


class CoursePage:
    def __init__(self, page: Page, base: str):
        self.page, self.base = page, base

    def open(self, course: int) -> None:
        self.page.goto(f"{self.base}/course/view.php?id={course}")
        dismiss_tour(self.page)

    def editing(self) -> None:
        toggle = self.page.get_by_role("switch", name="Edit mode").or_(
            self.page.get_by_role("checkbox", name="Edit mode")
        )
        toggle.check()
        expect(self.page.locator("body")).to_have_class(re.compile(r"\bediting\b"))

    def add_activity(self, name: str) -> None:
        self.editing()
        ActivityChooser(self.page).add(name)

    def save_activity(self) -> int:
        self.page.get_by_role("button", name="Save and display").click()
        expect(self.page).to_have_url(re.compile(r"/mod/\w+/view\.php\?id=\d+"))
        return url_id(self.page.url)

    def assignment(
        self, title: str, validate: bool = False, manual_completion: bool = False
    ) -> int:
        self.add_activity("Assignment")
        name = self.page.get_by_role("textbox", name="Assignment name")
        if validate:
            self.page.get_by_role("button", name="Save and display").click()
            expect(self.page.locator("#id_error_name")).to_have_text("Required")
        name.fill(title)
        due = date.today() + timedelta(days=7)
        # Moodle repeats Day/Month/Year accessible names across its date widgets.
        for part, value in (("day", due.day), ("month", due.month), ("year", due.year)):
            self.page.locator(f'select[name="duedate[{part}]"]').select_option(
                str(value)
            )
        section = self.page.get_by_role("button", name="Submission types", exact=True)
        online = self.page.locator("#id_assignsubmission_onlinetext_enabled")
        files = self.page.locator("#id_assignsubmission_file_enabled")
        for control, enabled in ((online, True), (files, False)):
            if control.is_checked() != enabled:
                if not control.is_visible():
                    section.click()
                expect(control).to_be_visible()
                control.press("Space")
            expect(control).to_be_checked(checked=enabled)
        if manual_completion:
            choose(self.page, "Completion conditions").click()
            self.page.get_by_role(
                "radio", name=re.compile("manually mark|Students must mark", re.I)
            ).check()
        return self.save_activity()

    def enrol(self, fullname: str) -> None:
        choose(self.page, "Participants").click()
        self.page.wait_for_function(
            "() => window.requirejs?.defined('enrol_manual/quickenrolment') === true"
        )
        self.page.get_by_role("button", name="Enrol users", exact=True).first.click()
        dialog = self.page.get_by_role("dialog")
        dialog.get_by_role("combobox", name=re.compile("Search|Select users")).fill(
            fullname
        )
        candidate = dialog.get_by_role("option", name=re.compile(re.escape(fullname)))
        candidate.click()
        selected = dialog.locator('select[id="id_userlist"] option:checked')
        expect(selected).to_have_count(1)
        dialog.get_by_label("Assign role").select_option(label="Student")
        dialog.get_by_role("button", name="Enrol users", exact=True).click()
        expect(dialog).to_be_hidden()
        row = self.page.get_by_role("row").filter(has_text=fullname)
        expect(row.get_by_role("cell", name=re.compile(r"Student"))).to_be_visible()

    def announcement(self, subject: str, message: str) -> str:
        self.page.get_by_role("main").get_by_role(
            "link", name=re.compile(r"^Announcements(?:\s|$)")
        ).click()
        self.page.wait_for_function(
            "() => window.requirejs?.defined('theme_boost/loader') === true"
        )
        choose(self.page, "Add discussion topic").click()
        self.page.get_by_role("textbox", name="Subject").fill(subject)
        Editor(self.page).fill("message", message)
        self.page.get_by_role("button", name="Post to forum").click()
        expect(choose(self.page, subject)).to_be_visible()
        choose(self.page, subject).click()
        return self.page.url

    def quiz(self, title: str, marks: tuple[int, int] = (1, 1)) -> int:
        self.add_activity("Quiz")
        self.page.get_by_role("textbox", name="Name", exact=True).fill(title)
        quiz = self.save_activity()
        self.page.goto(f"{self.base}/mod/quiz/edit.php?cmid={quiz}")
        self.add_question(
            "True/False",
            "Regression",
            "Regression tests check existing behavior.",
            marks[0],
        )
        self.add_question(
            "Multiple choice",
            "Boundary",
            "Which value sits on the lower boundary?",
            marks[1],
        )
        return quiz

    def add_question(self, kind: str, title: str, prompt: str, mark: int) -> None:
        self.page.wait_for_function(
            "() => window.requirejs?.defined('theme_boost/loader') === true"
        )
        self.page.wait_for_function(
            "() => Boolean(window.M?.mod_quiz?.question_chooser)"
        )
        # Quiz has one Add menu per page. Use the final menu and its own action.
        menu = self.page.locator(".page-add-actions").last
        choose(menu, "Add").click()
        menu.locator('a[data-action="addquestion"]').click()
        self.page.get_by_role("radio", name=kind).check()
        self.page.get_by_role("button", name="Add", exact=True).click()
        self.page.get_by_role("textbox", name="Question name").fill(title)
        Editor(self.page).fill("questiontext", prompt)
        self.page.get_by_label("Default mark").fill(str(mark))
        if kind == "True/False":
            self.page.get_by_label("Correct answer").select_option(label="True")
        else:
            self.page.get_by_label("One or multiple answers?").select_option(
                label="One answer only"
            )
            # Choice editors repeat their accessibility labels and have indexed Moodle IDs.
            for index, answer in enumerate(("Minimum", "Middle")):
                Editor(self.page).fill(f"answer_{index}", answer)
            self.page.locator('select[name="fraction[0]"]').select_option(label="100%")
        self.page.get_by_role("button", name="Save changes", exact=True).click()
        expect(self.page.get_by_text(title, exact=True)).to_be_visible()
