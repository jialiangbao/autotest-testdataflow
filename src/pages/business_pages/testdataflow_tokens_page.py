from __future__ import annotations

import allure
from playwright.sync_api import expect

from src.pages.business_pages.testdataflow_common_page import TestDataFlowPage
from src.utils.testdataflow_api import TestDataFlowApi
from src.utils.widget_util import WidgetUtil


class TestDataFlowTokensPage(TestDataFlowPage):
    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self._keys = {}
        self.api = TestDataFlowApi(page)
        self.open()

    def open(self):
        self.open_path('tokens', '.content')

    def _row(self, name):
        return self.page.locator('tbody tr').filter(has=self.page.locator('.token-name', has_text=name))

    def _draft(self, name, scopes):
        self.page.locator('[data-open-dialog="token-create-dialog"]').first.click()
        dialog = self.dialog('#token-create-dialog')
        dialog.locator('input[name="name"]').fill(name)
        for scope in ('read', 'write'):
            WidgetUtil.check_box(dialog.locator(f'input[value="{scope}"]'), scope in scopes)
        return dialog

    @allure.step("创建本用例的专用 API Key：{name}（副作用：创建独立密钥）")
    def create_key(self, name, scopes=('read', 'write')):
        dialog = self._draft(name, scopes)
        with self.page.expect_navigation(wait_until='domcontentloaded'):
            dialog.locator('button[type="submit"]').click()
        row = self._row(name)
        expect(row).to_have_count(1)
        key_id = int(row.locator('.copy-token-btn').get_attribute('data-id'))
        status, secret = self.api.request('GET', f'/api/v1/tokens/{key_id}/secret')
        if status != 200:
            raise RuntimeError(f'Created key could not be read by its owner session: HTTP {status}')
        self._keys[key_id] = secret['token']
        return {'ID': key_id, 'Name': name, 'Scopes': row.locator('.badge').all_text_contents()}

    @allure.step("读取本用例 API Key 列表信息：{name}")
    def details(self, name):
        row = self._row(name)
        expect(row).to_have_count(1)
        return {'Name': row.locator('.token-name').inner_text(), 'Scopes': row.locator('.badge').all_text_contents(), 'CopyAvailable': row.locator('.copy-token-btn').is_visible()}

    @allure.step("从列表复制本用例密钥并验证不显示原文：{name}")
    def copy_key(self, name, key_id):
        secure = self.page.evaluate('window.isSecureContext && !!navigator.clipboard')
        if secure:
            self.page.context.grant_permissions(['clipboard-read', 'clipboard-write'])
        with self.page.expect_response(lambda r: r.url.endswith(f'/tokens/{key_id}/secret')) as copied:
            self._row(name).locator('.copy-token-btn').click()
        secret_matches = copied.value.json()['token'] == self._keys[key_id]
        message = self.toast()
        visible = self.page.locator('body').inner_text()
        leaked = self._keys[key_id] in visible
        clipboard_matches = None
        if secure:
            clipboard_matches = self.page.evaluate('navigator.clipboard.readText()') == self._keys[key_id]
            self.page.evaluate('navigator.clipboard.writeText("")')
        return {'SecretMatches': secret_matches, 'LeakedInPage': leaked, 'ClipboardMatches': clipboard_matches, 'Message': message}

    @allure.step("使用本用例密钥验证接口权限：{method} {path}")
    def key_request(self, key_id, method, path, data=None):
        return self.api.request(method, path, data, headers={'Authorization': 'Bearer ' + self._keys[key_id]})

    @allure.step("撤销本用例创建的密钥：{name}；确认撤销：{accept}")
    def revoke(self, name, accept=True):
        self._row(name).locator('.revoke-btn').click()
        self.confirm(accept)
        if accept:
            expect(self._row(name)).to_have_count(0)

    @allure.step("验证不选择权限时不能创建密钥")
    def no_scopes(self, name):
        dialog = self._draft(name, ())
        dialog.locator('button[type="submit"]').click()
        expect(dialog.locator('#token-create-error')).not_to_be_empty()
        return dialog.locator('#token-create-error').inner_text()

    @allure.step("验证密钥名称必填")
    def missing_name(self):
        dialog = self._draft('', ('read',))
        dialog.locator('button[type="submit"]').click()
        return dialog.locator('input[name="name"]').evaluate('element => element.validity.valueMissing')

    @allure.step("取消创建本用例密钥：{name}")
    def cancel_creation(self, name):
        dialog = self._draft(name, ('read',))
        dialog.locator('.dialog-footer [data-close-dialog]').click()
        expect(dialog).to_be_hidden()
        return self._row(name).count()
