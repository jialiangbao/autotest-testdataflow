import allure
import pytest

from src.pages.business_pages.testdataflow_tokens_page import TestDataFlowTokensPage
from src.testcase.testdataflow_support import FunctionalTest


@allure.epic('TestDataFlow')
@allure.feature('API Keys')
class TestDataFlowTokensTest(FunctionalTest):
    @pytest.mark.parametrize('scopes,label', [(('read',), 'read only'), (('write',), 'write only'), (('read', 'write'), 'read and write')], ids=['read_only', 'write_only', 'read_write'])
    @allure.title('Create and verify API Key permissions for {label}')
    def test_key_permissions(self, drivers, scopes, label):
        """Create a private key and verify its read and write scopes before explicitly revoking only this key.
        |level1
        """
        api, _ = self.start(drivers, project=False)
        page = TestDataFlowTokensPage(drivers, self.url)
        name = self.name('Scope key')
        key = page.create_key(name, scopes)
        details = page.details(name)
        read_status, _ = page.key_request(key['ID'], 'GET', '/api/v1/projects')
        write_status, write_project = page.key_request(key['ID'], 'POST', '/api/v1/projects', {'name': self.name('Key-owned project')})
        if write_status == 201 and isinstance(write_project, dict) and write_project.get('id') is not None:
            api.track_project(write_project['id'])
        page.revoke(name)
        assert set(details['Scopes']) == set(scopes) and details['CopyAvailable'], f"Saved key scopes differ: {details}"
        assert read_status == (200 if 'read' in scopes else 403), f"Read permission differs: HTTP {read_status}"
        assert write_status == (201 if 'write' in scopes else 403), f"Write permission differs: HTTP {write_status}"

    @allure.title('Copy a saved API Key after reloading its list')
    def test_copy_saved_key(self, drivers):
        """Create and reload a private key and verify saved key copying without exposing the secret before revoking this key.
        |level1
        """
        self.start(drivers, project=False)
        page = TestDataFlowTokensPage(drivers, self.url)
        name = self.name('Copy key')
        key = page.create_key(name)
        page.open()
        result = page.copy_key(name, key['ID'])
        page.revoke(name)
        assert result['SecretMatches'] and not result['LeakedInPage'], f"Saved key copy verification failed: {result}"
        assert result['ClipboardMatches'] is not False and 'copied' in result['Message'].lower(), f"Clipboard copy failed: {result}"

    @allure.title('Revoke only the key created by the current scenario')
    def test_revoke_key(self, drivers):
        """Create and use a private key then verify explicit revocation immediately invalidates it.
        |level2
        """
        self.start(drivers, project=False)
        page = TestDataFlowTokensPage(drivers, self.url)
        name = self.name('Revoked key')
        key = page.create_key(name, ('read',))
        before, _ = page.key_request(key['ID'], 'GET', '/api/v1/projects')
        page.revoke(name)
        after, _ = page.key_request(key['ID'], 'GET', '/api/v1/projects')
        assert (before, after) == (200, 401), f"Revocation status differs: {before}, {after}"

    @allure.title('Cancel API Key revocation without disabling the key')
    def test_cancel_revocation(self, drivers):
        """Cancel revocation of the key created by this scenario and verify it remains usable before explicitly revoking it.
        |level2
        """
        self.start(drivers, project=False)
        page = TestDataFlowTokensPage(drivers, self.url)
        name = self.name('Preserved key')
        key = page.create_key(name, ('read',))
        page.revoke(name, accept=False)
        status, _ = page.key_request(key['ID'], 'GET', '/api/v1/projects')
        page.revoke(name)
        assert status == 200, f"Cancelled revocation disabled the key: HTTP {status}"

    @allure.title('Do not disclose a saved key through bearer authentication')
    def test_key_secret_requires_session(self, drivers):
        """Verify a private bearer key cannot retrieve its saved secret and revoke it afterward.
        |level2
        """
        self.start(drivers, project=False)
        page = TestDataFlowTokensPage(drivers, self.url)
        name = self.name('Session-only copy')
        key = page.create_key(name, ('read', 'write'))
        status, _ = page.key_request(key['ID'], 'GET', f"/api/v1/tokens/{key['ID']}/secret")
        page.revoke(name)
        assert status == 403, f"Bearer authentication exposed a saved secret: HTTP {status}"

    @allure.title('Require at least one API Key scope')
    def test_key_scope_required(self, drivers):
        """Try a private key draft without any scope and verify the UI rejects it.
        |level2
        """
        api, _ = self.start(drivers, project=False)
        name = self.name('No-scope key')
        error = TestDataFlowTokensPage(drivers, self.url).no_scopes(name)
        _, keys = api.request('GET', '/api/v1/tokens')
        assert error and not any(key['name'] == name for key in keys), 'A key was created without scopes'

    @allure.title('Require an API Key name')
    def test_key_name_required(self, drivers):
        """Verify the empty key name field is rejected without creating a key.
        |level2
        """
        self.start(drivers, project=False)
        missing = TestDataFlowTokensPage(drivers, self.url).missing_name()
        assert missing is True, f"Expected required key name; got {missing}"

    @allure.title('Cancel creation of an API Key')
    def test_cancel_key_creation(self, drivers):
        """Cancel a uniquely named key draft and verify no matching key appears.
        |level2
        """
        self.start(drivers, project=False)
        count = TestDataFlowTokensPage(drivers, self.url).cancel_creation(self.name('Cancelled key'))
        assert count == 0, f"Cancelled key was saved: count={count}"
