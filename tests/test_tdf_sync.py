from __future__ import annotations

import io
from datetime import datetime, timezone
import json
import subprocess
import sys

import pytest

import run_test
from src import tdf_sync


@pytest.mark.parametrize("version", ["0.1.0", "1.2.3-rc.1+build.9"])
def test_capture_records_the_target_version(monkeypatch, version):
    requests = []

    class FixedDatetime:
        @staticmethod
        def now(tz):
            return datetime(2026, 12, 22, 4, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(tdf_sync, "datetime", FixedDatetime)

    def open_health(url, timeout):
        requests.append((url, timeout))
        return io.StringIO(json.dumps({"status": "ok", "service": "testdataflow", "version": version}))

    monkeypatch.setattr(tdf_sync.urllib.request, "urlopen", open_health)
    product = tdf_sync.capture_product_version("http://127.0.0.1:8000/")
    assert product["url"] == "http://127.0.0.1:8000"
    assert product["version"] == version
    assert product["started_at"] == "20261222120000"
    assert requests == [("http://127.0.0.1:8000/health", 30)]


@pytest.mark.parametrize("version", [None, "", "bad/version", "1.0\n", 123])
def test_capture_rejects_missing_or_invalid_versions(monkeypatch, version):
    monkeypatch.setattr(tdf_sync.urllib.request, "urlopen", lambda *a, **kw: io.StringIO(
        json.dumps({"status": "ok", "service": "testdataflow", "version": version}),
    ))
    with pytest.raises(ValueError, match="版本号"):
        tdf_sync.capture_product_version("http://127.0.0.1:8000")


@pytest.mark.parametrize("health", [[], {"status": "failed"}, {"status": "ok", "service": "another-service"}])
def test_capture_requires_a_healthy_testdataflow_service(monkeypatch, health):
    monkeypatch.setattr(tdf_sync.urllib.request, "urlopen", lambda *a, **kw: io.StringIO(json.dumps(health)))
    with pytest.raises(ValueError, match="健康状态"):
        tdf_sync.capture_product_version("http://127.0.0.1:8000")


def test_capture_reports_connection_failure_without_a_fake_version(monkeypatch):
    def unavailable(*args, **kwargs):
        raise TimeoutError()

    monkeypatch.setattr(tdf_sync.urllib.request, "urlopen", unavailable)
    with pytest.raises(RuntimeError, match="未执行测试"):
        tdf_sync.capture_product_version("http://127.0.0.1:8000")


def test_upload_uses_the_version_recorded_before_testing(monkeypatch, tmp_path):
    report = tmp_path / "junit.xml"
    report.write_text("<testsuite/>")
    (tmp_path / "product.json").write_text(json.dumps({"url": "http://127.0.0.1:8000", "version": "1.2.3", "started_at": "20261222120000"}))
    monkeypatch.setenv("TDF_URL", "http://127.0.0.1:9000")
    monkeypatch.setenv("TDF_TOKEN", "unit-test-token")
    monkeypatch.setenv("TDF_TEST_URL", "http://127.0.0.1:9999")
    monkeypatch.setattr(sys, "argv", ["tdf_sync", "upload-results", "--junit", str(report), "--run-name", "autotest-testdataflow"])
    monkeypatch.setattr(tdf_sync.TestDataFlowClient, "ensure_project", lambda *a: 3)
    uploads = []

    def upload(self, project_id, junit, name, metadata):
        uploads.append((project_id, junit, name, metadata))
        return {"run_id": 9, "total": 2, "imported": 2, "updated": 0}

    monkeypatch.setattr(tdf_sync.TestDataFlowClient, "upload", upload)
    tdf_sync.main()
    project_id, junit, name, metadata = uploads[0]
    assert (project_id, junit, name) == (3, report, "autotest-testdataflow-1.2.3-20261222120000")
    assert metadata["product_version"] == "1.2.3"
    assert metadata["environment"] == "http://127.0.0.1:8000"
    assert metadata["test_started_at"] == "20261222120000"
    assert metadata["test_timezone"] == "Asia/Shanghai"
    assert json.loads((tmp_path / "tdf-upload.json").read_text())["run_id"] == 9


def test_upload_requires_the_original_product_version_manifest(monkeypatch, tmp_path):
    report = tmp_path / "junit.xml"
    report.write_text("<testsuite/>")
    monkeypatch.setenv("TDF_URL", "http://127.0.0.1:9000")
    monkeypatch.setenv("TDF_TOKEN", "unit-test-token")
    monkeypatch.setattr(sys, "argv", ["tdf_sync", "upload-results", "--junit", str(report), "--run-name", "autotest-testdataflow"])
    with pytest.raises(ValueError, match="product.json"):
        tdf_sync.main()


def test_collection_failure_removes_stale_execution_metadata(monkeypatch, tmp_path):
    reports = tmp_path / "test-results"
    reports.mkdir()
    for name in ("junit.xml", "product.json", "tdf-upload.json"):
        (reports / name).write_text("stale")
    monkeypatch.setattr(run_test, "__file__", str(tmp_path / "run_test.py"))
    monkeypatch.setattr(sys, "argv", ["run_test.py", "--collect-only"])
    monkeypatch.setattr(run_test.subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess([], 2))
    assert run_test.main() == 2
    assert not list(reports.iterdir())
