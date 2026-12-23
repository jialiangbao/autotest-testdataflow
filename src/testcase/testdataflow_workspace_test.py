from __future__ import annotations

from uuid import uuid4

import allure

from src.pages.business_pages.testdataflow_cases_page import TestDataFlowCasesPage
from src.pages.business_pages.testdataflow_login_page import TestDataFlowLoginPage
from src.pages.business_pages.testdataflow_projects_page import TestDataFlowProjectsPage
from src.testcase.base_test import BaseTest
from src.utils.config_util import ConfigUtil
from src.utils.testdataflow_api import TestDataFlowApi


@allure.epic("TestDataFlow")
@allure.feature("Workspace")
class TestDataFlowWorkspaceTest(BaseTest):
    @allure.feature("Projects")
    @allure.title("Create and delete a project with verification")
    def test_create_project(self, drivers):
        """Create a unique project and verify its list and detail data before deleting only that project.
        |level1
        """
        config = ConfigUtil()
        suffix = uuid4().hex[:12].upper()
        name = f"{config.get_value('testdataflow', 'project_name_prefix')} {suffix}"
        key = f"{config.get_value('testdataflow', 'project_key_prefix')}{suffix}"
        description = "Created by the TestDataFlow project lifecycle UI test"
        TestDataFlowLoginPage(drivers, config).open_workspace()
        self.api = TestDataFlowApi(drivers, config)
        page = TestDataFlowProjectsPage(drivers, self.url)

        # 1. 查询独立测试数据
        before = page.query_projects(name)
        assert before == [], f"期望无同名项目，实际 {before}"
        # 2. 添加测试项目
        project_id = page.create_project(name, key, description)
        self.api.track_project(project_id)
        # 3. 判断列表数据
        rows = page.query_projects(name)
        assert rows == [name], f"期望项目列表 {[name]}，实际 {rows}"
        # 4. 判断详细数据
        detail = page.get_details(project_id)
        assert detail == {"Name": name, "Key": key, "Description": description}, f"项目详情不一致：{detail}"
        # 5. 删除场景：只删除本次创建的项目并验证
        page.delete_project(project_id)
        remaining = page.query_projects(name)
        assert remaining == [], f"项目删除后仍在列表：{remaining}"

    @allure.feature("Case Repository")
    @allure.title("Create a case with steps and verify its saved details")
    def test_create_case_with_steps(self, drivers):
        """Create a unique project and case and verify saved steps before deleting only the test project.
        |level1
        """
        config = ConfigUtil()
        suffix = uuid4().hex[:12].upper()
        project_name = f"{config.get_value('testdataflow', 'project_name_prefix')} {suffix}"
        project_key = f"{config.get_value('testdataflow', 'project_key_prefix')}{suffix}"
        name = f"{config.get_value('testdataflow', 'case_name_prefix')} {suffix}"
        identifier = f"ui-automation::{suffix.lower()}"
        tag = config.get_value("testdataflow", "case_tag")
        description = "Verify a case with executable steps and expected results"
        TestDataFlowLoginPage(drivers, config).open_workspace()
        self.api = TestDataFlowApi(drivers, config)
        projects = TestDataFlowProjectsPage(drivers, self.url)
        project_id = projects.create_project(project_name, project_key, "Case repository UI test")
        self.api.track_project(project_id)
        page = TestDataFlowCasesPage(drivers, project_id, self.url)

        # 1. 查询独立测试数据
        before = page.query_cases(name)
        assert before == [], f"期望无同名用例，实际 {before}"
        # 2. 添加测试用例
        page.create_case(name, identifier, "TestDataFlowWorkspaceTest", tag, description)
        # 3. 判断列表数据
        row = page.get_case_row(name)
        assert row == {"Name": name, "Identifier": identifier, "Tags": [tag]}, f"用例列表数据不一致：{row}"
        # 4. 判断详细数据
        detail = page.get_details(name)
        expected = {"Name": name, "Description": description, "Steps": [{"Action": "Open the project workspace", "Expected": "The project workspace is displayed"}]}
        assert detail == expected, f"用例详情不一致：{detail}"
        # 5. 删除场景：只删除本次测试项目及其用例并验证
        projects.delete_project(project_id)
        remaining = projects.query_projects(project_name)
        assert remaining == [], f"测试项目删除后仍在列表：{remaining}"
