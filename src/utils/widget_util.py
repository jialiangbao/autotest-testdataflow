from playwright.sync_api import Page, expect
from src.utils.allure_util import AllureUtil


class WidgetUtil:

    @staticmethod
    def assert_success_message(page: Page, action, timeout=30000):
        message = page.locator("//div[@id='user-notice']")
        # 判断消息框出现
        expect(message).to_be_visible(timeout=timeout)
        AllureUtil.playwright_screenshots(page, action)
        # 等待消息框消失
        expect(message).to_be_hidden(timeout=timeout)


    @staticmethod
    def select_option(page, select_locator, option_text,exact=True):
        """点击下拉框并选择指定选项"""
        if select_locator.evaluate("element => element.tagName") == "SELECT":
            values = select_locator.locator("option").evaluate_all("options => options.map(option => option.value)")
            if option_text in values:
                select_locator.select_option(value=option_text)
            else:
                select_locator.select_option(label=option_text)
            return
        select_locator.click()
        page.wait_for_timeout(300)
        if exact:
            page.locator(f"//div[contains(@class,'el-popper')][@aria-hidden='false']//li[.//span[normalize-space(.)='{option_text}']]").click()
        else:
            page.locator(f"//div[contains(@class,'el-popper')][@aria-hidden='false']//li[.//span[contains(normalize-space(.), '{option_text}')]]").click()
        page.wait_for_timeout(200)


    @staticmethod
    def switch(select_locator, option):
        """点击下拉框并选择指定选项"""
        status = select_locator.get_attribute("class")
        if option == "false" and "is-checked" in status:
            select_locator.click()
        elif option == "true" and "is-checked" not in status:
            select_locator.click()

    @staticmethod
    def check_box(select_locator, option: bool):
        """
        勾选或取消勾选复选框
        """
        current = select_locator.is_checked()

        if option:
            if not current:
                select_locator.check()
        else:
            if current:
                select_locator.uncheck()

    @staticmethod
    def get_table_rows(page, index=0, table_locator=".el-table:visible"):
        """按表头读取当前页，返回字典列表。

        index=0 读取全部行，index>=1 读取指定行（从 1 开始）。
        table_locator 应定位包含表头、表体的同一个表格容器。
        跳过无标题的选择列；单元格值保留为字符串，合并换行和空白。
        """
        if isinstance(index, bool) or not isinstance(index, int) or index < 0:
            raise ValueError("index 必须为非负整数，0 表示全部行")

        table = page.locator(table_locator).filter(visible=True)
        expect(table).to_have_count(1)
        expect(table).to_be_visible()
        if table.evaluate("element => element.tagName") == "TABLE":
            headers = table.locator("thead th").all_text_contents()
            rows = table.locator("tbody tr")
            selected = rows.all() if index == 0 else [rows.nth(index - 1)]
            return [dict(zip(headers, [' '.join(text.split()) for text in row.locator(":scope > td").all_text_contents()], strict=True)) for row in selected]
        headers = table.locator(".el-table__header > thead > tr > th")
        expect(headers.first).to_be_attached()
        columns = []
        names = set()
        for column_index in range(headers.count()):
            name = " ".join(headers.nth(column_index).locator(".cell").inner_text().split())
            if not name:
                continue
            if name in names:
                raise ValueError(f"表头重复，无法作为字典 key：{name}")
            names.add(name)
            columns.append((column_index, name))

        rows = table.locator(".el-table__body > tbody > tr.el-table__row")
        # count() 不会等待异步数据，必须先等加载结束及明确的表格结果。
        loading = table.locator(".el-loading-mask:visible")
        expect(loading).to_have_count(0, timeout=30000)
        refresh = page.get_by_role("button", name="Refresh", exact=True)
        if refresh.count() == 1 and refresh.is_visible():
            expect(refresh).to_be_enabled(timeout=30000)
        empty = table.locator(".el-table__empty-block:visible")
        expect(rows.first.or_(empty).first).to_be_visible(timeout=30000)
        expect(loading).to_have_count(0, timeout=30000)
        row_count = rows.count()
        if index > row_count:
            raise IndexError(f"行号 {index} 超出当前页范围，共 {row_count} 行")
        row_indexes = range(row_count) if index == 0 else [index - 1]
        result = []
        for row_index in row_indexes:
            cells = rows.nth(row_index).locator(":scope > td")
            expect(cells).to_have_count(headers.count())
            data = {}
            for column_index, name in columns:
                text = cells.nth(column_index).locator(".cell").inner_text()
                data[name] = " ".join(text.split())
            result.append(data)
        AllureUtil.allure_step_no(f"数据：{result}")
        return result