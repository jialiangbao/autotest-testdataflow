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

    @pytest.mark.parametrize("kind", ["username", "password"])
    @allure.title("Reject invalid login {kind}")
    def test_reject_invalid_login(self, drivers, kind):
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

    @pytest.mark.parametrize("language,html_language,label", [("zh", "zh-CN", "欢迎回来"), ("en", "en", "Welcome back")])
    @allure.title("Persist the {language} login language after reload")
    def test_login_language(self, drivers, language, html_language, label):
        """Switch the login language and verify the persisted preference on reload.
        |level2
        """
        TestDataFlowLoginPage(drivers).open()
        page = TestDataFlowAccountPage(drivers, self.url)
        page.language(language)
        drivers.reload()
        result = page.language_details()
        assert result["Language"] == html_language and result["Cookie"] == language, f"Language preference differs: {result['Language']}, {result['Cookie']}"
        assert label in result["Text"], f"Missing localized login label: {label}"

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

    @pytest.mark.parametrize("language", ["zh", "en"])
    @allure.title("Keep the {language} workspace usable on a phone")
    def test_mobile_navigation(self, drivers, language):
        """Verify navigation and product version remain visible without horizontal overflow at 390 pixels.
        |level2
        """
        self.start(drivers, project=False)
        page = TestDataFlowAccountPage(drivers, self.url)
        page.language(language)
        result = page.mobile_layout()
        assert result == {"Overflow": False, "VersionVisible": True, "Navigation": True}, f"Mobile layout differs: {result}"
