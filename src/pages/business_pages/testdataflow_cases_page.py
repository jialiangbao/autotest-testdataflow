from __future__ import annotations

import json

import allure
from playwright.sync_api import expect

from src.pages.business_pages.testdataflow_common_page import TestDataFlowPage
from src.utils.allure_util import AllureUtil


class TestDataFlowCasesPage(TestDataFlowPage):
    def __init__(self, page, project_id, base_url):
        self.project_id = project_id
        super().__init__(page, base_url)
        self.open()

    def open(self):
        self.open_path(f"projects/{self.project_id}/cases", ".list-pane")

    def _row(self, name):
        return self.page.locator(".case-row").filter(has=self.page.locator(".case-row-title", has_text=name))

    def _open_case(self, name):
        self._row(name).click()
        drawer = self.dialog("#case-drawer")
        expect(drawer.locator("#case-name")).to_have_value(name)
        return drawer

    def _fill(self, drawer, fields):
        for key in ("name", "identifier", "class", "description", "preconditions", "tags"):
            if key in fields:
                value = fields[key]
                drawer.locator("#case-" + key).fill(', '.join(value) if isinstance(value, list) else value)
        for key in ("automated", "priority", "source", "folder"):
            if key in fields:
                value = str(fields[key]).lower() if isinstance(fields[key], bool) else fields[key]
                self.select(drawer.locator("#case-" + key), value)
        if "steps" in fields:
            while drawer.locator(".step-row").count():
                drawer.locator("[data-step-remove]").last.click()
            for action, expected in fields["steps"]:
                drawer.locator("#add-step-btn").click()
                row = drawer.locator(".step-row").last
                row.locator("[data-step-field='action']").fill(action)
                row.locator("[data-step-field='expected']").fill(expected)

    def _save(self, name):
        drawer = self.dialog("#case-drawer")
        drawer.locator("#case-save-btn").click()
        expect(drawer).to_be_hidden(timeout=30000)
        expect(self._row(name)).to_have_count(1, timeout=30000)
        AllureUtil.playwright_screenshots(self.page, "用例保存后的列表")

    @allure.step("查询用例：{name}")
    def query_cases(self, name=""):
        rows = self.page.locator(".case-row")
        if name:
            rows = rows.filter(has_text=name)
        return rows.locator(".case-row-title").all_text_contents()

    @allure.step("新增独立用例：{name}（副作用：仅写入本用例的项目）")
    def create(self, name, **fields):
        self.page.locator("#new-case-btn").click()
        drawer = self.dialog("#case-drawer")
        self._fill(drawer, {"name": name, **fields})
        self._save(name)

    def create_case(self, name, identifier, class_name, tag, description):
        self.create(name, identifier=identifier, **{"class": class_name}, tags=tag, description=description,
                    steps=[("Open the project workspace", "The project workspace is displayed")])

    @allure.step("读取用例列表数据：{name}")
    def get_case_row(self, name):
        row = self._row(name)
        expect(row).to_have_count(1)
        return {"Name": row.locator(".case-row-title").inner_text(), "Identifier": row.locator(".case-row-sub .mono").inner_text(), "Tags": row.locator(".tag").all_text_contents()}

    @allure.step("读取完整用例详情：{name}")
    def details(self, name):
        drawer = self._open_case(name)
        data = {key: drawer.locator("#case-" + key).input_value() for key in ("name", "identifier", "class", "description", "preconditions", "tags", "automated", "priority", "source", "folder")}
        data["steps"] = [(row.locator("[data-step-field='action']").input_value(), row.locator("[data-step-field='expected']").input_value()) for row in drawer.locator(".step-row").all()]
        AllureUtil.playwright_screenshots(self.page, "用例详情")
        drawer.locator("#case-close-btn").click()
        expect(drawer).to_be_hidden()
        return data

    def get_details(self, name):
        data = self.details(name)
        return {"Name": data["name"], "Description": data["description"], "Steps": [{"Action": action, "Expected": expected} for action, expected in data["steps"]]}

    @allure.step("编辑独立用例：{current_name}（副作用：仅修改该用例）")
    def edit(self, current_name, **fields):
        drawer = self._open_case(current_name)
        self._fill(drawer, fields)
        self._save(fields.get("name", current_name))

    @allure.step("调整用例步骤顺序并删除末步骤：{name}")
    def reorder_steps(self, name):
        drawer = self._open_case(name)
        drawer.locator(".step-row").nth(1).locator('[data-step-move="up"]').click()
        drawer.locator(".step-row").last.locator('[data-step-remove]').click()
        self._save(name)

    @allure.step("验证用例保存校验：{name}")
    def save_error(self, name, identifier=""):
        self.page.locator("#new-case-btn").click()
        drawer = self.dialog("#case-drawer")
        self._fill(drawer, {"name": name, "identifier": identifier})
        drawer.locator("#case-save-btn").click()
        return self.toast()

    @allure.step("关闭未保存的用例修改：{method}；放弃修改：{discard}")
    def discard_changes(self, name, method, discard):
        drawer = self._open_case(name)
        drawer.locator("#case-description").fill("Unsaved independent draft")
        if method == "escape":
            self.page.keyboard.press("Escape")
        elif method == "backdrop":
            self.page.mouse.click(2, self.page.viewport_size['height'] // 2)
        else:
            drawer.locator("#case-close-btn" if method == "close" else "#case-cancel-btn").click()
        self.confirm(discard)
        if discard:
            expect(drawer).to_be_hidden()
        else:
            expect(drawer).to_be_visible()
        return {"Visible": drawer.is_visible(), "Draft": drawer.locator("#case-description").input_value() if not discard else None}

    @allure.step("删除独立用例：{name}；确认删除：{accept}")
    def delete_case(self, name, accept=True):
        drawer = self._open_case(name)
        drawer.locator("#case-delete-btn").click()
        self.confirm(accept)
        if accept:
            expect(drawer).to_be_hidden()
            expect(self._row(name)).to_have_count(0)

    @allure.step("组合筛选用例：{q}；标签：{tag}；执行类型：{automated}")
    def filter_cases(self, q="", tag="", automated="", folder=None):
        self.open()
        if folder:
            self.select_folder(folder)
        self.page.locator('.filters-bar input[name="q"]').fill(q)
        with self.page.expect_navigation(wait_until="domcontentloaded"):
            self.select(self.page.locator('.filters-bar select[name="tag"]'), tag)
        with self.page.expect_navigation(wait_until="domcontentloaded"):
            self.select(self.page.locator('.filters-bar select[name="automated"]'), automated)
        return self.query_cases()

    @allure.step("清空当前用例筛选")
    def clear_filters(self):
        with self.page.expect_navigation(wait_until="domcontentloaded"):
            self.page.locator('.filters-bar a.ghost').click()
        return self.query_cases()

    @allure.step("创建模块：{name}（副作用：仅写入本用例项目）")
    def create_folder(self, name, parent_id=""):
        self.page.locator(f'[data-add-folder="{parent_id}"]').click()
        dialog = self.dialog('#folder-create-dialog')
        dialog.locator('input[name="name"]').fill(name)
        with self.page.expect_response(lambda r: '/folders' in r.url and r.request.method == 'POST') as created:
            dialog.locator('button[type="submit"]').click()
        result = created.value.json()
        if created.value.ok:
            expect(dialog).to_be_hidden()
            expect(self.page.locator(f'[data-folder-id="{result["id"]}"]')).to_have_count(1)
            return result
        expect(dialog.locator('#folder-create-error')).not_to_be_empty()
        return {"Error": dialog.locator('#folder-create-error').inner_text(), "Status": created.value.status}

    def _folder(self, folder_id):
        return self.page.locator(f'[data-folder-id="{folder_id}"]')

    @allure.step("展开或折叠当前模块：{folder_id}")
    def toggle_folder(self, folder_id):
        self._folder(folder_id).locator(':scope > .folder-row [data-folder-toggle]').click()
        return self.folder_state(folder_id)

    def folder_state(self, folder_id):
        node = self._folder(folder_id)
        return {"Expanded": node.locator(':scope > .folder-row [data-folder-toggle]').get_attribute('aria-expanded'), "ChildrenVisible": node.locator(':scope > [data-folder-children]').is_visible()}

    @allure.step("按模块筛选当前项目：{path}")
    def select_folder(self, path):
        parts = path.split('/')
        for index in range(1, len(parts)):
            ancestor = '/'.join(parts[:index])
            toggle = self.page.locator(f'[data-folder-path={json.dumps(ancestor)}] > .folder-row [data-folder-toggle]')
            if toggle.get_attribute('aria-expanded') == 'false':
                toggle.click()
        with self.page.expect_navigation(wait_until="domcontentloaded"):
            self.page.locator(f'a.tree-item[title={json.dumps(path)}]').click()
        return self.query_cases()

    @allure.step("删除当前用例模块：{folder_id}；确认删除：{accept}")
    def delete_folder(self, folder_id, accept=True):
        self.page.locator(f'[data-delete-folder="{folder_id}"]').click()
        self.confirm(accept)
        if accept:
            expect(self._folder(folder_id)).to_have_count(0)
