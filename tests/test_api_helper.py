from types import SimpleNamespace

import pytest
from playwright.sync_api import Error as PlaywrightError

from src.pages.business_pages.testdataflow_login_page import fill_password
from src.utils.testdataflow_api import TestDataFlowApi


def test_network_errors_do_not_echo_authorization_headers():
    def disconnected(*args, **kwargs):
        raise PlaywrightError('Request failed with Authorization: Bearer private-unit-test-value')

    page = SimpleNamespace(request=SimpleNamespace(fetch=disconnected))
    config = SimpleNamespace(get_value=lambda section, key: 'http://127.0.0.1:8000')
    api = TestDataFlowApi(page, config)
    with pytest.raises(RuntimeError) as error:
        api.request('GET', '/api/v1/projects', headers={'Authorization': 'Bearer private-unit-test-value'})
    assert str(error.value) == 'Product request could not complete: GET /api/v1/projects'
    assert 'private-unit-test-value' not in str(error.value)
    assert error.value.__suppress_context__ is True


def test_login_action_errors_do_not_echo_passwords():
    def unavailable(value):
        raise PlaywrightError(f'Unable to fill password field with {value}')

    page = SimpleNamespace(locator=lambda selector: SimpleNamespace(fill=unavailable))
    with pytest.raises(RuntimeError) as error:
        fill_password(page, 'private-unit-test-password')
    assert str(error.value) == 'Unable to fill the login password field'
    assert 'private-unit-test-password' not in str(error.value)
    assert error.value.__suppress_context__ is True


def test_api_project_tracks_and_cleans_up_created_project():
    calls = []

    class Response:
        def __init__(self, status, body):
            self.status = status
            self._body = body
            self.headers = {'content-type': 'application/json'}

        def json(self):
            return self._body

    def fetch(url, **options):
        calls.append((options['method'], url))
        if options['method'] == 'DELETE':
            return Response(200, {'ok': True})
        return Response(201, {'id': 42})

    values = {
        ('product', 'url'): 'http://127.0.0.1:8000',
        ('testdataflow', 'project_name_prefix'): 'UI Automation Project',
        ('testdataflow', 'project_key_prefix'): 'UIAUTO',
    }
    config = SimpleNamespace(get_value=lambda section, key: values.get((section, key)))
    page = SimpleNamespace(request=SimpleNamespace(fetch=fetch))
    api = TestDataFlowApi(page, config)

    project = api.project()
    api.cleanup_projects()

    assert project['id'] == 42
    assert calls == [
        ('POST', 'http://127.0.0.1:8000/api/v1/projects'),
        ('DELETE', 'http://127.0.0.1:8000/api/v1/projects/42'),
    ]
    assert api._created_project_ids == []


def test_project_cleanup_is_idempotent_and_reports_delete_failures():
    calls = []

    def request(method, path):
        calls.append((method, path))
        return (404, {'detail': 'not found'}) if path.endswith('/1') else (500, {'detail': 'boom'})

    api = TestDataFlowApi(SimpleNamespace(), SimpleNamespace(get_value=lambda section, key: 'http://127.0.0.1:8000'))
    api.request = request
    api.track_project(1)
    api.track_project(2)
    api.track_project(2)

    with pytest.raises(RuntimeError, match='Test project cleanup failed: project 2: HTTP 500'):
        api.cleanup_projects()

    assert calls == [('DELETE', '/api/v1/projects/2'), ('DELETE', '/api/v1/projects/1')]
    assert api._created_project_ids == []
