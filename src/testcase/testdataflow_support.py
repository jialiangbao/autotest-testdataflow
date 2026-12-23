from __future__ import annotations

from src.pages.business_pages.testdataflow_login_page import TestDataFlowLoginPage
from src.testcase.base_test import BaseTest
from src.utils.config_util import ConfigUtil
from src.utils.testdataflow_api import TestDataFlowApi, unique_name


class FunctionalTest(BaseTest):
    def start(self, drivers, project=True):
        self.config = ConfigUtil()
        drivers.context.add_cookies([{"name": "tdf_language", "value": "en", "url": self.url}])
        TestDataFlowLoginPage(drivers, self.config).open_workspace()
        self.api = TestDataFlowApi(drivers, self.config)
        return self.api, self.api.project() if project else None

    @staticmethod
    def name(prefix="Scenario"):
        return unique_name(prefix)
