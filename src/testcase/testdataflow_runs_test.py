import allure
import pytest

from src.pages.business_pages.testdataflow_runs_page import TestDataFlowRunsPage
from src.testcase.testdataflow_support import FunctionalTest
from src.utils.testdataflow_api import junit_report


@allure.epic("TestDataFlow")
@allure.feature("Test Runs and JUnit")
class TestDataFlowRunsTest(FunctionalTest):
    @pytest.mark.parametrize('selection,label', [('all', 'all cases'), ('subset', 'a subset of cases'), ('none', 'no cases')], ids=['all', 'subset', 'none'])
    @allure.title("Create a manual run selecting {label}")
    def test_manual_run_selection(self, drivers, selection, label):
        """Prepare private manual and automated cases and create a run with an independent selection.
        |level1
        """
        api, project = self.start(drivers)
        cases = api.cases(project['id'], count=2, automated=False) + api.cases(project['id'], automated=True)
        selected = None if selection == 'all' else [cases[0]['id']] if selection == 'subset' else []
        page = TestDataFlowRunsPage(drivers, project['id'], self.url)
        run_id = page.create_run(self.name('Manual run'), selected, note='Independent manual selection')
        _, result = api.request('GET', f'/api/v1/runs/{run_id}')
        expected = [case['id'] for case in cases] if selected is None else selected
        assert set(result['metadata']['selected_case_ids']) == set(expected), f"Selected case IDs differ: {result['metadata']}"
        assert len(page.selected_cases()) == len(expected), f"Selected-case display differs: {page.selected_cases()}"
        assert result['run_type'] == 'MANUAL' and result['note'] == 'Independent manual selection', f"Run fields differ: {result}"

    @allure.title("Create an empty run in an empty private project")
    def test_empty_manual_run(self, drivers):
        """Create a run without registered cases and verify no result or mapping is fabricated.
        |level2
        """
        api, project = self.start(drivers)
        run_id = TestDataFlowRunsPage(drivers, project['id'], self.url).create_run(self.name('Empty run'))
        _, result = api.request('GET', f'/api/v1/runs/{run_id}')
        assert result['result_count'] == 0 and result['metadata']['selected_case_ids'] == [], f"Empty run contains unexpected data: {result}"

    @pytest.mark.parametrize('mode,label', [('clear', 'clear'), ('all', 'select all')], ids=['clear', 'all'])
    @allure.title("Use the {label} selection control in the run case picker")
    def test_case_picker_controls(self, drivers, mode, label):
        """Search private cases and verify the explicit clear or select all control.
        |level2
        """
        api, project = self.start(drivers)
        cases = api.cases(project['id'], count=2)
        result = TestDataFlowRunsPage(drivers, project['id'], self.url).picker(q=cases[0]['name'], mode=mode)
        assert result['Visible'] == [cases[0]['name']], f"Case picker search differs: {result}"
        assert set(result['Selected']) == (set() if mode == 'clear' else {case['id'] for case in cases}), f"Case picker selection differs: {result}"

    @allure.title("Cancel creation of a manual run")
    def test_cancel_run_creation(self, drivers):
        """Cancel a uniquely named run draft without creating any private project run.
        |level2
        """
        api, project = self.start(drivers)
        result = TestDataFlowRunsPage(drivers, project['id'], self.url).cancel_creation(self.name('Cancelled run'))
        _, runs = api.request('GET', f"/api/v1/projects/{project['id']}/runs")
        assert result == [] and runs['total'] == 0, f"Cancelled run exists: {result}"

    @allure.title("Edit run name note and report link")
    def test_edit_run(self, drivers):
        """Edit only the run created by this scenario and verify its display and saved report link.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        name, link = self.name('Edited run'), self.url.rstrip('/')+'/health'
        result = TestDataFlowRunsPage(drivers, project['id'], self.url).edit_run(run['id'], name, 'Edited note', link)
        assert result['Name'] == name and 'Edited note' in result['Info'] and link in result['Links'], f"Edited run differs: {result}"

    @pytest.mark.parametrize('accept,label', [(True, 'confirmation'), (False, 'cancellation')], ids=['delete', 'cancel'])
    @allure.title("Handle private run deletion with {label}")
    def test_run_deletion(self, drivers, accept, label):
        """Create a run with results then explicitly delete or preserve only that run.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        api.results(run['id'], ['passed'])
        TestDataFlowRunsPage(drivers, project['id'], self.url).delete_run(run['id'], accept)
        status, _ = api.request('GET', f"/api/v1/runs/{run['id']}")
        assert status == (404 if accept else 200), f"Run deletion differs: HTTP {status}"

    @allure.title("Import JUnit results without registering cases or mappings")
    def test_import_unregistered_junit(self, drivers):
        """Import a private unregistered JUnit result and verify no case library record is required or created.
        |level1
        """
        api, project = self.start(drivers)
        page = TestDataFlowRunsPage(drivers, project['id'], self.url)
        result = page.import_report(self.name('JUnit import'), [('junit.xml', junit_report(node_id='unregistered::node'))])
        _, cases = api.request('GET', f"/api/v1/projects/{project['id']}/cases")
        _, rows = api.request('GET', f"/api/v1/runs/{result['run_id']}/results")
        assert result['total'] == 1 and cases['total'] == 0, f"Import unexpectedly depended on registered cases: {result}, cases={cases['total']}"
        assert rows['items'][0]['node_id'] == 'unregistered::node' and rows['items'][0]['duration_ms'] == 125, f"Imported identity or duration differs: {rows}"

    @allure.title("Append a report to an existing private run without duplication")
    def test_append_junit(self, drivers):
        """Import and then append the same node with a changed status to the private run.
        |level2
        """
        api, project = self.start(drivers)
        page = TestDataFlowRunsPage(drivers, project['id'], self.url)
        first = page.import_report(self.name('Append report'), [('first.xml', junit_report(node_id='repeatable::node'))])
        second = page.import_report('', [('second.xml', junit_report(status='failed', node_id='repeatable::node'))], first['run_id'])
        _, results = api.request('GET', f"/api/v1/runs/{first['run_id']}/results")
        assert second['run_id'] == first['run_id'] and second['total'] == results['total'] == 1, f"Appending duplicated a result: {second}"
        assert results['items'][0]['status'] == 'failed', f"Updated result status differs: {results}"

    @allure.title("Import multiple JUnit XML files in one operation")
    def test_multiple_junit_files(self, drivers):
        """Import two private report files with distinct nodes into one new run.
        |level2
        """
        api, project = self.start(drivers)
        reports = [('first.xml', junit_report('first', node_id='multi::first')), ('second.xml', junit_report('second', status='skipped', node_id='multi::second'))]
        result = TestDataFlowRunsPage(drivers, project['id'], self.url).import_report(self.name('Multiple files'), reports)
        assert result['total'] == 2 and result['summary']['skipped'] == 1, f"Multi-file import differs: {result}"

    @allure.title("Reject malformed JUnit without creating a run")
    def test_invalid_junit(self, drivers):
        """Upload one malformed XML document to a private project and preserve the empty run list.
        |level2
        """
        api, project = self.start(drivers)
        result = TestDataFlowRunsPage(drivers, project['id'], self.url).import_report(self.name('Invalid XML'), [('invalid.xml', b'<broken')])
        _, runs = api.request('GET', f"/api/v1/projects/{project['id']}/runs")
        assert result['Status'] == 400 and result['Error'] and runs['total'] == 0, f"Invalid XML changed run data: {result}"

    @allure.title("Exclude skipped results from pass rate calculations")
    def test_result_summary(self, drivers):
        """Verify all four result counters and the pass rate excluding skipped results using only one private mixed run.
        |level1
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        api.results(run['id'], ['passed', 'failed', 'error', 'skipped'])
        result = TestDataFlowRunsPage(drivers, project['id'], self.url).summary(run['id'])
        expected = {'Total results': '4', 'Passed': '1', 'Failed': '1', 'Error': '1', 'Skipped': '1', 'Pass rate': '33.33%'}
        assert result == expected, f"Run summary differs: {result}"

    @pytest.mark.parametrize('statuses,label', [([], 'empty results'), (['skipped'], 'all skipped results')], ids=['empty', 'all_skipped'])
    @allure.title("Display a valid pass rate for {label}")
    def test_zero_denominator_rate(self, drivers, statuses, label):
        """Verify an empty or all skipped private run does not display a 100 percent pass rate.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        if statuses:
            api.results(run['id'], statuses)
        result = TestDataFlowRunsPage(drivers, project['id'], self.url).summary(run['id'])
        assert result['Pass rate'] == '0.0%', f"Zero-denominator rate differs: {result}"

    @pytest.mark.parametrize('status,label', [('passed', 'Passed'), ('failed', 'Failed'), ('error', 'Error'), ('skipped', 'Skipped')], ids=['passed', 'failed', 'error', 'skipped'])
    @allure.title("Show only {status} results")
    def test_result_status_filter(self, drivers, status, label):
        """Select one result status tab in a private run with all four statuses.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        api.results(run['id'], ['passed', 'failed', 'error', 'skipped'])
        rows = TestDataFlowRunsPage(drivers, project['id'], self.url).filter_status(run['id'], status)
        assert len(rows) == 1 and rows[0]['Status'] == label, f"Result status filtering differs: {rows}"

    @allure.title("Search results and expand raw failure details")
    def test_search_and_result_details(self, drivers):
        """Search a private result by node ID and verify its saved failure output is inspectable.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        api.results(run['id'], ['passed', 'failed'])
        page = TestDataFlowRunsPage(drivers, project['id'], self.url)
        rows = page.search_results(run['id'], 'automation::result_1')
        text = page.result_details('result_1_failed')
        assert len(rows) == 1 and 'result_1_failed' in rows[0]['Test case'], f"Result search differs: {rows}"
        assert 'Result stack detail' in text and 'Captured standard output' in text and 'Captured standard error' in text, f"Failure details are incomplete: {text}"

    @allure.title("Search private test runs by their names")
    def test_run_search(self, drivers):
        """Search one uniquely named run among two runs created by this scenario.
        |level2
        """
        api, project = self.start(drivers)
        wanted = api.run(project['id'])
        api.run(project['id'])
        result = TestDataFlowRunsPage(drivers, project['id'], self.url).search(wanted['name'])
        assert result == [wanted['name']], f"Run search differs: {result}"

    @pytest.mark.parametrize('size', [5, 10, 20, 30, 50, 100])
    @allure.title("Set the run page size to {size}")
    def test_run_page_size(self, drivers, size):
        """Change one supported run page size in an independently prepared project with six runs.
        |level2
        """
        api, project = self.start(drivers)
        for _ in range(6):
            api.run(project['id'])
        page = TestDataFlowRunsPage(drivers, project['id'], self.url)
        page.page_size(size)
        state, names = page.pagination(), page.names()
        assert state['Size'] == str(size) and len(names) == min(size, 6), f"Run page size differs: {state}, rows={len(names)}"

    @allure.title("Navigate runs using the default five run page size")
    def test_run_pagination(self, drivers):
        """Navigate two pages containing only the six private runs created by this scenario.
        |level2
        """
        api, project = self.start(drivers)
        runs = [api.run(project['id']) for _ in range(6)]
        page = TestDataFlowRunsPage(drivers, project['id'], self.url)
        first = page.names()
        page.turn_page('Next')
        second = page.names()
        page.turn_page('Previous')
        assert len(first) == 5 and len(second) == 1 and page.names() == first, f"Run pagination sizes differ: {len(first)}, {len(second)}"
        assert set(first + second) == {run['name'] for run in runs}, "Run pagination lost or duplicated data"

    @allure.title("Navigate more than one hundred result rows")
    def test_result_pagination(self, drivers):
        """Navigate two result pages using 101 results belonging only to the private run created by this scenario.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        api.results(run['id'], ['passed'] * 101)
        page = TestDataFlowRunsPage(drivers, project['id'], self.url)
        page.show(run['id'])
        first = page.results()
        page.turn_page('Next')
        second = page.results()
        assert len(first) == 100 and len(second) == 1, f"Result pagination differs: {len(first)}, {len(second)}"
