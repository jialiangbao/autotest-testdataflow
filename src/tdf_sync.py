from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from uuid import uuid4


def capture_product_version(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("被测产品地址必须是无内嵌凭据的 HTTP/HTTPS 地址")
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/health", timeout=30) as response:
            product = json.load(response)
    except (urllib.error.URLError, OSError):
        raise RuntimeError("无法读取被测产品 /health 版本，未执行测试") from None
    if not isinstance(product, dict) or product.get("status") != "ok" or product.get("service") != "testdataflow":
        raise ValueError("被测产品未返回有效的 TestDataFlow 健康状态")
    version = product.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+-]{0,63}", version):
        raise ValueError("被测产品未返回有效版本号，未执行测试")
    return {
        "url": url.rstrip("/"), "version": version,
        "started_at": datetime.now(timezone(timedelta(hours=8))).strftime("%Y%m%d%H%M%S"),
    }


class TestDataFlowClient:
    def __init__(self, url, token):
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("TDF_URL 必须是无内嵌凭据的 HTTP/HTTPS 地址")
        if not token:
            raise ValueError("缺少 TDF_TOKEN，请由 Jenkins Secret Text 凭据注入")
        self.url = url.rstrip("/") + "/api/v1"
        self.token = token

    def request(self, method, path, payload=None, content_type="application/json"):
        data = json.dumps(payload).encode() if isinstance(payload, (dict, list)) else payload
        request = urllib.request.Request(
            self.url + path, data=data, method=method,
            headers={"Authorization": "Bearer " + self.token, "Content-Type": content_type},
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"TestDataFlow 接口失败：HTTP {error.code} ({method} {path})") from None
        except urllib.error.URLError:
            raise RuntimeError("TestDataFlow 服务连接失败；JUnit/Allure 文件已保留，可稍后重新上传") from None

    def ensure_project(self, key, name):
        projects = self.request("GET", "/projects")
        match = next((project for project in projects if project["key"] == key.upper()), None)
        if match:
            return match["id"]
        created = self.request("POST", "/projects", {
            "key": key, "name": name, "description": "TestDataFlow UI automation and CI regression results",
        })
        return created["id"]

    def upload(self, project_id, report, name, metadata):
        boundary = "tdf-" + uuid4().hex
        parts = []
        for key, value in {"name": name, "metadata": json.dumps(metadata)}.items():
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="junit.xml"\r\nContent-Type: application/xml\r\n\r\n'.encode())
        parts.extend([report.read_bytes(), f"\r\n--{boundary}--\r\n".encode()])
        return self.request("POST", f"/projects/{project_id}/runs/import", b"".join(parts), f"multipart/form-data; boundary={boundary}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("sync-cases", "upload-results"))
    parser.add_argument("--manifest", type=Path, default=Path("test-results/cases.json"))
    parser.add_argument("--junit", type=Path, default=Path("test-results/junit.xml"))
    parser.add_argument("--run-name", default=os.environ.get("TDF_RUN_NAME"), help="运行名称前缀；最终追加产品版本及北京时间开始时间")
    parser.add_argument("--project-key", default=os.environ.get("TDF_PROJECT_KEY", "TDF"))
    parser.add_argument("--project-name", default="testdataflow")
    args = parser.parse_args()
    client = TestDataFlowClient(os.environ.get("TDF_URL", ""), os.environ.get("TDF_TOKEN", ""))
    if args.action == "sync-cases":
        payload = json.loads(args.manifest.read_text(encoding="utf-8"))
        if not payload.get("cases"):
            raise ValueError("收集结果为空，不创建空项目或同步空用例")
        project_id = client.ensure_project(args.project_key, args.project_name)
        result = client.request("POST", f"/projects/{project_id}/cases/bulk", {"cases": payload["cases"]})
        print(json.dumps({"project_id": project_id, "created": result["created"], "updated": result["updated"]}))
    else:
        if not args.run_name:
            raise ValueError("上传结果需要唯一运行名称：--run-name 或 TDF_RUN_NAME")
        if not args.junit.is_file():
            raise ValueError("JUnit 报告不存在，未上传或伪造执行结果")
        product_file = args.junit.parent / "product.json"
        if not product_file.is_file():
            raise ValueError("缺少测试开始时记录的 product.json，请通过 python run_test.py 执行测试")
        product = json.loads(product_file.read_text(encoding="utf-8"))
        metadata = {key.lower(): os.environ[key] for key in (
            "JOB_NAME", "BUILD_NUMBER", "BUILD_URL", "GIT_COMMIT", "GIT_BRANCH",
        ) if os.environ.get(key)}
        metadata.update({
            "environment": product["url"], "python": sys.version.split()[0],
            "product_version": product["version"], "test_started_at": product["started_at"],
            "test_timezone": "Asia/Shanghai",
        })
        project_id = client.ensure_project(args.project_key, args.project_name)
        result = client.upload(project_id, args.junit, f"{args.run_name}-{product['version']}-{product['started_at']}", metadata)
        output = args.junit.parent / "tdf-upload.json"
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"project_id": project_id, "run_id": result["run_id"], "total": result["total"], "imported": result["imported"], "updated": result["updated"]}))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
