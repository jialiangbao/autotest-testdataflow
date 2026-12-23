import allure
import pytest

from src.testcase.testdataflow_support import FunctionalTest
from src.utils.testdataflow_api import TestDataFlowApi, junit_report


@allure.epic('TestDataFlow')
@allure.feature('External API and Result Identity')
class TestDataFlowApiTest(FunctionalTest):
    @allure.title('Synchronize case metadata idempotently by identifier')
    def test_bulk_case_upsert(self, drivers):
        """Synchronize then update one private case by identifier without creating a duplicate.
        |level1
        """
        api, project = self.start(drivers)
        payload = {'cases': [{'name': self.name('Code case'), 'identifier': 'code::stable', 'automated': True, 'source': 'automated', 'folder': 'Code/Smoke', 'steps': [{'order': 1, 'action': 'Execute', 'expected': 'Pass'}]}]}
        first = api.create(f"/api/v1/projects/{project['id']}/cases/bulk", payload)
        payload['cases'][0]['description'] = 'Updated code description'
        second = api.create(f"/api/v1/projects/{project['id']}/cases/bulk", payload)
        _, cases = api.request('GET', f"/api/v1/projects/{project['id']}/cases")
        assert (first['created'], second['created'], second['updated'], cases['total']) == (1, 0, 1, 1), f"Bulk synchronization duplicated data: {first}, {second}"
        assert first['ids'] == second['ids'] and cases['items'][0]['description'] == 'Updated code description', 'Bulk update changed case identity or lost metadata'

    @allure.title('Scope case identifiers to their project')
    def test_project_case_isolation(self, drivers):
        """Use the same identifier in two independently created projects and verify their cases stay separate.
        |level2
        """
        api, first_project = self.start(drivers)
        second_project = api.project()
        first = api.cases(first_project['id'], identifier='same::identifier')[0]
        second = api.cases(second_project['id'], identifier='same::identifier')[0]
        _, items = api.request('GET', f"/api/v1/projects/{first_project['id']}/cases")
        assert first['id'] != second['id'] and [case['id'] for case in items['items']] == [first['id']], f"Project case boundaries differ: {items}"

    @allure.title('Reject a case folder belonging to a different project')
    def test_cross_project_folder(self, drivers):
        """Reject only the foreign folder ID created by this scenario without creating a case in the target project.
        |level2
        """
        api, project = self.start(drivers)
        other = api.project()
        folder = api.folder(other['id'], 'Foreign')
        status, _ = api.request('POST', f"/api/v1/projects/{project['id']}/cases", {'name': self.name('Rejected case'), 'folder_id': folder['id']})
        _, cases = api.request('GET', f"/api/v1/projects/{project['id']}/cases")
        assert status == 400 and cases['total'] == 0, f"Foreign folder accepted: HTTP {status}"

    @allure.title('Reject run selections from another project')
    def test_cross_project_case_selection(self, drivers):
        """Reject a manual run selecting a case from another private project.
        |level2
        """
        api, project = self.start(drivers)
        other = api.project()
        case = api.cases(other['id'])[0]
        status, _ = api.request('POST', f"/api/v1/projects/{project['id']}/runs", {'name': self.name('Rejected run'), 'selected_case_ids': [case['id']]})
        _, runs = api.request('GET', f"/api/v1/projects/{project['id']}/runs")
        assert status == 400 and runs['total'] == 0, f"Foreign case selection accepted: HTTP {status}"

    @allure.title('Deduplicate and update a manual run selection snapshot')
    def test_update_selected_cases(self, drivers):
        """Update the selected IDs of the private run without creating duplicate snapshot entries.
        |level2
        """
        api, project = self.start(drivers)
        cases = api.cases(project['id'], count=2)
        run = api.run(project['id'], selected_case_ids=[])
        status, result = api.request('PATCH', f"/api/v1/runs/{run['id']}", {'selected_case_ids': [cases[0]['id'], cases[0]['id'], cases[1]['id']]})
        assert status == 200 and result['metadata']['selected_case_ids'] == [case['id'] for case in cases], f"Selection snapshot differs: HTTP {status}"

    @allure.title('Upsert a result by node identity without duplicate rows')
    def test_result_upsert(self, drivers):
        """Push the same private node twice and verify the second status updates its existing result.
        |level1
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        first = api.create(f"/api/v1/runs/{run['id']}/results", [{'name': 'same result', 'node_id': 'stable::node', 'status': 'failed'}])
        second = api.create(f"/api/v1/runs/{run['id']}/results", [{'name': 'same result', 'node_id': 'stable::node', 'status': 'passed'}])
        _, results = api.request('GET', f"/api/v1/runs/{run['id']}/results")
        assert first['imported'] == second['updated'] == results['total'] == 1, f"Repeated node duplicated results: {first}, {second}"
        assert results['items'][0]['status'] == 'passed', f"Latest result status was not saved: {results}"

    @allure.title('Preserve distinct iterations of the same node')
    def test_result_iterations(self, drivers):
        """Push two iterations of one private node and preserve both result identities.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        api.create(f"/api/v1/runs/{run['id']}/results", [{'name': 'iterated result', 'node_id': 'iterated::node', 'iteration': i, 'status': 'passed'} for i in (0, 1)])
        _, results = api.request('GET', f"/api/v1/runs/{run['id']}/results")
        assert results['total'] == 2 and {row['iteration'] for row in results['items']} == {0, 1}, f"Result iterations were merged: {results}"

    @allure.title('Complete a private run through the API')
    def test_complete_run(self, drivers):
        """Explicitly complete only the empty run for this scenario without inventing any test results.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        status, result = api.request('POST', f"/api/v1/runs/{run['id']}/complete")
        assert status == 200 and result['status'] == 'COMPLETED' and result['completed_at'], f"Run completion differs: {result}"
        assert result['result_count'] == 0, 'Completing an empty run fabricated results'

    @allure.title('Persist run metadata independently from case mappings')
    def test_run_metadata(self, drivers):
        """Persist version and source metadata for the private run using the external update API.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        metadata = {'product_version': '1.2.3', 'source': 'isolated-functional-test'}
        status, result = api.request('PATCH', f"/api/v1/runs/{run['id']}", {'metadata': metadata})
        assert status == 200 and result['metadata'] == metadata, f"Saved run metadata differs: {result}"

    @pytest.mark.parametrize('resource', ['cases', 'runs'])
    @allure.title('Page the external project {resource} API')
    def test_collection_limit_offset(self, drivers, resource):
        """Verify limit and offset return disjoint pages from exactly three privately created records.
        |level2
        """
        api, project = self.start(drivers)
        if resource == 'cases':
            api.cases(project['id'], count=3)
        else:
            for _ in range(3):
                api.run(project['id'])
        _, first = api.request('GET', f"/api/v1/projects/{project['id']}/{resource}?limit=2")
        _, second = api.request('GET', f"/api/v1/projects/{project['id']}/{resource}?limit=2&offset=2")
        assert first['total'] == second['total'] == 3 and len(first['items']) == 2 and len(second['items']) == 1, f"API pagination counts differ: {first['total']}, {second['total']}"
        assert not {item['id'] for item in first['items']} & {item['id'] for item in second['items']}, 'API pagination overlaps'

    @allure.title('Page and filter the external result API')
    def test_result_api_filtering(self, drivers):
        """Query one private result by status and node identity and verify response pagination.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        api.results(run['id'], ['passed', 'failed', 'skipped'])
        status, result = api.request('GET', f"/api/v1/runs/{run['id']}/results?status=failed&q=result_1&limit=1&offset=0")
        assert status == 200 and result['total'] == 1 and result['items'][0]['status'] == 'failed', f"Result query differs: {result}"

    @pytest.mark.parametrize('payload,expected,label', [([], 400, 'an empty result payload'), ([{'name': 'Invalid status', 'status': 'unknown'}], 422, 'a result payload with an invalid status')], ids=['empty', 'invalid_status'])
    @allure.title('Reject {label}')
    def test_invalid_result_payload(self, drivers, payload, expected, label):
        """Reject one invalid payload without changing the empty private run.
        |level2
        """
        api, project = self.start(drivers)
        run = api.run(project['id'])
        status, _ = api.request('POST', f"/api/v1/runs/{run['id']}/results", payload)
        _, result = api.request('GET', f"/api/v1/runs/{run['id']}")
        assert status == expected and result['result_count'] == 0, f"Invalid result payload changed data: HTTP {status}"

    @allure.title('Reject appending JUnit into a different project run')
    def test_cross_project_junit_append(self, drivers):
        """Use two private projects to verify an import cannot target a run from the other project.
        |level2
        """
        api, project = self.start(drivers)
        other = api.project()
        run = api.run(other['id'])
        status, _ = api.request('POST', f"/api/v1/projects/{project['id']}/runs/import", multipart={'files': {'name': 'junit.xml', 'mimeType': 'application/xml', 'buffer': junit_report()}, 'run_id': str(run['id'])})
        _, result = api.request('GET', f"/api/v1/runs/{run['id']}")
        assert status == 400 and result['result_count'] == 0, f"Foreign run import changed data: HTTP {status}"

    @pytest.mark.parametrize('metadata,label', [('[]', 'metadata that is not an object'), ('{broken', 'malformed metadata')], ids=['not_object', 'malformed'])
    @allure.title('Reject {label} in JUnit import')
    def test_invalid_import_metadata(self, drivers, metadata, label):
        """Reject invalid import metadata without creating a run in the private project.
        |level2
        """
        api, project = self.start(drivers)
        status, _ = api.request('POST', f"/api/v1/projects/{project['id']}/runs/import", multipart={'files': {'name': 'junit.xml', 'mimeType': 'application/xml', 'buffer': junit_report()}, 'name': self.name('Rejected import'), 'metadata': metadata})
        _, runs = api.request('GET', f"/api/v1/projects/{project['id']}/runs")
        assert status == 400 and runs['total'] == 0, f"Invalid metadata created a run: HTTP {status}"

    @allure.title('Protect external project data from an anonymous session')
    def test_anonymous_api(self, drivers):
        """Request project data from a fresh unauthenticated browser context without logging in.
        |level2
        """
        status, result = TestDataFlowApi(drivers).request('GET', '/api/v1/projects')
        assert status == 401 and result['detail'] == 'Not authenticated', f"Anonymous API request was not rejected: HTTP {status}"
