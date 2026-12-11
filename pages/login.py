from playwright.sync_api import Page, expect

from utils.settings import Credentials


class Login:
    def __init__(self, page: Page, url: str):
        self.page, self.url = page, url

    def open(self) -> None:
        self.page.goto(f"{self.url}/login/index.php", wait_until="load", timeout=60000)

    def submit(self, credentials: Credentials) -> None:
        self.page.get_by_role("textbox", name="Username").fill(credentials.username)
        self.page.get_by_label("Password", exact=True).fill(credentials.password)
        self.page.get_by_role("button", name="Log in", exact=True).click()

    def expect_dashboard(self) -> None:
        expect(self.page).to_have_url(f"{self.url}/my/", timeout=15_000)
        expect(
            self.page.get_by_role("heading", name="Dashboard", exact=True)
        ).to_be_visible()
