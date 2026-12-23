"""
@author 贾良宝
@desc 本模块是待测系统自动化测试运行前进行一些初始化操作：浏览器驱动、配置allure环境信息、网闸ip的配置以及识别自动截图
@date 2026/7/12
"""
import os
import re
import shutil
from pathlib import Path

import allure
import pytest
from playwright.sync_api import sync_playwright
from src.utils.path_util import PathUtil
from src.utils.video_attachment_util import build_seekable_video_html

driver = None
# 用例失败后自动截图
@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    获取用例执行结果的钩子函数
    :param item:
    :param call:
    :return:
    """
    outcome = yield
    report = outcome.get_result()
    if report.when in ("setup", "call") and report.failed:
        item._record_video_failed = True
    if report.when == "call" and report.failed and driver:
        try:
            allure.attach(driver.screenshot(), "失败截图", allure.attachment_type.PNG)
        except Exception:
            pass



@pytest.fixture(scope='function', autouse=False)
def drivers(request):
    """
    定义一个总的调用driver的方法，用例中直接调用medrivers
    :return:
    """
    global driver
    playwright = sync_playwright().start()
    headless = os.environ.get("TDF_HEADLESS", "false" if os.name == "nt" else "true").lower() == "true"
    if os.name == "nt":
        browser = playwright.chromium.launch(headless=headless, channel="chrome")
    else:
        browser = playwright.chromium.launch(
            headless=headless,
            args=["--no-sandbox", "--disable-dev-shm-usage"]
        )
    # 为当前测试用例创建独立录屏目录，避免多个用例共用或覆盖视频文件
    screen_dir = Path(PathUtil.get_screen_dir())
    case_name = re.sub(r"[^0-9A-Za-z_.-]+", "_", request.node.nodeid).strip("_.")
    case_video_dir = screen_dir / (case_name or "test_case")
    shutil.rmtree(case_video_dir, ignore_errors=True)
    case_video_dir.mkdir(parents=True, exist_ok=True)
    context = browser.new_context(
        viewport={"width": 1920, "height": 1080},
        ignore_https_errors=True,
        record_video_dir=str(case_video_dir),
        record_video_size={"width": 1920, "height": 1080}
    )
    driver = context.new_page()
    webm_path = driver.video.path()

    def exit_chrome():
        """退出浏览器"""
        global driver
        try:
            # 必须先关闭 context，Playwright 才会完成视频文件写入
            context.close()
            if getattr(request.node, "_record_video_failed", False) and Path(webm_path).exists():
                allure.attach(
                    build_seekable_video_html(Path(webm_path).read_bytes()),
                    name=f"{request.node.name} 视频",
                    attachment_type=allure.attachment_type.HTML
                )
        finally:
            driver = None
            browser.close()
            playwright.stop()

    request.addfinalizer(exit_chrome)
    return driver


@pytest.fixture(scope='function', autouse=True)
def cleanup_created_projects(drivers, request):
    """删除每条用例通过 API 或界面创建的独立项目，避免回归数据持续累积。"""
    yield
    instance = getattr(request.node, 'instance', None)
    cleanup = getattr(instance, 'cleanup_test_projects', None)
    if callable(cleanup):
        cleanup()
