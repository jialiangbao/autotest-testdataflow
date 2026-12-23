from __future__ import annotations

import allure
from playwright.sync_api import expect

from src.pages.business_pages.testdataflow_common_page import TestDataFlowPage
from src.utils.allure_util import AllureUtil


class TestDataFlowProjectsPage(TestDataFlowPage):
    @allure.step("查询测试项目：{name}")
    def query_projects(self, name):
        self.open_path("", "#project-search")
        self.page.locator("#project-search").fill(name)
        return self.page.locator(".project-card:visible .project-title").all_text_contents()

    def _create_form(self, name, key, description):
        self.page.locator("[data-open-dialog='project-create-dialog']").first.click()
        dialog = self.dialog("#project-create-dialog")
        dialog.locator("input[name='name']").fill(name)
        dialog.locator("input[name='key']").fill(key)
        dialog.locator("textarea[name='description']").fill(description)
        return dialog

    @allure.step("新增项目：{name}（副作用：创建独立测试项目）")
    def create_project(self, name, key="", description=""):
        dialog = self._create_form(name, key, description)
        dialog.locator("button[type='submit']").click()
        self.page.wait_for_url("**/projects/*", timeout=30000)
        expect(self.page.locator(".project-hero")).to_be_visible()
        AllureUtil.playwright_screenshots(self.page, "项目工作区")
        return int(self.page.url.rstrip("/").split("/")[-1])

    @allure.step("验证项目创建错误：{name}")
    def create_error(self, name, key):
        dialog = self._create_form(name, key, "")
        dialog.locator("button[type='submit']").click()
        expect(dialog.locator("#project-create-error")).not_to_be_empty()
        return dialog.locator("#project-create-error").inner_text()

    @allure.step("验证项目名称必填")
    def missing_name(self):
        dialog = self._create_form("", "", "")
        dialog.locator("button[type='submit']").click()
        return dialog.locator("input[name='name']").evaluate("element => element.validity.valueMissing")

    @allure.step("取消创建独立项目：{name}")
    def cancel_creation(self, name):
        dialog = self._create_form(name, "", "")
        dialog.locator(".dialog-footer [data-close-dialog]").click()
        expect(dialog).to_be_hidden()
        return self.query_projects(name)

    @allure.step("读取项目详细数据：{project_id}")
    def get_details(self, project_id):
        self.open_path(f"projects/{project_id}", ".project-hero")
        hero = self.page.locator(".project-hero")
        return {"Name": hero.locator("h1").inner_text(), "Key": hero.locator(".project-hero-badge").inner_text(), "Description": hero.locator(".project-hero-main p").inner_text()}

    @allure.step("编辑当前测试项目：{project_id}（副作用：仅修改本用例项目）")
    def edit_project(self, project_id, name, description, save=True):
        self.get_details(project_id)
        self.page.locator(".topbar [data-open-dialog='project-edit-dialog']").click()
        dialog = self.dialog("#project-edit-dialog")
        immutable = dialog.locator("input[name='key']").is_disabled()
        dialog.locator("input[name='name']").fill(name)
        dialog.locator("textarea[name='description']").fill(description)
        if save:
            with self.page.expect_navigation(wait_until="domcontentloaded"):
                dialog.locator("button[type='submit']").click()
        else:
            dialog.locator(".dialog-footer [data-close-dialog]").click()
        return {**self.get_details(project_id), "KeyDisabled": immutable}

    @allure.step("删除当前用例创建的测试项目：{project_id}（副作用：仅删除该项目及其用例）")
    def delete_project(self, project_id, accept=True):
        self.get_details(project_id)
        self.page.locator("#delete-project-btn").click()
        if accept:
            with self.page.expect_navigation(wait_until="domcontentloaded"):
                self.confirm(True)
            expect(self.page.locator("[data-open-dialog='project-create-dialog']").first).to_be_visible()
        else:
            self.confirm(False)

    @allure.step("读取当前项目概览统计：{project_id}")
    def overview(self, project_id):
        self.get_details(project_id)
        return {card.locator(".stat-label").text_content().strip(): card.locator(".stat-value").inner_text() for card in self.page.locator(".stat-card").all()}

    @allure.step("读取当前项目最近运行：{project_id}")
    def recent_runs(self, project_id):
        self.get_details(project_id)
        return self.page.locator(".run-row-title").all_text_contents()
