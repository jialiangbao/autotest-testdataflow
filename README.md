<div align="center">

# autotest-testdataflow

[![TestDataFlow](https://img.shields.io/badge/Project-TestDataFlow-38bdf8?logo=github)](https://github.com/jialiangbao/testdataflow)
[![TestDataFlow stars](https://img.shields.io/github/stars/jialiangbao/testdataflow?style=social)](https://github.com/jialiangbao/testdataflow/stargazers)
[![Python 3.14+](https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Pytest](https://img.shields.io/badge/Pytest-9.x-0A9EDC?logo=pytest&logoColor=white)](https://pytest.org/)
[![Playwright](https://img.shields.io/badge/Playwright-browser%20automation-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/)
[![Jenkins](https://img.shields.io/badge/Jenkins-pipeline-D24939?logo=jenkins&logoColor=white)](https://www.jenkins.io/)

**End-to-end regression automation for [TestDataFlow](https://github.com/jialiangbao/testdataflow)**

Independent pytest + Playwright functional cases with Jenkins case selection, TestDataFlow case synchronization, JUnit/Allure reporting, and versioned result upload.

</div>

---

## About this repository

This repository is the companion automation suite for [TestDataFlow](https://github.com/jialiangbao/testdataflow), a lightweight self-hosted test data center built with FastAPI and SQLite.

It demonstrates a complete, repeatable automation workflow:

- 142 independently selectable pytest cases covering the TestDataFlow web UI and REST API
- Fresh browser context and unique test data per case, with explicit cleanup only for each case's own records
- Jenkins dynamic checkbox selection generated from the real pytest collection
- Automatic case synchronization to the TestDataFlow project
- JUnit result upload with product version and Beijing-time run names
- Allure reports with steps, screenshots, failure details, and browsable Jenkins artifacts
- Jenkins pipeline with Stage View, pipeline graph, JUnit, and Allure report publishing

> Looking for the product under test? Visit [jialiangbao/testdataflow](https://github.com/jialiangbao/testdataflow). If it helps you, a Star on the main project is appreciated.

## Test coverage

| Area | Examples |
| --- | --- |
| Account and internationalization | Login, logout, required fields, language persistence, Chinese/English UI, mobile layout, profile details and password changes |
| Projects and overview | Project CRUD, duplicate keys, search, overview counts, recent runs, cascade deletion |
| Modules | Nested modules, expansion persistence, filters, duplicate/invalid names, deletion behavior |
| Case repository | Manual/automated cases, editing fields and steps, tags, priorities, sources, search, combined filters, pagination |
| Test runs and JUnit | Manual selection, case picker controls, run CRUD, JUnit import/append, malformed reports, summaries, status filters, pagination |
| API keys | `read` / `write` scopes, copy after reload, revocation, cancellation, session-only secret access |
| External API | Idempotent case/result upsert, project isolation, pagination, result filtering, anonymous access protection |

## Quick start

Requirements: Python 3.14+, [uv](https://docs.astral.sh/uv/), Git, and Chrome when running the UI channel locally.

```bash
git clone https://github.com/jialiangbao/autotest-testdataflow.git
cd autotest-testdataflow
uv sync --locked
```

Copy `config.example.json` to an ignored `config.json` and fill in the target address and test account. Environment variables `TDF_TEST_URL`, `TDF_TEST_USERNAME`, and `TDF_TEST_PASSWORD` can override file values.

```bash
# Collect the current cases
python run_test.py --collect-only

# Regenerate the Jenkins case list after adding or renaming cases
python src/generate_case_list_test.py

# Run one case
python run_test.py "src/testcase/testdataflow_account_test.py::TestDataFlowAccountTest::test_login"

# Run the unit and collection checks
python -m pytest tests -o "python_files=test_*.py" -o addopts= -q
```

Full regression runs create unique projects and test data in the target environment. Use a dedicated TestDataFlow test instance rather than a shared production business system.

## TestDataFlow integration

Set `TDF_URL` and `TDF_TOKEN` in the environment or CI credentials; never commit real keys.

```bash
# Sync the collected cases into the TDF project
python -m src.tdf_sync sync-cases

# Upload the latest JUnit report with a versioned run name
python -m src.tdf_sync upload-results --run-name local-validation
```

`run_test.py` reads the product version from `/health` and records the Beijing-time start timestamp so uploaded run names follow:

```text
autotest-testdataflow-<version>-<yyyyMMddHHmmss>
```

## Jenkins

The repository includes:

- `Jenkinsfile`: `Checkout → Collect cases → Sync cases → Run selected tests → Upload results → Publish reports`
- `jenkins/config1.xml`: Active Choices checkbox selection backed by `caseList.cfg`
- `docker/README.md`: Jenkins inbound agent image, plugin list, Allure CLI setup, credentials, and scheduling notes

Pipeline behavior:

- Selected cases are executed independently; unselected cases are skipped.
- JUnit and Allure report publishing runs even when tests fail.
- Result upload and report publishing are separate stages so an upload problem does not discard local reports.
- Run metadata includes Jenkins build number, commit, branch, build URL, target environment, product version, and timestamps.

## Project structure

```text
src/
├── pages/
│   ├── base_page.py
│   └── business_pages/       # TestDataFlow page objects
├── testcase/                 # Independent pytest + Playwright cases
├── utils/
│   ├── tdf_reporting.py      # Allure titles, manifest, and case levels
│   ├── testdataflow_api.py   # API client and JUnit report fixture
│   └── ...
└── tdf_sync.py               # Case sync and result upload client
run_test.py                   # Collection, selection validation, execution
caseList.cfg                  # Generated Jenkins case choices
Jenkinsfile                   # CI pipeline
jenkins/                      # Job configuration template
docker/                       # Jenkins agent image notes
```

## Security and data rules

- Do not commit `.env`, `config.json`, `.secrets/`, API tokens, Jenkins credentials, or private keys.
- Test cases must not print credentials or copy secrets into reports or screenshots.
- Each case creates its own uniquely named data and only deletes records it created.
- Full regression adds test data; use a dedicated test environment.
- Keep test case titles, descriptions, and parameter IDs in plain English ASCII; see `AGENTS.md` for the repository conventions.
