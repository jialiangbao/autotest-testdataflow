"""
@File     ：demo_user_test.py
@Describe ：Demo User Management 用户增删改查测试用例
"""
import os
from uuid import uuid4

import allure
import pytest
from playwright.sync_api import expect

from src.pages.business_pages.demo_user_page import DemoUserPage
from src.pages.demo_login_page import LoginPage
from src.testcase.base_test import BaseTest
from utils.path_util import PathUtil



@allure.epic('User Management')
class UserTest(BaseTest):
    menu = ['Configuration', 'System', 'User Management']

    @allure.title('add user and verify login')
    def test_add_user(self, drivers):
        """
        add user and verify login
        |level1
        """
        # 1.新增用户并检查用户详情
        page = DemoUserPage(drivers, menu=self.menu)
        user_info = {'username': "autotest",'fullname': '自动化测试用户','email': 'autotest@example.com','password': 'Autotest@123','role': '普通用户','status': '启用',}
        num = page.query_users(user_info['username'])
        if num > 0:
            page.delete_user(user_info['username'])
        else:
            page.add_user(user_info)
        assert page.check_user_exists(user_info['username'])
        LoginPage(drivers, menu=self.menu,user=user_info['username'], pwd=user_info['password'])
        expect(drivers.locator("//*[@data-testid='login-page']")).to_be_hidden()
        expect(drivers.locator("//*[@data-testid='dashboard-page']")).to_be_visible()
        expect(drivers.locator("//*[@data-testid='login-name']")).to_have_text(user_info['username'])
        expect(drivers.locator("//*[@data-testid='page-title']")).to_have_text('User Management')

        # 3.切换回配置中的管理员并清理本用例用户
        page = DemoUserPage(drivers, menu=self.menu)
        assert page.delete_user(user_info['username']), '清理新增用户失败'
        assert not page.check_user_exists(user_info['username']), '用户清理后仍存在'



if __name__ == '__main__':
    root_path = PathUtil.project_root_path()
    pytest.main(['demo_user_test.py::UserTest::test_add_user', '--alluredir', '%sallure-results' % root_path,'--clean-alluredir'])
    os.system('allure serve %sallure-results' % root_path)
