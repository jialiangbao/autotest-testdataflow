import allure
import pytest

from src.pages.business_pages.testdataflow_cases_page import TestDataFlowCasesPage
from src.testcase.testdataflow_support import FunctionalTest


@allure.epic("TestDataFlow")
@allure.feature("Case Repository")
class TestDataFlowCasesTest(FunctionalTest):
    @pytest.mark.parametrize('automated,label', [(False, 'a manual case'), (True, 'an automated case')], ids=['manual', 'automated'])
    @allure.title("Create {label}")
    def test_create_case_type(self, drivers, automated, label):
        """Create one case in an independent project and verify its persisted execution type and fields.
        |level1
        """
        api, project = self.start(drivers)
        name = self.name('Case type')
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        page.create(name, automated=automated, description='Independent description', preconditions='Dedicated test project')
        result = page.details(name)
        assert result['automated'] == str(automated).lower(), f"Execution type differs: {result}"
        assert result['description'] == 'Independent description' and result['preconditions'] == 'Dedicated test project', f"Saved fields differ: {result}"
        _, cases = api.request('GET', f"/api/v1/projects/{project['id']}/cases")
        assert cases['total'] == 1, f"Expected one isolated case: {cases['total']}"

    @allure.title("Edit all persisted case fields and replace steps")
    def test_edit_case(self, drivers):
        """Prepare one independent case then edit every drawer field including folder and steps.
        |level1
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'])[0]
        folder = api.folder(project['id'], self.name('Module'))
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        name, identifier = self.name('Edited case'), self.name('edited::identifier')
        fields = {'name': name, 'identifier': identifier, 'class': 'EditedClass', 'description': 'Edited description', 'preconditions': 'Edited prerequisites', 'tags': ['edited', 'regression'], 'automated': True, 'priority': 'high', 'source': 'automated', 'folder': folder['path'], 'steps': [('First action', 'First expectation'), ('Second action', 'Second expectation')]}
        page.edit(case['name'], **fields)
        result = page.details(name)
        expected = {**fields, 'tags': 'edited, regression', 'automated': 'true'}
        assert result == expected, f"Persisted edited case differs: {result}"

    @pytest.mark.parametrize('priority', ['high', 'medium', 'low'])
    @allure.title("Persist the case priority as {priority}")
    def test_case_priority(self, drivers, priority):
        """Set one priority on an independently prepared case and verify its saved value.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'])[0]
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        page.edit(case['name'], priority=priority)
        actual = page.details(case['name'])['priority']
        assert actual == priority, f"Expected priority {priority}; got {actual}"

    @pytest.mark.parametrize('source', ['manual', 'automated', 'junit', 'api'])
    @allure.title("Persist the case source as {source}")
    def test_case_source(self, drivers, source):
        """Persist one supported case source without deriving the execution type from its label.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'])[0]
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        page.edit(case['name'], source=source)
        result = page.details(case['name'])
        assert result['source'] == source and result['automated'] == 'false', f"Source or execution type differs: {result}"

    @allure.title("Reorder and remove case steps")
    def test_reorder_and_remove_steps(self, drivers):
        """Reorder the second step of the private case upward and delete its last step.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'], steps=[{'order': i+1, 'action': text, 'expected': text+' expected'} for i, text in enumerate(['A', 'B', 'C'])])[0]
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        page.reorder_steps(case['name'])
        result = page.details(case['name'])['steps']
        assert result == [('B', 'B expected'), ('A', 'A expected')], f"Saved step order differs: {result}"

    @allure.title("Require a case name before saving")
    def test_case_name_required(self, drivers):
        """Attempt an empty name draft in a private project and verify no case is created.
        |level2
        """
        api, project = self.start(drivers)
        error = TestDataFlowCasesPage(drivers, project['id'], self.url).save_error('')
        _, result = api.request('GET', f"/api/v1/projects/{project['id']}/cases")
        assert error and result['total'] == 0, f"Empty-name case was created: {result['total']}"

    @allure.title("Reject a duplicate case identifier")
    def test_duplicate_identifier(self, drivers):
        """Reject a second case with the identifier created by this scenario only.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'])[0]
        error = TestDataFlowCasesPage(drivers, project['id'], self.url).save_error(self.name('Duplicate'), case['identifier'])
        _, result = api.request('GET', f"/api/v1/projects/{project['id']}/cases")
        assert error and result['total'] == 1, f"Duplicate identifier changed the case count: {result['total']}"

    @allure.title("Keep classification tags independent from execution type")
    def test_tags_do_not_change_execution_type(self, drivers):
        """Save automation style tags on a private manual case and verify it remains manual.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'], automated=False)[0]
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        page.edit(case['name'], tags=['automation', 'manual', 'smoke'])
        result = page.details(case['name'])
        assert result['automated'] == 'false' and result['tags'] == 'automation, manual, smoke', f"Tags changed execution type: {result}"

    @pytest.mark.parametrize('method,discard,action', [
        ('close', True, 'discard via close'),
        ('cancel', True, 'discard via cancel'),
        ('escape', True, 'discard via escape'),
        ('backdrop', True, 'discard via backdrop'),
        ('close', False, 'keep editing via close'),
        ('cancel', False, 'keep editing via cancel'),
        ('escape', False, 'keep editing via escape'),
        ('backdrop', False, 'keep editing via backdrop'),
    ], ids=[
        'discard_close', 'discard_cancel', 'discard_escape', 'discard_backdrop',
        'keep_editing_close', 'keep_editing_cancel', 'keep_editing_escape', 'keep_editing_backdrop',
    ])
    @allure.title("Handle unsaved changes and {action}")
    def test_unsaved_changes(self, drivers, method, discard, action):
        """Check an unsaved private case draft through one close gesture without changing saved data.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'], description='Original description')[0]
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        result = page.discard_changes(case['name'], method, discard)
        _, saved = api.request('GET', f"/api/v1/cases/{case['id']}")
        assert result['Visible'] is (not discard), f"Drawer close state differs: {result}"
        assert saved['description'] == 'Original description', "An unsaved draft changed persisted data"
        if not discard:
            assert result['Draft'] == 'Unsaved independent draft', f"Draft was lost: {result}"

    @pytest.mark.parametrize('accept,label', [(True, 'confirmation'), (False, 'cancellation')], ids=['delete', 'cancel'])
    @allure.title("Handle private case deletion with {label}")
    def test_case_deletion(self, drivers, accept, label):
        """Create an isolated case and explicitly confirm or cancel deletion of only that case.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'])[0]
        TestDataFlowCasesPage(drivers, project['id'], self.url).delete_case(case['name'], accept)
        status, _ = api.request('GET', f"/api/v1/cases/{case['id']}")
        assert status == (404 if accept else 200), f"Case deletion differs: HTTP {status}"

    @pytest.mark.parametrize('field,label', [('name', 'name'), ('identifier', 'identifier'), ('class_name', 'class name')], ids=['name', 'identifier', 'class_name'])
    @allure.title("Search cases by {label}")
    def test_case_search(self, drivers, field, label):
        """Find one private case by a unique value while excluding another case in the same private project.
        |level2
        """
        api, project = self.start(drivers)
        case = api.cases(project['id'], class_name=self.name('UniqueClass'))[0]
        api.cases(project['id'])
        result = TestDataFlowCasesPage(drivers, project['id'], self.url).filter_cases(q=case[field])
        assert result == [case['name']], f"Case search differs: {result}"

    @pytest.mark.parametrize('automated,label', [('', 'any'), ('true', 'automated'), ('false', 'manual')], ids=['all', 'automated', 'manual'])
    @allure.title("Filter cases for {label} execution type")
    def test_execution_type_filter(self, drivers, automated, label):
        """Prepare manual and automated cases privately and verify one execution type selection.
        |level2
        """
        api, project = self.start(drivers)
        manual = api.cases(project['id'], automated=False)[0]
        auto = api.cases(project['id'], automated=True)[0]
        result = TestDataFlowCasesPage(drivers, project['id'], self.url).filter_cases(automated=automated)
        expected = [auto['name']] if automated == 'true' else [manual['name']] if automated == 'false' else [manual['name'], auto['name']]
        assert set(result) == set(expected), f"Execution-type filtering differs: {result}"

    @allure.title("Combine module tag and execution type filters")
    def test_combined_filters(self, drivers):
        """Combine all three filters within an isolated project and exclude each independently mismatched case.
        |level1
        """
        api, project = self.start(drivers)
        wanted = api.cases(project['id'], folder='Target', tags=['smoke'], automated=True)[0]
        api.cases(project['id'], folder='Target', tags=['smoke'], automated=False)
        api.cases(project['id'], folder='Other', tags=['smoke'], automated=True)
        api.cases(project['id'], folder='Target', tags=['other'], automated=True)
        result = TestDataFlowCasesPage(drivers, project['id'], self.url).filter_cases(tag='smoke', automated='true', folder='Target')
        assert result == [wanted['name']], f"Combined filters differ: {result}"

    @allure.title("Clear case filters without losing private project data")
    def test_clear_case_filters(self, drivers):
        """Apply and clear filters in an independent project with two cases.
        |level2
        """
        api, project = self.start(drivers)
        cases = api.cases(project['id'], count=2, tags=['smoke'])
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        page.filter_cases(q=cases[0]['name'], tag='smoke')
        result = page.clear_filters()
        assert set(result) == {case['name'] for case in cases}, f"Cleared filter data differs: {result}"

    @pytest.mark.parametrize('size', [10, 20, 30, 50, 100])
    @allure.title("Set the case page size to {size}")
    def test_case_page_size(self, drivers, size):
        """Change one supported case page size in a private repository with eleven cases.
        |level2
        """
        api, project = self.start(drivers)
        api.cases(project['id'], count=11)
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        page.page_size(size)
        state, rows = page.pagination(), page.query_cases()
        assert state['Size'] == str(size) and len(rows) == min(11, size), f"Case page size differs: {state}, rows={len(rows)}"

    @allure.title("Navigate case pages with the default ten row limit")
    def test_case_pagination(self, drivers):
        """Navigate forward and backward through only the eleven cases prepared by this scenario.
        |level2
        """
        api, project = self.start(drivers)
        cases = api.cases(project['id'], count=11)
        page = TestDataFlowCasesPage(drivers, project['id'], self.url)
        first = page.query_cases()
        page.turn_page('Next')
        second = page.query_cases()
        page.turn_page('Previous')
        back = page.query_cases()
        assert len(first) == 10 and len(second) == 1 and back == first, f"Pagination sizes differ: {len(first)}, {len(second)}"
        assert set(first + second) == {case['name'] for case in cases}, "Case pagination lost or duplicated data"
