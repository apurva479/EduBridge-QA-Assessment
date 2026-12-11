import re

from playwright.sync_api import Error, Locator, Page, expect


def choose(page: Page | Locator, label: str) -> Locator:
    return (
        page.get_by_role("link", name=label, exact=True)
        .or_(page.get_by_role("button", name=label, exact=True))
        .or_(page.get_by_role("menuitem", name=label, exact=True))
    )


def dismiss_tour(page: Page) -> None:
    tour = page.locator('[data-flexitour="container"]')
    if tour.is_visible():
        tour.get_by_role("button", name=re.compile("Skip tour|End tour")).click()
        expect(tour).to_be_hidden()


class UserMenu:
    def __init__(self, page: Page):
        self.page = page

    def profile(self) -> None:
        menu = self.page.locator(".usermenu")
        profile = menu.locator('a[href*="/user/profile.php"]')
        expect(profile).to_have_attribute("href", re.compile(r"/user/profile\.php"))
        toggle = menu.locator("#user-menu-toggle")
        toggle.click()
        try:
            expect(profile).to_be_visible(timeout=5_000)
        except AssertionError:
            # Boost can render the menu without loading its JavaScript. Keep
            # the login identity check independent of that presentation layer.
            destination = profile.get_attribute("href")
            assert destination is not None
            self.page.goto(destination, wait_until="domcontentloaded")
        else:
            profile.click()
        expect(self.page).to_have_url(re.compile(r"/user/profile\.php(?:[?#]|$)"))

    def logout(self) -> None:
        # Use the server-rendered session-specific link to test logout independently
        # of the dropdown's JavaScript initialization.
        item = self.page.locator('.usermenu a[href*="/login/logout.php"]')
        expect(item).to_have_attribute("href", re.compile(r"/login/logout\.php"))
        destination = item.get_attribute("href")
        assert destination is not None
        try:
            self.page.goto(destination, wait_until="commit")
        except Error as error:
            # Chromium can abort a response that logs out without rendering a
            # document. The caller still verifies the protected URL redirects.
            if not any(
                marker in str(error)
                for marker in ("net::ERR_ABORTED", "NS_BINDING_ABORTED")
            ):
                raise RuntimeError("Moodle logout navigation failed") from None


class Editor:
    def __init__(self, page: Page):
        self.page = page

    def fill(self, field: str, text: str) -> None:
        # Moodle's Boost pages use TinyMCE. Scope to the specific form field
        # and wait for its iframe to initialize before entering any text.
        textarea = self.page.locator(f"textarea#id_{field}")
        expect(textarea).to_have_attribute("data-fieldtype", "editor", timeout=15_000)
        frame = self.page.frame_locator(f"iframe#id_{field}_ifr")
        body = frame.locator("body[contenteditable]")
        body.fill(text)
        expect(body).to_have_text(text)
        body.press("Tab")
        expect(textarea).to_have_value(re.compile(re.escape(text)))


class ActivityChooser:
    def __init__(self, page: Page):
        self.page = page

    def add(self, name: str) -> None:
        self.page.wait_for_function(
            "() => window.requirejs?.defined('theme_boost/loader') === true"
        )
        # Moodle 5 can put the chooser inside a section's Add content menu.
        chooser = self.page.locator(
            'button[data-action="open-chooser"]:not([data-beforemod]):visible'
        )
        add_content = self.page.get_by_role(
            "button", name=re.compile(r"Insert content in section", re.I)
        )
        dismiss_tour(self.page)
        expect(chooser.or_(add_content).first).to_be_visible()
        if not chooser.count():
            toggle = add_content.first
            toggle.click()
            expect(toggle).to_have_attribute("aria-expanded", "true")
        chooser.first.click()
        dialog = self.page.get_by_role("dialog", name="Add an activity or resource")
        expect(dialog).to_be_visible()
        option = dialog.get_by_role("menuitem", name=name, exact=True)
        activity_tab = dialog.get_by_role("tab", name=re.compile(r"^Activities$"))
        expect(option.or_(activity_tab).first).to_be_visible()
        if not option.is_visible() and activity_tab.is_visible():
            activity_tab.click()
        option.locator('a[data-action="add-chooser-option"]').click()
