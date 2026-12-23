import allure
import pytest

from src.pages.business_pages.testdataflow_account_page import TestDataFlowAccountPage
from src.pages.business_pages.testdataflow_login_page import TestDataFlowLoginPage
from src.testcase.testdataflow_support import FunctionalTest


@allure.epic("TestDataFlow")
@allure.feature("Account and Internationalization")
class TestDataFlowAccountTest(FunctionalTest):
    @allure.title("Log in with the configured dedicated account")
    def test_login(self, drivers):
        """Log in with the configured dedicated account and verify the authenticated API identity.
        |level1
        """
        api, _ = self.start(drivers, project=False)
        status, identity = api.request("GET", "/api/v1/auth/me")
        assert status == 200, f"Expected authenticated session; HTTP {status}"
        assert identity["user"]["username"] == self.config.get_value("user", "user"), "Authenticated account differs from configured account"
        assert identity["source"] == "session", f"Unexpected authentication source: {identity['source']}"

    @pytest.mark.parametrize("kind,label", [("username", "with invalid username"), ("password", "with invalid password")], ids=["username", "password"])
    @allure.title("Reject a login {label}")
    def test_reject_invalid_login(self, drivers, kind, label):
        """Reject one invalid login without creating a session.
        |level2
        """
        page = TestDataFlowAccountPage(drivers, self.url)
        result = page.rejected_login(kind)
        assert result["LoginVisible"] and result["Error"], f"Invalid login was not rejected: {result}"
        assert drivers.request.get(self.url.rstrip('/') + '/api/v1/auth/me').status == 401, "Invalid login unexpectedly authenticated"

    @pytest.mark.parametrize("field", ["username", "password"])
    @allure.title("Require the login {field} field")
    def test_required_login_field(self, drivers, field):
        """Validate one empty required login field without sending an authenticated request.
        |level2
        """
        result = TestDataFlowAccountPage(drivers, self.url).required_field(field)
        assert result == {"Missing": True, "LoginVisible": True}, f"Missing-field validation differs: {result}"

    @allure.title("Log out and protect the authenticated workspace")
    def test_logout(self, drivers):
        """Log in independently then verify logout invalidates the current session.
        |level1
        """
        self.start(drivers, project=False)
        status = TestDataFlowAccountPage(drivers, self.url).logout()
        assert status == 401, f"Expected unauthenticated status after logout; got {status}"
        drivers.goto(self.url)
        assert drivers.url.endswith('/login'), f"Workspace was not protected: {drivers.url}"

    @pytest.mark.parametrize("language,html_language,language_name", [("zh", "zh-CN", "Chinese"), ("en", "en", "English")], ids=["zh", "en"])
    @allure.title("Persist the {language_name} login language after reload")
    def test_login_language(self, drivers, language, html_language, language_name):
        """Switch the login language and verify the persisted preference on reload.
        |level2
        """
        TestDataFlowLoginPage(drivers).open()
        page = TestDataFlowAccountPage(drivers, self.url)
        page.language(language)
        drivers.reload()
        result = page.language_details()
        expected_label = {"zh": "欢迎回来", "en": "Welcome back"}[language]
        assert result["Language"] == html_language and result["Cookie"] == language, f"Language preference differs: {result['Language']}, {result['Cookie']}"
        assert expected_label in result["Text"], f"Missing localized login label: {expected_label}"

    @allure.title("Keep the language preference through login and logout")
    def test_language_across_session(self, drivers):
        """Choose English before login and verify it survives navigation and logout.
        |level2
        """
        login = TestDataFlowLoginPage(drivers).open()
        page = TestDataFlowAccountPage(drivers, self.url)
        page.language('en')
        login.login()
        workspace = page.language_details()
        page.logout()
        logged_out = page.language_details()
        assert workspace["Language"] == logged_out["Language"] == "en", "Language changed across the session"
        assert logged_out["Cookie"] == "en", f"Saved language changed: {logged_out['Cookie']}"

    @allure.title("Show the same product version on login and workspace pages")
    def test_product_version(self, drivers):
        """Compare login and workspace version labels with the deployed health version.
        |level2
        """
        login = TestDataFlowLoginPage(drivers).open()
        page = TestDataFlowAccountPage(drivers, self.url)
        before = page.version()
        login.login()
        after = page.version()
        assert before["Displayed"] == f"TestDataFlow v{before['Version']}", f"Login version differs: {before}"
        assert after["Displayed"] == f"v{before['Version']}", f"Workspace version differs: {after}"
        assert before["Service"] == after["Service"] == "testdataflow", "Unexpected product service"

    @pytest.mark.parametrize("language,language_name", [("zh", "Chinese"), ("en", "English")], ids=["zh", "en"])
    @allure.title("Keep the {language_name} workspace usable on a phone")
    def test_mobile_navigation(self, drivers, language, language_name):
        """Verify navigation and product version remain visible without horizontal overflow at 390 pixels.
        |level2
        """
        self.start(drivers, project=False)
        page = TestDataFlowAccountPage(drivers, self.url)
        page.language(language)
        result = page.mobile_layout()
        assert result == {"Overflow": False, "VersionVisible": True, "Navigation": True}, f"Mobile layout differs: {result}"

    @pytest.mark.parametrize('language,language_name', [('zh', 'Chinese'), ('en', 'English')], ids=['zh', 'en'])
    @allure.title('Show the {language_name} profile and product information')
    def test_profile_details(self, drivers, language, language_name):
        """Read the profile of the configured account without changing shared account data.
        |level2
        """
        api, _ = self.start(drivers, project=False)
        page = TestDataFlowAccountPage(drivers, self.url)
        page.language(language)
        details = page.profile()
        _, identity = api.request('GET', '/api/v1/auth/me')
        _, health = api.request('GET', '/health')
        expected_heading = {'zh': '个人信息', 'en': 'My profile'}[language]
        assert details['Username'] == identity['user']['username'], f"Profile username differs: {details['Username']}"
        assert details['DisplayName'] == (identity['user']['display_name'] or ''), 'Profile display name differs from saved identity'
        assert details['Email'] == (identity['user']['email'] or ''), 'Profile email differs from saved identity'
        assert details['Version'] == f"v{health['version']}", f"Profile version differs: {details['Version']}"
        assert details['Heading'] == expected_heading, f"Profile heading differs: {details['Heading']}"

    @allure.title('Keep the profile and account forms usable on a phone')
    def test_mobile_profile(self, drivers):
        """Read the profile at 390 pixels without changing the configured account.
        |level2
        """
        self.start(drivers, project=False)
        page = TestDataFlowAccountPage(drivers, self.url)
        page.profile()
        layout = page.mobile_layout()
        assert layout == {'Overflow': False, 'VersionVisible': True, 'Navigation': True}, f"Mobile profile layout differs: {layout}"

    @pytest.mark.parametrize('field,label', [('current_password', 'current password'), ('new_password', 'new password'), ('confirm_password', 'password confirmation')], ids=['current_password', 'new_password', 'confirm_password'])
    @allure.title('Require the profile field for {label}')
    def test_profile_password_required(self, drivers, field, label):
        """Reject an incomplete draft without submitting a real password change.
        |level2
        """
        api, _ = self.start(drivers, project=False)
        result = TestDataFlowAccountPage(drivers, self.url).profile_password_required(field)
        status, _ = api.request('GET', '/api/v1/auth/me')
        assert result == {'Missing': True, 'Open': True}, f"Password field validation differs: {result}"
        assert status == 200, f"Required-field check unexpectedly ended the session: HTTP {status}"

    @pytest.mark.parametrize('kind,label', [('wrong-current', 'a wrong current password'), ('mismatch', 'mismatched passwords'), ('short', 'a short password')], ids=['wrong_current', 'mismatch', 'short'])
    @allure.title('Reject a profile password change with {label}')
    def test_profile_password_rejection(self, drivers, kind, label):
        """Use a generated incorrect current password so the configured account cannot be changed.
        |level2
        """
        api, _ = self.start(drivers, project=False)
        result = TestDataFlowAccountPage(drivers, self.url).profile_password_rejected(kind)
        status, _ = api.request('GET', '/api/v1/auth/me')
        assert result['Open'] and status == 200, f"Rejected draft unexpectedly ended the session: HTTP {status}"
        if kind == 'short':
            assert result['Short'], f"Short-password validation differs: {result}"
        else:
            expected = 'current password is incorrect' if kind == 'wrong-current' else 'passwords do not match'
            assert expected in result['Error'], f"Password rejection differs: {result['Error']}"
