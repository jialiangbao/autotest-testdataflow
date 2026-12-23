from __future__ import annotations

import re

import allure
from playwright.sync_api import expect

from src.pages.business_pages.testdataflow_common_page import TestDataFlowPage
from src.utils.widget_util import WidgetUtil


class TestDataFlowRunsPage(TestDataFlowPage):
    def __init__(self, page, project_id, base_url):
        self.project_id = project_id
        super().__init__(page, base_url)
        self.open()

    def open(self):
        self.open_path(f"projects/{self.project_id}/runs", ".page-heading")

    def show(self, run_id):
        self.open_path(f"runs/{run_id}", ".run-hero")

    def _create_dialog(self):
        self.page.locator('[data-open-dialog="run-create-dialog"]').first.click()
        return self.dialog('#run-create-dialog')

    @allure.step("创建独立手工运行：{name}（副作用：仅写入本用例项目）")
    def create_run(self, name, selected_ids=None, note=""):
        dialog = self._create_dialog()
        dialog.locator('input[name="name"]').fill(name)
        dialog.locator('textarea[name="note"]').fill(note)
        if selected_ids is not None:
            for checkbox in dialog.locator('[data-case-checkbox]').all():
                WidgetUtil.check_box(checkbox, int(checkbox.input_value()) in selected_ids)
        dialog.locator('button[type="submit"]').click()
        self.page.wait_for_url('**/runs/*')
        expect(self.page.locator('.run-hero')).to_be_visible()
        return int(self.page.url.rstrip('/').split('/')[-1])

    @allure.step("搜索并全选或清空运行用例选择：{mode}")
    def picker(self, q="", mode=None):
        dialog = self._create_dialog()
        dialog.locator('[data-case-search]').fill(q)
        if mode:
            dialog.locator('[data-case-clear]' if mode == 'clear' else '[data-case-select-all]').click()
        return {"Visible": dialog.locator('[data-case-option]:visible strong').all_text_contents(),
                "Selected": [int(checkbox.input_value()) for checkbox in dialog.locator('[data-case-checkbox]:checked').all()]}

    @allure.step("取消创建独立运行：{name}")
    def cancel_creation(self, name):
        dialog = self._create_dialog()
        dialog.locator('input[name="name"]').fill(name)
        dialog.locator('.dialog-footer [data-close-dialog]').click()
        expect(dialog).to_be_hidden()
        return self.names()

    @allure.step("读取运行列表")
    def names(self):
        return self.page.locator('.run-card h2').all_text_contents()

    @allure.step("搜索当前项目运行：{name}")
    def search(self, name):
        self.page.locator('.page-heading form input[name="q"]').fill(name)
        with self.page.expect_navigation(wait_until='domcontentloaded'):
            self.page.locator('.page-heading form input[name="q"]').press('Enter')
        return self.names()

    @allure.step("编辑独立运行：{run_id}（副作用：仅修改本用例运行）")
    def edit_run(self, run_id, name, note, allure_url):
        self.show(run_id)
        self.page.locator('[data-open-dialog="run-edit-dialog"]').click()
        dialog = self.dialog('#run-edit-dialog')
        for key, value in [('name', name), ('allure_url', allure_url)]:
            dialog.locator(f'input[name="{key}"]').fill(value)
        dialog.locator('textarea[name="note"]').fill(note)
        with self.page.expect_navigation(wait_until='domcontentloaded'):
            dialog.locator('button[type="submit"]').click()
        return {"Name": self.page.locator('.run-hero h1').inner_text(), "Info": self.page.locator('.info-list').inner_text(), "Links": self.page.locator('.info-list a').evaluate_all('links => links.map(link => link.href)')}

    @allure.step("删除独立运行：{run_id}；确认删除：{accept}")
    def delete_run(self, run_id, accept=True):
        self.show(run_id)
        self.page.locator('#delete-run-btn').click()
        self.confirm(accept)
        if accept:
            self.page.wait_for_url(f'**/projects/{self.project_id}/runs')

    @allure.step("通过界面导入本用例 JUnit 报告：{name}")
    def import_report(self, name, reports, run_id=None):
        self.open()
        self.page.locator('[data-open-dialog="import-dialog"]').first.click()
        dialog = self.dialog('#import-dialog')
        dialog.locator('input[name="files"]').set_input_files([{'name': filename, 'mimeType': 'application/xml', 'buffer': data} for filename, data in reports])
        dialog.locator('input[name="name"]').fill(name)
        if run_id is not None:
            self.select(dialog.locator('select[name="run_id"]'), run_id)
        with self.page.expect_response(lambda response: response.request.method == 'POST' and response.url.endswith('/runs/import')) as imported:
            dialog.locator('button[type="submit"]').click()
        response = imported.value
        if response.ok:
            self.page.wait_for_url('**/runs/*')
            expect(self.page.locator('.run-hero')).to_be_visible()
            run_id = int(self.page.url.rstrip('/').split('/')[-1])
            summary = self.page.request.get(self.base_url + f'api/v1/runs/{run_id}/summary').json()
            return {'run_id': run_id, 'total': summary['total'], 'summary': summary}
        expect(dialog.locator('#import-error')).not_to_be_empty()
        return {'Status': response.status, 'Error': dialog.locator('#import-error').inner_text()}

    @allure.step("读取运行统计：{run_id}")
    def summary(self, run_id):
        self.show(run_id)
        return {card.locator('.stat-label').text_content().strip(): card.locator('.stat-value').inner_text() for card in self.page.locator('.stat-card').all()}

    @allure.step("读取运行结果列表")
    def results(self):
        if not self.page.locator('.results-table').count():
            return []
        return self.table('.results-table')

    @allure.step("按结果状态筛选：{status}")
    def filter_status(self, run_id, status):
        self.show(run_id)
        with self.page.expect_navigation(wait_until='domcontentloaded'):
            self.page.locator(f'.status-tab[href*="status={status}"]').click()
        return self.results()

    @allure.step("搜索当前运行结果：{q}")
    def search_results(self, run_id, q):
        self.show(run_id)
        field = self.page.locator('.results-card input[name="q"]')
        field.fill(q)
        with self.page.expect_navigation(wait_until='domcontentloaded'):
            field.press('Enter')
        return self.results()

    @allure.step("展开结果的原始输出与堆栈：{name}")
    def result_details(self, name):
        row = self.page.locator('.results-table tbody tr').filter(has=self.page.locator('.result-name', has_text=name))
        row.locator('details summary').click()
        return row.locator('details').inner_text()

    @allure.step("读取所选用例快照")
    def selected_cases(self):
        return self.page.locator('.selected-case-row strong').all_text_contents()
