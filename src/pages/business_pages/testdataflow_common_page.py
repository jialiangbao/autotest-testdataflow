from __future__ import annotations

from urllib.parse import urljoin

import allure
from playwright.sync_api import expect

from src.pages.base_page import BasePage
from src.utils.widget_util import WidgetUtil


class TestDataFlowPage(BasePage):
    def __init__(self, page, base_url, key_element=".sidebar"):
        self.page = page
        self.base_url = base_url.rstrip("/") + "/"
        super().__init__(page, key_element)

    def open_path(self, path, key_element):
        self.page.goto(urljoin(self.base_url, path), wait_until="domcontentloaded")
        expect(self.page.locator(key_element)).to_be_visible()
        self.page.wait_for_function("typeof window.TDF?.t === 'function'")

    def dialog(self, selector):
        dialog = self.page.locator(selector)
        expect(dialog).to_be_visible()
        return dialog

    @allure.step("确认或取消当前确认弹窗：{accept}")
    def confirm(self, accept):
        dialog = self.dialog("#confirm-dialog")
        dialog.locator("#confirm-ok" if accept else "[data-confirm-cancel]").click()
        expect(dialog).to_be_hidden()

    def select(self, locator, value):
        WidgetUtil.select_option(self.page, locator, str(value))

    @allure.step("读取操作提示")
    def toast(self):
        toast = self.page.locator("#toasts .toast").last
        expect(toast).to_be_visible()
        return toast.inner_text()

    @allure.step("按表头读取当前结果表格")
    def table(self, selector):
        return WidgetUtil.get_table_rows(self.page, table_locator=selector)

    @allure.step("切换每页条数：{size}")
    def page_size(self, size):
        with self.page.expect_navigation(wait_until="domcontentloaded"):
            self.select(self.page.locator(".page-size-form select"), size)

    @allure.step("切换分页：{direction}")
    def turn_page(self, direction):
        with self.page.expect_navigation(wait_until="domcontentloaded"):
            self.page.locator(".pagination").get_by_role("link", name=direction, exact=True).click()

    @allure.step("读取分页状态")
    def pagination(self):
        return {"Size": self.page.locator(".page-size-form select").input_value(), "Text": self.page.locator(".pagination").inner_text()}
