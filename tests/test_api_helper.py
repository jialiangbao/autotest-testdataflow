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
