from __future__ import annotations

from uuid import uuid4

import allure
from playwright.sync_api import expect

from src.pages.business_pages.testdataflow_common_page import TestDataFlowPage
from src.pages.business_pages.testdataflow_login_page import fill_password
from src.utils.config_util import ConfigUtil


class TestDataFlowAccountPage(TestDataFlowPage):
    def __init__(self, page, base_url):
        super().__init__(page, base_url, "body")
        self.config = ConfigUtil()

    @allure.step("提交错误登录信息：{kind}")
    def rejected_login(self, kind):
        self.open_path("login", "#login-form")
        username = self.config.get_value("user", "user") if kind != "username" else "missing-" + uuid4().hex
        password = self.config.get_value("user", "pwd") if kind != "password" else uuid4().hex
        self.page.locator('input[name="username"]').fill(username)
        fill_password(self.page, password)
        self.page.locator('#login-form button[type="submit"]').click()
        expect(self.page.locator("#error")).not_to_be_empty()
        return {"Error": self.page.locator("#error").inner_text(), "LoginVisible": self.page.locator("#login-form").is_visible()}

    @allure.step("验证登录必填字段：{field}")
    def required_field(self, field):
        self.open_path("login", "#login-form")
        self.page.locator('input[name="username"]').fill(self.config.get_value("user", "user"))
        fill_password(self.page, self.config.get_value("user", "pwd"))
        target = self.page.locator(f'input[name="{field}"]')
        target.fill("")
        self.page.locator('#login-form button[type="submit"]').click()
        return {"Missing": target.evaluate("element => element.validity.valueMissing"), "LoginVisible": self.page.locator("#login-form").is_visible()}

    @allure.step("退出当前登录会话")
    def logout(self):
        self.page.locator("#logout-btn").click()
        self.page.wait_for_url("**/login")
        expect(self.page.locator("#login-form")).to_be_visible()
        return self.page.request.get(self.base_url + "api/v1/auth/me").status

    @allure.step("切换界面语言：{language}")
    def language(self, language):
        with self.page.expect_navigation(wait_until="domcontentloaded"):
            self.select(self.page.locator("[data-language-select]"), language)
        self.page.wait_for_function("typeof window.TDF?.t === 'function'")
        return self.language_details()

    @allure.step("读取当前语言及浏览器保存偏好")
    def language_details(self):
        cookie = next((cookie["value"] for cookie in self.page.context.cookies() if cookie["name"] == "tdf_language"), None)
        return {"Language": self.page.locator("html").get_attribute("lang"), "Cookie": cookie, "Text": self.page.locator("body").inner_text()}

    @allure.step("读取产品展示版本与健康接口版本")
    def version(self):
        health = self.page.request.get(self.base_url + "health").json()
        return {"Displayed": self.page.locator(".product-version").inner_text(), "Version": health["version"], "Service": health["service"]}

    @allure.step("从用户入口打开个人信息")
    def profile(self):
        self.page.locator('.sidebar-profile').click()
        expect(self.page.locator('#profile-form')).to_be_visible()
        expect(self.page.locator('#password-form')).to_be_visible()
        return {
            'Username': self.page.locator('#profile-form input[readonly]').input_value(),
            'DisplayName': self.page.locator('#profile-form [name=display_name]').input_value(),
            'Email': self.page.locator('#profile-form [name=email]').input_value(),
            'Version': self.page.locator('#profile-version').inner_text(),
            'Heading': self.page.locator('.page-heading h1').inner_text(),
        }

    @allure.step("验证修改密码必填字段：{field}，不修改账号密码")
    def profile_password_required(self, field):
        self.profile()
        form = self.page.locator('#password-form')
        for name in ('current_password', 'new_password', 'confirm_password'):
            form.locator(f'[name={name}]').fill(uuid4().hex)
        target = form.locator(f'[name={field}]')
        target.fill('')
        form.locator('button[type=submit]').click()
        return {'Missing': target.evaluate('element => element.validity.valueMissing'), 'Open': form.is_visible()}

    @allure.step("验证修改密码拒绝场景：{kind}，不修改账号密码")
    def profile_password_rejected(self, kind):
        self.profile()
        form = self.page.locator('#password-form')
        new = 'short' if kind == 'short' else uuid4().hex
        form.locator('[name=current_password]').fill(uuid4().hex)
        form.locator('[name=new_password]').fill(new)
        form.locator('[name=confirm_password]').fill(uuid4().hex if kind == 'mismatch' else new)
        form.locator('button[type=submit]').click()
        if kind != 'short':
            expect(self.page.locator('#password-error')).not_to_be_empty()
        return {'Error': self.page.locator('#password-error').inner_text(), 'Short': form.locator('[name=new_password]').evaluate('element => element.validity.tooShort'), 'Open': form.is_visible()}

    @allure.step("检查手机界面导航与横向溢出")
    def mobile_layout(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        expect(self.page.locator(".sidebar")).to_be_visible()
        return {"Overflow": self.page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), "VersionVisible": self.page.locator(".product-version").is_visible(), "Navigation": self.page.locator(".sidebar-nav").is_visible()}
