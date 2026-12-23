# autotest-testdataflow 自动化用例规范

适用对象：在本项目新增或修改自动化用例的智能体（Claude Code 等）与人工开发者。
不变量：用例命名、页面对象和用例列表保持一致；新增、改名或删除用例后更新 `caseList.cfg`。

## 1. 目录与命名

| 类型 | 位置 | 类名 | 方法名 |
| --- | --- | --- | --- |
| 用例 | `src/testcase/**/*_test.py` | `XxxTest(BaseTest)` | `test_<动作>` |
| 页面对象 | `src/pages/business_pages/xxx_page.py` | `XxxPage(BasePage)` | 业务动作 |

- 只有 `*_test.py` 会被收集（pytest 与 `src/generate_case_list_test.py` 同规则）；辅助脚本（如 `clear_text.py`）不得用 `_test.py` 结尾。
- 同一类内方法名唯一。

## 2. 用例骨架与标注

```python
@allure.epic("Operations")          # 一级目录，英文
@allure.feature("Alert Rules")      # 二级目录，英文
class AlertRulesTest(BaseTest):

    @allure.title("Add Alert Rule Task")        # 用例名，英文
    def test_add_task(self, drivers):
        """AlertRule Add Alert Rule Task
        |level2
        """
```

- `drivers` 是唯一入口 fixture（`src/testcase/conftest.py`，含录屏与失败截图；仅 setup/call 失败用例附加视频）。
- docstring 末行 `|levelN` 决定 `caseList.cfg` 分组：`level1`=冒烟、`level2`=一般。
- `epic / feature / title` 必须英文且非空，用于统一 Allure 报告分类与用例名称。
- `@allure.title` 与 docstring 用例描述只使用英文大小写字母、数字、空格和句点，不使用中文、逗号、分号、引号、括号、反斜杠、等号、连字符等特殊字符。
- `@pytest.mark.parametrize` 必须提供显式 `ids`，且参数 ID 只使用英文大小写字母、数字和下划线，不使用中文、空格、连字符或转义序列。

## 3. 用例步骤结构

新增类：**① 查询 → ② 添加 → ③ 判断是否添加 → ④ 判断列表数据 → ⑤ 判断详细数据**
删除类：**① 查询 → ② 添加 → ③ 判断添加 → ④ 删除 → ⑤ 判断删除**

- 删除步骤仅用于明确的删除测试场景，不要求新增用例先删除已有数据。每条用例通过 API 或界面创建的项目必须在用例结束时删除：通过 `self.api.track_project(project_id)` 登记后，由 `conftest.py` 的自动清理 fixture 在浏览器关闭前统一删除；用例内部已删除的项目在清理时遇到 404 视为已清理。

- 每步一个注释块 + 一次页面调用，动作细节藏在页面对象的 `@allure.step` 里。
- **断言写在用例内**，且带实际值：`assert row["Severity"] == "Critical", f"期望 Critical，实际 {row['Severity']}"`。
- 断言失败信息里的键名必须与页面对象返回的键一致（写错键会抛 KeyError 掩盖真实原因）。

## 4. 页面对象规则

```python
class AlertRulesPage(BasePage):
    key_ele = "//h1[@class='page-title' and text()='Alert Rules']"

    def __init__(self, driver, menu=None, user=None, pwd=None):
        self.driver = driver
        LoginPage(driver, menu, user=user, pwd=pwd)
        super().__init__(driver, self.key_ele)
```

1. **先判容器，再从容器定位**
   - 弹窗：`dialog = self.driver.locator("//div[@role='dialog']//h2[text()='Delete Alert Rules']/../../../..")` → `expect(dialog).to_be_visible(timeout=5000)` → 之后全部 `dialog.locator(...)`。
   - 跳转页面/抽屉：先 `expect(容器).to_be_visible()`；页面容器用页标题 `//h1[text()='Add Alert Rule']/../../..`，抽屉用 `.el-drawer`。
   - 禁止用全局 XPath 操作弹窗/抽屉里的元素。
2. **定位优先级**：标签文本 `//label[text()='Severity']/…` > `placeholder` / `aria-label` > 页标题容器 > `el-select` 序号（最后手段，且序号要从工具栏范围取，避免命中分页下拉）。
3. **控件必须用封装**：下拉 `WidgetUtil.select_option`、开关 `WidgetUtil.switch`、复选 `WidgetUtil.check_box`、提示 `WidgetUtil.assert_success_message`；不要手写 `click()` 模拟控件。
4. **表格按表头取值**：`WidgetUtil.get_table_rows(driver, 0)` 返回字典列表，禁止写死列下标。
5. **页面对象只返回数据**（dict/list/int），不写业务断言；每步一个 `@allure.step("动作：{参数}")`。
6. **行级操作用行定位**：`self.driver.locator(".el-table__row").filter(has=...)`（参考 `tag_management_page._tag_row_locator`），勾选要限定在目标行的复选输入，不要用表头全选。

## 5. 等待、解析与截图

- 用 `expect(locator).to_be_visible / to_be_hidden / to_have_text / to_have_count` 等条件等待，替代 `time.sleep`；确需防抖用 `wait_for_timeout(300)`。
- 从文案解析数字要容错（`Total 12` → 正则取数字），不要 `text[6:]` 这类硬切片。
- 关键节点截图：`AllureUtil.playwright_screenshots(driver, "描述")`；中间信息 `AllureUtil.allure_step_no(...)`。
- 录屏由 `drivers` 统一处理：每用例独立目录，先关闭 context 完成写入，仅 setup/call 失败时用 `build_seekable_video_html` 生成内嵌 Blob 视频的 HTML 附件；不要改为直接附加 WebM，以免静态报告服务不支持 Range 请求而无法拖动进度条。通过、跳过及仅 teardown 失败的用例不附加视频，原始录屏仍保留在 `screen/`。

## 6. 数据、配置与安全

- 环境数据来自 `ConfigUtil`（`product / backup_linux / backup_windows / proxy / object / target_nfs / local_disk …`），用例通过 `self.backup_linux` 等获取，**不得写死 IP、账号、密码、Token**。
- 凭据不打印、不提交。
- 会改业务环境的用例（备份、角色、通知渠道、标签）在步骤文案中标注副作用。
- 破坏性用例不得默认整套执行。

## 7. 更新用例列表（新增、改名或删除后必做）

```bash
python src/generate_case_list_test.py                       # 更新 caseList.cfg
```

- 检查 `caseList.cfg` 的用例路径、描述、级别分组和数量与当前用例一致，避免 Jenkins 选择失效的用例。

## 8. 本地执行

```bash
python -m pytest src/testcase/xxx_test.py::XxxTest::test_yyy --alluredir=allure-results --clean-alluredir
```

Jenkins 通过构建参数选择用例，由 `run_test.py` 执行，Allure 步骤读取 `allure-results/` 生成报告。

## 9. 提交前自检

- [ ] epic / feature / title 英文、同类内不重复
- [ ] docstring 带 `|levelN`
- [ ] 断言在用例内且带实际值，失败信息键名正确
- [ ] 弹窗、跳转页面/抽屉都先判存在再从容器定位
- [ ] 下拉 / 开关 / 复选使用 `WidgetUtil` 封装，行操作用行定位
- [ ] 表格按表头取值，无写死列下标
- [ ] 无硬等待、无写死地址与凭据
- [ ] 已更新并检查 `caseList.cfg`，相关本地验证通过
