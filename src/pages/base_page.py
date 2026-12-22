"""
@author 贾良宝
@desc 本模块是最基本的页面
@date 2022/3/8
"""


class BasePage(object):
    """
    最基本的页面
    """
    def __init__(self, driver, key_element):
        self.driver = driver
        self.key_element = key_element
        assert self.wait_loaded(20), "页面加载失败！！！"

    def get_page_title(self):
        " get_page_title"
        return self.driver.title()

    def wait_loaded(self, time_out):
        "wait_loaded"
        # self.initialize()
        return self.check_key_element(time_out)

    def check_key_element(self, time_out):
        "check_key_element"
        if self.key_element is None:
            raise ValueError("key_element should be set!")
        web_element = None
        try:
            web_element = self.driver.wait_for_selector(self.key_element, timeout=time_out * 1000)
        except ValueError:
            pass
        return web_element is not None
