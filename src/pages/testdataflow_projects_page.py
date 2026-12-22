from __future__ import annotations

from urllib.parse import urljoin

import allure
from playwright.sync_api import expect

from src.pages.base_page import BasePage
from src.utils.allure_util import AllureUtil


class TestDataFlowProjectsPage(BasePage):
    def __init__(self, page, base_url):
        self.base_url = base_url.rstrip("/") + "/"
        self.page = page
        super().__init__(page, "[data-open-dialog='project-create-dialog']")

    @allure.step("查询测试项目：{name}")
    def query_projects(self, name):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#project-search").fill(name)
        return [row.inner_text() for row in self.page.locator(".project-card:visible .project-title").all()]

    @allure.step("新增项目：{name}（副作用：创建独立测试项目）")
    def create_project(self, name, key, description=""):
        self.page.locator("[data-open-dialog='project-create-dialog']").first.click()
        dialog = self.page.locator("#project-create-dialog")
        expect(dialog).to_be_visible()
        dialog.locator("input[name='name']").fill(name)
        dialog.locator("input[name='key']").fill(key)
        dialog.locator("textarea[name='description']").fill(description)
        dialog.locator("button[type='submit']").click()
        self.page.wait_for_url("**/projects/*", timeout=30000)
        expect(self.page.locator(".project-hero")).to_be_visible()
        AllureUtil.playwright_screenshots(self.page, "项目工作区")
        return int(self.page.url.rstrip("/").split("/")[-1])

    @allure.step("读取项目详细数据：{project_id}")
    def get_details(self, project_id):
        self.page.goto(urljoin(self.base_url, f"projects/{project_id}"), wait_until="domcontentloaded")
        hero = self.page.locator(".project-hero")
        expect(hero).to_be_visible()
        return {"Name": hero.locator("h1").inner_text(), "Key": hero.locator(".project-hero-badge").inner_text(), "Description": hero.locator(".project-hero-main p").inner_text()}

    @allure.step("删除当前用例创建的测试项目：{project_id}（副作用：仅删除该项目及其用例）")
    def delete_project(self, project_id):
        self.get_details(project_id)
        self.page.locator("#delete-project-btn").click()
        dialog = self.page.locator("#confirm-dialog")
        expect(dialog).to_be_visible()
        dialog.locator("#confirm-ok").click()
        self.page.wait_for_url(self.base_url, timeout=30000)
        expect(self.page.locator("[data-open-dialog='project-create-dialog']").first).to_be_visible()
