import allure
import pytest

from src.pages.business_pages.testdataflow_projects_page import TestDataFlowProjectsPage
from src.testcase.testdataflow_support import FunctionalTest


@allure.epic("TestDataFlow")
@allure.feature("Projects and Overview")
class TestDataFlowProjectsTest(FunctionalTest):
    @allure.title("Create a project with an automatically generated key")
    def test_generated_project_key(self, drivers):
        """Create a uniquely named project with no key and verify the saved generated key.
        |level2
        """
        api, _ = self.start(drivers, project=False)
        page = TestDataFlowProjectsPage(drivers, self.url)
        name = self.name("Generated key")
        project_id = page.create_project(name)
        api.track_project(project_id)
        result = page.get_details(project_id)
        assert result["Name"] == name and result["Key"], f"Generated project data differs: {result}"

    @allure.title("Edit project details while keeping its key immutable")
    def test_edit_project(self, drivers):
        """Prepare an independent project and edit its name and description without changing its key.
        |level1
        """
        _, project = self.start(drivers)
        name = self.name("Edited project")
        result = TestDataFlowProjectsPage(drivers, self.url).edit_project(project['id'], name, "Updated description")
        expected = {"Name": name, "Key": project['key'], "Description": "Updated description", "KeyDisabled": True}
        assert result == expected, f"Project edit differs: {result}"

    @allure.title("Cancel editing a project without persisting changes")
    def test_cancel_project_edit(self, drivers):
        """Cancel editing only the project created by this scenario and verify all original fields remain.
        |level2
        """
        _, project = self.start(drivers)
        result = TestDataFlowProjectsPage(drivers, self.url).edit_project(project['id'], self.name(), "Unsaved", save=False)
        assert result["Name"] == project['name'] and result["Description"] == project['description'], f"Cancelled changes persisted: {result}"

    @allure.title("Reject a duplicate project key")
    def test_duplicate_project_key(self, drivers):
        """Prepare a unique project then reject another project using its exact key.
        |level2
        """
        api, project = self.start(drivers)
        name = self.name("Duplicate key")
        error = TestDataFlowProjectsPage(drivers, self.url).create_error(name, project['key'])
        _, projects = api.request('GET', '/api/v1/projects')
        assert error and not any(item['name'] == name for item in projects), "Duplicate key unexpectedly created a project"

    @allure.title("Require a project name")
    def test_project_name_required(self, drivers):
        """Verify native required field validation without creating an unnamed project.
        |level2
        """
        self.start(drivers, project=False)
        missing = TestDataFlowProjectsPage(drivers, self.url).missing_name()
        assert missing is True, f"Expected a required project name; actual {missing}"

    @allure.title("Cancel creating a project")
    def test_cancel_project_creation(self, drivers):
        """Fill a uniquely named project draft then cancel and verify no matching project exists.
        |level2
        """
        self.start(drivers, project=False)
        remaining = TestDataFlowProjectsPage(drivers, self.url).cancel_creation(self.name("Cancelled project"))
        assert remaining == [], f"Cancelled project exists: {remaining}"

    @pytest.mark.parametrize("field", ['name', 'key', 'description'])
    @allure.title("Find an independent project by {field}")
    def test_project_search(self, drivers, field):
        """Search only the uniquely identifiable project created by this scenario and verify the matched name.
        |level2
        """
        api, project = self.start(drivers)
        if field == 'description':
            project[field] = self.name('Search description')
            status, _ = api.request('PATCH', f"/api/v1/projects/{project['id']}", {'description': project[field]})
            assert status == 200, f"Failed to prepare search description: HTTP {status}"
        rows = TestDataFlowProjectsPage(drivers, self.url).query_projects(project[field].lower())
        assert rows == [project['name']], f"Project search differs: {rows}"

    @allure.title("Keep a project when deletion is cancelled")
    def test_cancel_project_deletion(self, drivers):
        """Cancel deletion of the project created by this scenario and verify it still exists.
        |level2
        """
        api, project = self.start(drivers)
        TestDataFlowProjectsPage(drivers, self.url).delete_project(project['id'], accept=False)
        status, result = api.request('GET', f"/api/v1/projects/{project['id']}")
        assert status == 200 and result['name'] == project['name'], f"Cancelled deletion changed the project: HTTP {status}"

    @allure.title("Delete only an owned project and cascade its test data")
    def test_delete_project_with_children(self, drivers):
        """Create private project data then explicitly delete only that project and verify its children are gone.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'])[0]
        run = api.run(project['id'])
        api.results(run['id'], ['passed'])
        TestDataFlowProjectsPage(drivers, self.url).delete_project(project['id'])
        statuses = [api.request('GET', path)[0] for path in [f"/api/v1/projects/{project['id']}", f"/api/v1/cases/{case['id']}", f"/api/v1/runs/{run['id']}"]]
        assert statuses == [404, 404, 404], f"Project cascade differs: {statuses}"

    @allure.title("Count manual and automated cases in the project overview")
    def test_project_overview_counts(self, drivers):
        """Prepare only the manual and automated cases for this project plus a mixed result run and verify counts and the rate excluding skipped results.
        |level1
        """
        api, project = self.start(drivers)
        api.cases(project['id'], count=2, automated=True)
        api.cases(project['id'], automated=False)
        run = api.run(project['id'])
        api.results(run['id'], ['passed', 'failed', 'skipped'])
        result = TestDataFlowProjectsPage(drivers, self.url).overview(project['id'])
        expected = {'Total cases': '3', 'Automated test cases': '2', 'Manual test cases': '1', 'Test runs': '1', 'Latest pass rate': '50.0%'}
        assert result == expected, f"Overview counts differ: {result}"

    @allure.title("Show only the five most recent project runs")
    def test_overview_recent_runs(self, drivers):
        """Prepare six unique runs in a new project and verify only its latest five appear.
        |level2
        """
        api, project = self.start(drivers)
        runs = [api.run(project['id']) for _ in range(6)]
        result = TestDataFlowProjectsPage(drivers, self.url).recent_runs(project['id'])
        expected = [run['name'] for run in reversed(runs[1:])]
        assert result == expected, f"Recent runs differ: {result}"
