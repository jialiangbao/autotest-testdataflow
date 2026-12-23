from __future__ import annotations

from urllib.parse import urljoin

import allure
from playwright.sync_api import Error as PlaywrightError, Page, expect

from src.utils.config_util import ConfigUtil


def fill_password(page: Page, password: str):
    try:
        page.locator('input[name="password"]').fill(password)
    except PlaywrightError:
        raise RuntimeError("Unable to fill the login password field") from None


class TestDataFlowLoginPage:
    def __init__(self, page: Page, config: ConfigUtil | None = None):
        self.page = page
        self.config = config or ConfigUtil()
        self.base_url = self.config.get_value("product", "url").rstrip("/") + "/"

    @allure.step("打开 TestDataFlow 登录页")
    def open(self):
        self.page.goto(urljoin(self.base_url, "login"), wait_until="domcontentloaded")
        expect(self.page.locator("#login-form")).to_be_visible(timeout=30000)
        self.page.wait_for_function("typeof window.TDF?.t === 'function'")
        return self

    @allure.step("登录 TestDataFlow：{username}")
    def login(self, username: str | None = None, password: str | None = None):
        username = username or self.config.get_value("user", "user")
        password = password or self.config.get_value("user", "pwd")
        self.page.locator('input[name="username"]').fill(username)
        fill_password(self.page, password)
        self.page.locator("#login-form button[type='submit']").click()
        self.page.wait_for_url(f"{self.base_url}", timeout=30000)
        expect(self.page.locator(".sidebar")).to_be_visible(timeout=30000)
        return self

    @allure.step("登录 TestDataFlow 工作区")
    def open_workspace(self):
        self.open()
        return self.login()
