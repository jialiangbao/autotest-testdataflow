import allure
import pytest

from src.pages.business_pages.testdataflow_cases_page import TestDataFlowCasesPage
from src.testcase.testdataflow_support import FunctionalTest


@allure.epic("TestDataFlow")
@allure.feature("Modules")
class TestDataFlowModulesTest(FunctionalTest):
    @allure.title("Create a root module and a nested child module")
    def test_nested_modules(self, drivers):
        """Create a unique root and child in a private project and verify their saved hierarchy.
        |level1
        """
        api, project = self.start(drivers)
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        root = page.create_folder('Root')
        child = page.create_folder('Child', root['id'])
        _, folders = api.request('GET', f"/api/v1/projects/{project['id']}/folders")
        assert child['parent_id'] == root['id'] and child['path'] == 'Root/Child', f"Module hierarchy differs: {child}"
        assert {item['path'] for item in folders} == {'Root', 'Root/Child'}, f"Saved modules differ: {folders}"

    @allure.title("Persist expanded and collapsed module state")
    def test_module_expansion(self, drivers):
        """Expand a private module then verify its state persists on reload and can be collapsed again.
        |level2
        """
        api, project = self.start(drivers)
        root = api.folder(project['id'], 'Root')
        api.folder(project['id'], 'Child', root['id'])
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        opened = page.toggle_folder(root['id'])
        drivers.reload()
        restored = page.folder_state(root['id'])
        closed = page.toggle_folder(root['id'])
        assert opened == restored == {'Expanded': 'true', 'ChildrenVisible': True}, f"Expansion was not retained: {opened}, {restored}"
        assert closed == {'Expanded': 'false', 'ChildrenVisible': False}, f"Collapse differs: {closed}"

    @allure.title("Filter cases by a nested module")
    def test_nested_module_filter(self, drivers):
        """Filter the nested module of this project and exclude a case from a sibling module.
        |level2
        """
        api, project = self.start(drivers)
        target = api.cases(project['id'], folder='Root/Child')[0]
        api.cases(project['id'], folder='Sibling')
        result = TestDataFlowCasesPage(drivers, project['id'], self.url).select_folder('Root/Child')
        assert result == [target['name']], f"Nested module filtering differs: {result}"

    @allure.title("Reject a duplicate sibling module name")
    def test_duplicate_module(self, drivers):
        """Prepare one private module then reject a second sibling with the same name.
        |level2
        """
        api, project = self.start(drivers)
        api.folder(project['id'], 'Duplicate')
        result = TestDataFlowCasesPage(drivers, project['id'], self.url).create_folder('Duplicate')
        assert result['Status'] == 409 and result['Error'], f"Duplicate module was not rejected: {result}"

    @pytest.mark.parametrize('name,label', [('Invalid/Name', 'containing a slash'), ('Invalid\\Name', 'containing a backslash'), ('__none__', 'using a reserved name')], ids=['slash', 'backslash', 'reserved'])
    @allure.title("Reject an invalid module name {label}")
    def test_invalid_module_name(self, drivers, name, label):
        """Reject one invalid module name within an otherwise empty private project.
        |level2
        """
        api, project = self.start(drivers)
        result = TestDataFlowCasesPage(drivers, project['id'], self.url).create_folder(name)
        _, folders = api.request('GET', f"/api/v1/projects/{project['id']}/folders")
        assert result['Status'] == 422 and folders == [], f"Invalid module was saved: {result}, {folders}"

    @allure.title("Delete a private module subtree while keeping its cases")
    def test_delete_module_keeps_cases(self, drivers):
        """Explicitly delete only the module tree created by this scenario and verify its case moves to unassigned.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'], folder='Root/Child')[0]
        _, folders = api.request('GET', f"/api/v1/projects/{project['id']}/folders")
        root = next(folder for folder in folders if folder['path'] == 'Root')
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        page.delete_folder(root['id'])
        _, result = api.request('GET', f"/api/v1/cases/{case['id']}")
        _, remaining = api.request('GET', f"/api/v1/projects/{project['id']}/folders")
        assert result['folder_id'] is None and result['name'] == case['name'], f"Deleting a module lost its case: {result}"
        assert remaining == [], f"Module descendants remain: {remaining}"

    @allure.title("Cancel deletion of a private module")
    def test_cancel_module_deletion(self, drivers):
        """Cancel deletion of one private module and verify its data remains.
        |level2
        """
        api, project = self.start(drivers)
        folder = api.folder(project['id'], 'Preserved')
        TestDataFlowCasesPage(drivers, project['id'], self.url).delete_folder(folder['id'], accept=False)
        _, remaining = api.request('GET', f"/api/v1/projects/{project['id']}/folders")
        assert [item['id'] for item in remaining] == [folder['id']], f"Cancelled module deletion changed data: {remaining}"
