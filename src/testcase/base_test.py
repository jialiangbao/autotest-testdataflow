"""
@author 贾良宝
@desc 本模块是基本测试模块，获取产品信息、用例运行时间
@date 2026/7/8
"""
import os
import platform
import time
from src.utils.allure_util import AllureUtil
from src.utils.config_util import ConfigUtil


class BaseTest(object):
    """ 基本描述：
           web测试父类
    """
    """数据的初始化"""

    def setup_method(self, method):
        # 获取当前时间
        start_test_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
        AllureUtil.allure_step_no(f"{method.__name__} start time：{start_test_time}")
        print(f"setup_method：{method.__name__} start time：{start_test_time}")
        conf_util = ConfigUtil()
        self.url = conf_util.get_value("product", "url")


    def teardown_method(self, method):
        # 获取当前时间
        end_test_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
        AllureUtil.allure_step_no(f"{method.__name__} end time：{end_test_time}")
        print(f"teardown_method：{method.__name__} end time：{end_test_time}")

    def cleanup_test_projects(self):
        api = getattr(self, "api", None)
        if api is not None:
            api.cleanup_projects()
