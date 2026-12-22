"""Demo Source Hosts 页面业务逻辑。"""
import re

import allure
from playwright.sync_api import expect

from src.pages.base_page import BasePage
from src.pages.demo_login_page import LoginPage
from src.utils.allure_util import AllureUtil


class DemoSourceHostsPage(BasePage):
    key_ele = "//h2[@data-testid='page-title' and text()='Source Hosts']"
    message_locator = "//*[@data-testid='user-notice']"

    def __init__(self, driver, menu=None, user=None, pwd=None):
        self.driver = driver
        LoginPage(driver, menu or ['Protection', 'Production Sites', 'Source Hosts'], user=user, pwd=pwd)
        super().__init__(driver, self.key_ele)

    @allure.step('查询主机：{keyword}-{os}-{status}')
    def query_hosts(self, keyword='', os='', status=''):
        """重置筛选后查询，返回全部匹配记录数。"""
        self.driver.locator("//button[@id='host-reset']").click()
        self.driver.locator("//input[@id='host-search']").fill(keyword)
        self.driver.locator("//select[@id='host-os-filter']").select_option(label=os or '全部系统')
        self.driver.locator("//select[@id='host-status-filter']").select_option(label=status or '全部状态')
        self.driver.locator("//button[@id='host-query']").click()
        AllureUtil.playwright_screenshots(self.driver, '查询主机')
        return int(self.driver.locator("//*[@id='host-count']").inner_text().split()[-1])

    def _find_host(self, name):
        self.query_hosts(name)
        rows = self.driver.locator("//tbody[@id='host-rows']/tr")
        row = rows.filter(has=self.driver.locator('xpath=./td[1]').filter(has_text=re.compile(r'^' + re.escape(name) + r'$')))
        while True:
            if row.count():
                expect(row).to_have_count(1)
                return row
            next_page = self.driver.locator("//button[@id='host-page-next']")
            if next_page.is_disabled():
                return None
            next_page.click()

    def _fill_host(self, dialog, host_info):
        for field in ('name', 'ip', 'note'):
            if field in host_info:
                dialog.locator(f".//input[@id='host-{field}']").fill(host_info[field])
        if 'os' in host_info:
            dialog.locator(".//select[@id='host-os']").select_option(label=host_info['os'])
        if 'status' in host_info:
            if host_info['status'] not in ('启用', '禁用'):
                raise ValueError('status 必须为启用或禁用')
            dialog.locator(".//input[@id='host-status']").set_checked(host_info['status'] == '启用')

    def _save_host(self, dialog):
        dialog.locator(".//button[@id='host-save']").click()
        error = dialog.locator(".//*[@id='host-form-error']")
        if error.is_visible():
            raise AssertionError(error.inner_text())
        expect(dialog).not_to_be_visible()
        expect(self.driver.locator(self.message_locator)).to_be_visible()
        AllureUtil.playwright_screenshots(self.driver, '保存主机')

    @allure.step('新增主机')
    def add_host(self, host_info):
        """必填 name/ip；可选 os（Linux/Windows）、note、status（启用/禁用）。"""
        for field in ('name', 'ip'):
            if not host_info.get(field):
                raise ValueError(f'缺少必填字段：{field}')
        self.driver.locator("//button[@id='host-add']").click()
        dialog = self.driver.locator("//dialog[@id='host-dialog']")
        expect(dialog).to_be_visible()
        self._fill_host(dialog, host_info)
        self._save_host(dialog)

    @allure.step('检查主机是否存在：{name}')
    def check_host_exists(self, name):
        return self._find_host(name) is not None

    @allure.step('查看主机：{name}')
    def get_host(self, name):
        """返回详情字典，不存在返回 None。"""
        row = self._find_host(name)
        if row is None:
            return None
        row.locator(".//button[@data-action='view']").click()
        dialog = self.driver.locator("//dialog[@id='host-detail-dialog']")
        expect(dialog).to_be_visible()
        values = dialog.locator('.//dd').all_text_contents()
        result = dict(zip(('name', 'ip', 'os', 'status', 'note', 'createdAt'), values))
        AllureUtil.playwright_screenshots(self.driver, '主机详情')
        dialog.locator(".//button[@id='host-detail-close']").click()
        return result

    @allure.step('修改主机：{name}')
    def edit_host(self, name, host_info):
        """仅更新传入字段。"""
        row = self._find_host(name)
        if row is None:
            raise ValueError(f'主机不存在：{name}')
        row.locator(".//button[@data-action='edit']").click()
        dialog = self.driver.locator("//dialog[@id='host-dialog']")
        expect(dialog).to_be_visible()
        self._fill_host(dialog, host_info)
        self._save_host(dialog)

    @allure.step('删除主机：{name}')
    def delete_host(self, name):
        row = self._find_host(name)
        if row is None:
            return False
        row.locator(".//button[@data-action='delete']").click()
        dialog = self.driver.locator("//dialog[@id='host-delete-dialog']")
        expect(dialog).to_be_visible()
        dialog.locator(".//button[@id='host-delete-confirm']").click()
        expect(dialog).not_to_be_visible()
        expect(self.driver.locator(self.message_locator)).to_be_visible()
        assert not self.check_host_exists(name), f'主机删除失败：{name}'
        AllureUtil.playwright_screenshots(self.driver, '删除主机')
        return True
