from __future__ import annotations

from urllib.parse import urljoin
from uuid import uuid4

import allure
from playwright.sync_api import Error as PlaywrightError

from src.utils.config_util import ConfigUtil


def unique_name(prefix):
    return f"{prefix} {uuid4().hex[:12]}"


class TestDataFlowApi:
    def __init__(self, page, config=None):
        self.page = page
        self.config = config or ConfigUtil()
        self.base_url = self.config.get_value("product", "url").rstrip("/") + "/"
        self._created_project_ids = []

    def request(self, method, path, data=None, headers=None, multipart=None):
        options = {"method": method}
        if data is not None:
            options["data"] = data
        if headers is not None:
            options["headers"] = headers
        if multipart is not None:
            options["multipart"] = multipart
        try:
            response = self.page.request.fetch(urljoin(self.base_url, path.lstrip("/")), **options)
        except PlaywrightError:
            raise RuntimeError(f"Product request could not complete: {method} {path}") from None
        body = response.json() if "application/json" in response.headers.get("content-type", "") else response.text()
        return response.status, body

    def create(self, path, data):
        status, body = self.request("POST", path, data)
        if status not in (200, 201):
            raise RuntimeError(f"Test data preparation failed: HTTP {status} POST {path}")
        return body

    def track_project(self, project_id):
        if project_id is not None and project_id not in self._created_project_ids:
            self._created_project_ids.append(project_id)

    @allure.step("准备独立项目（副作用：仅创建本用例的唯一项目）")
    def project(self):
        suffix = uuid4().hex[:12].upper()
        project = self.create("/api/v1/projects", {
            "name": f"{self.config.get_value('testdataflow', 'project_name_prefix') or 'UI Automation Project'} {suffix}",
            "key": f"{self.config.get_value('testdataflow', 'project_key_prefix') or 'UIAUTO'}{suffix}",
            "description": "Isolated data for one repeatable automation scenario",
        })
        self.track_project(project.get("id"))
        return project

    @allure.step("清理本用例创建的项目")
    def cleanup_projects(self):
        errors = []
        while self._created_project_ids:
            project_id = self._created_project_ids.pop()
            status, _ = self.request("DELETE", f"/api/v1/projects/{project_id}")
            if status not in (200, 204, 404):
                errors.append(f"project {project_id}: HTTP {status}")
        if errors:
            raise RuntimeError("Test project cleanup failed: " + ", ".join(errors))

    @allure.step("准备当前项目的独立用例数据")
    def cases(self, project_id, count=1, **fields):
        cases = [{"name": unique_name("Independent case"), "identifier": "automation::" + uuid4().hex, **fields} for _ in range(count)]
        result = self.create(f"/api/v1/projects/{project_id}/cases/bulk", {"cases": cases})
        return [{**case, "id": case_id} for case, case_id in zip(cases, result["ids"], strict=True)]

    @allure.step("准备当前项目的独立模块：{name}")
    def folder(self, project_id, name, parent_id=None):
        return self.create(f"/api/v1/projects/{project_id}/folders", {"name": name, "parent_id": parent_id})

    @allure.step("准备当前项目的独立测试运行")
    def run(self, project_id, **fields):
        return self.create(f"/api/v1/projects/{project_id}/runs", {"name": unique_name("Independent run"), **fields})

    @allure.step("向本用例运行写入结果（副作用：仅修改当前运行）")
    def results(self, run_id, statuses):
        return self.create(f"/api/v1/runs/{run_id}/results", [{
            "name": f"result_{index}_{status}", "class_name": "IndependentResults",
            "node_id": f"automation::result_{index}", "status": status, "duration_ms": 100,
            "message": f"{status} message", "content": "Result stack detail" if status == "failed" else None,
            "system_out": "Captured standard output", "system_err": "Captured standard error",
        } for index, status in enumerate(statuses)])


def junit_report(name="unregistered_result", status="passed", node_id=None, iteration=0):
    from xml.etree.ElementTree import Element, SubElement, tostring

    suite = Element("testsuite", name="IndependentSuite")
    case = SubElement(suite, "testcase", name=name, classname="IndependentJUnit", time="0.125")
    properties = SubElement(case, "properties")
    if node_id:
        SubElement(properties, "property", name="pytest_nodeid", value=node_id)
    SubElement(properties, "property", name="iteration", value=str(iteration))
    if status != "passed":
        SubElement(case, {"failed": "failure", "error": "error", "skipped": "skipped"}[status], message=f"{status} message").text = "Independent JUnit detail"
    SubElement(case, "system-out").text = "Independent output"
    return tostring(suite, encoding="utf-8")
