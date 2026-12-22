"""Demo 用户管理页面业务逻辑。"""

import allure
from playwright.sync_api import expect

from src.pages.base_page import BasePage
from src.pages.demo_login_page import LoginPage
from src.utils.allure_util import AllureUtil
from utils.widget_util import WidgetUtil


class DemoUserPage(BasePage):
    key_ele = "//h2[@data-testid='page-title' and text()='User Management']"
    message_locator = "//*[@data-testid='user-notice']"

    def __init__(self, driver, menu=None, user=None, pwd=None):
        self.driver = driver
        LoginPage(driver, menu or ['Configuration', 'System', 'User Management'], user=user, pwd=pwd)
        super().__init__(driver, self.key_ele)

    @allure.step('查询用户：{keyword}-{role}-{status}')
    def query_users(self, keyword='', role='', status=''):
        """重置筛选后查询，返回全部匹配记录数（非当前页条数）。"""
        self.driver.locator("//button[@id='user-reset']").click()
        if keyword != "":
            self.driver.locator("//input[@id='user-search']").fill(keyword)
        if role != "":
            self.driver.locator("//select[@id='user-role-filter']").select_option(label=role or '全部角色')
        if status != "":
            self.driver.locator("//select[@id='user-status-filter']").select_option(label=status or '全部状态')
        self.driver.locator("//button[@id='user-query']").click()
        AllureUtil.playwright_screenshots(self.driver, '查询用户')
        return int(self.driver.locator("//*[@id='user-count']").inner_text().split()[-1])

    @allure.step('新增用户：{user_info}')
    def add_user(self, user_info):
        """必填 username/fullname/email/password；可选 role/status/password_confirm。"""
        # 点击新增
        self.driver.locator("//button[@id='user-add']").click()
        # 弹窗
        dialog = self.driver.locator("//dialog[@id='user-dialog']")
        expect(dialog).to_be_visible()
        # 弹窗上操作
        dialog.locator("//label[contains(text(), '用户名')]/following-sibling::input[1]").fill(user_info["username"])
        dialog.locator("//label[contains(text(), '姓名')]/following-sibling::input[1]").fill(user_info["fullname"])
        dialog.locator("//label[contains(text(), '邮箱')]/following-sibling::input[1]").fill(user_info["email"])
        dialog.locator("//label[contains(text(), '密码（新增必填')]/following-sibling::input[1]").fill(user_info["password"])
        dialog.locator("//label[contains(text(), '确认密码')]/following-sibling::input[1]").fill(user_info["password"])
        dialog.locator("//button[text()='保存']").click()
        WidgetUtil.assert_success_message(self.driver, "保存用户")

    @allure.step('检查用户是否存在：{username}')
    def check_user_exists(self, username):
        num = self.query_users(username)
        if num >0:
            return True
        else:
            return False

    @allure.step('删除用户：{username}')
    def delete_user(self, username):
        if username.lower() == 'admin':
            raise ValueError('内置 admin 用户不可删除')
        self.query_users(username)
        self.driver.locator("//button[text()='删除']").click()
        dialog = self.driver.locator("//dialog[@id='user-delete-dialog']/h3[text()='确认删除']/..")
        expect(dialog).to_be_visible()
        dialog.locator("//button[text()='确认删除']").click()
        WidgetUtil.assert_success_message(self.driver, "删除用户")
        assert not self.check_user_exists(username), f'用户删除失败：{username}'
        AllureUtil.playwright_screenshots(self.driver, '删除用户')
        return True
