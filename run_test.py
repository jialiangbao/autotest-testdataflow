from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="?", default="")
    parser.add_argument("--collect-only", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    reports = root / "test-results"
    reports.mkdir(exist_ok=True)
    (reports / "junit.xml").unlink(missing_ok=True)
    manifest = reports / "cases.json"
    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "--tdf-manifest", str(manifest)],
        cwd=root,
    )
    if collected.returncode or args.collect_only:
        return collected.returncode
    allowed = {case["identifier"] for case in json.loads(manifest.read_text(encoding="utf-8"))["cases"]}
    selected = list(dict.fromkeys(value.strip() for value in args.cases.split(",") if value.strip()))
    if set(selected) - allowed:
        parser.error("所选用例不在当前分支收集结果中，请刷新 Jenkins 用例参数")
    junit = reports / "junit.xml"
    junit.unlink(missing_ok=True)
    result = subprocess.run([
        sys.executable, "-m", "pytest", *(selected or ["src/testcase"]),
        f"--junitxml={junit}", "--alluredir=allure-results", "--clean-alluredir",
    ], cwd=root)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
