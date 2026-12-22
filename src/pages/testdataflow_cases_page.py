from __future__ import annotations

from urllib.parse import urljoin

import allure
from playwright.sync_api import expect

from src.pages.base_page import BasePage
from src.utils.allure_util import AllureUtil


class TestDataFlowCasesPage(BasePage):
    def __init__(self, page, project_id, base_url):
        self.page = page
        self.page.goto(urljoin(base_url.rstrip("/") + "/", f"projects/{project_id}/cases"), wait_until="domcontentloaded")
        super().__init__(page, ".list-pane")

    @allure.step("查询用例：{name}")
    def query_cases(self, name):
        return [row.locator(".case-row-title").inner_text() for row in self.page.locator(".case-row").filter(has_text=name).all()]

    @allure.step("新增用例：{name}（副作用：在测试项目内创建用例）")
    def create_case(self, name, identifier, class_name, tag, description):
        self.page.locator("#new-case-btn").click()
        drawer = self.page.locator("#case-drawer")
        expect(drawer).to_be_visible()
        drawer.locator("#case-name").fill(name)
        drawer.locator("#case-identifier").fill(identifier)
        drawer.locator("#case-class").fill(class_name)
        drawer.locator("#case-tags").fill(tag)
        drawer.locator("#case-description").fill(description)
        rows = drawer.locator("#steps-list .step-row")
        if rows.count() == 0:
            drawer.locator("#add-step-btn").click()
        step = rows.first
        expect(step).to_be_visible()
        step.locator("[data-step-field='action']").fill("Open the project workspace")
        step.locator("[data-step-field='expected']").fill("The project workspace is displayed")
        drawer.locator("#case-save-btn").click()
        expect(drawer).to_be_hidden(timeout=30000)
        expect(self.page.locator(".case-row").filter(has_text=name)).to_have_count(1, timeout=30000)
        AllureUtil.playwright_screenshots(self.page, "新增用例后的列表")

    @allure.step("读取用例列表数据：{name}")
    def get_case_row(self, name):
        row = self.page.locator(".case-row").filter(has_text=name)
        expect(row).to_have_count(1)
        return {"Name": row.locator(".case-row-title").inner_text(), "Identifier": row.locator(".case-row-sub .mono").inner_text(), "Tags": row.locator(".tag").all_text_contents()}

    @allure.step("读取用例详细数据：{name}")
    def get_details(self, name):
        self.page.locator(".case-row").filter(has_text=name).click()
        drawer = self.page.locator("#case-drawer")
        expect(drawer).to_be_visible()
        expect(drawer.locator("#case-name")).to_have_value(name)
        data = {"Name": drawer.locator("#case-name").input_value(), "Description": drawer.locator("#case-description").input_value(), "Steps": []}
        for step in drawer.locator(".step-row").all():
            data["Steps"].append({"Action": step.locator("[data-step-field='action']").input_value(), "Expected": step.locator("[data-step-field='expected']").input_value()})
        AllureUtil.playwright_screenshots(self.page, "用例详情")
        drawer.locator("#case-close-btn").click()
        expect(drawer).to_be_hidden()
        return data
