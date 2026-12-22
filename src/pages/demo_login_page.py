"""
@author 贾良宝
@desc 本模块是待测系统http服务的登录页面信息，其他所有页面皆调用此页面
@date 2026/10/12
"""
import time
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, unquote
from typing import Sequence, Optional

import allure
from playwright.sync_api import expect
from src.utils.allure_util import AllureUtil
from src.utils.config_util import ConfigUtil



class LoginPage(object):
    """ 基本描述：
                实现交换平台的登录以及切换到相应的菜单
            详细描述：
                登录
                切换菜单
    """
    key_element = "//*[@data-testid='login-page']"

    @allure.step("{user}:打开{menu}页面")
    def __init__(self, driver, menu: Sequence[str],user: Optional[str] = None,pwd: Optional[str] = None):
        self.driver = driver
        self.user = user
        self.pwd = pwd
        self.menu = menu

        menu1 = menu[0]
        menu2 = menu[1]
        menu3 = menu[2]

        cf2 = ConfigUtil()
        sales_conf = cf2.get_section_as_dict()
        if user is None or pwd is None:
            if user is None:
                self.user = sales_conf["user"]["user"]
            if pwd is None:
                self.pwd = sales_conf["user"]["pwd"]
        url = sales_conf["product"]["url"]
        self._goto_page(url, self.user, self.pwd, menu1, menu2, menu3)

    @allure.step("{user}: {menu1}-{menu2}")
    def _goto_page(self, url, user, pwd, menu1, menu2, menu3):
        # 检查是否已登录（存在欢迎元素）
        welcome = self.driver.locator("//*[@data-testid='dashboard-page' and not(@hidden)]")
        if welcome.count() > 0:
            login_user = self.driver.locator("//*[@data-testid='login-name']").inner_text()
            if login_user==user:
                pass
            else:
                self.logout()
                self.login_with_user(user, pwd)
        else:
            self.open_url(url)
            self.login_with_user(user, pwd)
        time.sleep(1)
        self.select_menu(menu1, menu2, menu3)

    @allure.step("用户退出")
    def logout(self):
        logout_element = self.driver.locator("//button[@data-testid='logout-button']")
        expect(logout_element).to_be_visible(timeout=10000)
        logout_element.click()
        login_element = self.driver.locator("//*[@data-testid='login-page']")
        expect(login_element).to_be_visible(timeout=10000)
        AllureUtil.playwright_screenshots(self.driver, "登出页面截图")

    @allure.step("打开网址 {url}")
    def open_url(self, url):
        parsed = urlsplit(url)
        if not parsed.scheme and not parsed.netloc:
            # 本地相对路径以项目根目录为基准，不依赖当前工作目录。
            project_root = Path(__file__).resolve().parents[2]
            page_path = (project_root / unquote(parsed.path)).resolve()
            if not page_path.is_file():
                raise FileNotFoundError(f"找不到登录页面：{page_path}")
            file_url = urlsplit(page_path.as_uri())
            url = urlunsplit((file_url.scheme, file_url.netloc, file_url.path,
                              parsed.query, parsed.fragment))
        self.driver.goto(url,wait_until="domcontentloaded", timeout=30000)
        title = self.driver.title()
        assert title != "", "页面打开失败，没有获取到title"
        login_element = self.driver.locator("//*[@data-testid='login-page']")
        expect(login_element).to_be_visible(timeout=30000)
        AllureUtil.playwright_screenshots(self.driver, "登录页面截图")
        return True

    @allure.step("用户登录: {user}")
    def login_with_user(self, user, passwd):
        # 1. 填写账号和密码
        self.driver.locator("//input[@data-testid='username']").fill(user)
        self.driver.locator("//input[@data-testid='password']").fill(passwd)
        # 2. 点击登录按钮
        self.driver.locator("//button[@data-testid='login-button']").click()
        # 3. 等待登录弹窗/表单隐藏，确认登录成功
        login_box = self.driver.locator("//*[@data-testid='login-page']")
        expect(login_box).to_be_hidden(timeout=20000)

    @allure.step("打开菜单:{1}-{2}-{3}")
    def select_menu(self, menu1, menu2, menu3):
       # 一级菜单
        if menu1:
            first = self.driver.locator(f"//nav[@id='top-nav']/button[normalize-space(.)='{menu1}']").first
            if not first.evaluate("(el)=>el.classList.contains('active')"):
                first.click()
                self.driver.wait_for_timeout(500)

        # 二级菜单
        if menu2:
            second = self.driver.locator(f"//aside[@id='sidebar']/button[span[normalize-space(.)='{menu2}']]").filter(has_text=menu2).first
            if second.get_attribute("aria-expanded") != "true":
                second.click()
                self.driver.wait_for_timeout(500)

        # 三级菜单
        if menu3:
            third = self.driver.locator(f"//aside[@id='sidebar']/nav/a[normalize-space(.)='{menu3}']").filter(has_text=menu3).first
            third.click()
            self.driver.wait_for_timeout(500)

        menu_label = f"{menu1}-{menu2}" if not menu3 else f"{menu1}-{menu2}-{menu3}"
        AllureUtil.playwright_screenshots(self.driver, f"菜单-{menu_label}")
