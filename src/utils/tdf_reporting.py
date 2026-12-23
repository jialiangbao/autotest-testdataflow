from __future__ import annotations

import inspect
import json
from pathlib import Path
import re


def pytest_addoption(parser):
    parser.addoption("--tdf-manifest", help="Export collected case metadata to JSON")


def pytest_collection_modifyitems(items):
    for item in items:
        item.user_properties.append(("pytest_nodeid", item.nodeid))


def pytest_collection_finish(session):
    output = session.config.getoption("--tdf-manifest")
    if not output:
        return
    cases = []
    levels = {}
    for item in session.items:
        labels = {}
        for marker in item.iter_markers("allure_label"):
            labels.setdefault(marker.kwargs.get("label_type"), []).extend(marker.args)
        folder = "/".join(str(labels[k][0]) for k in ("epic", "feature") if labels.get(k))
        doc = inspect.getdoc(item.obj) or ""
        description = doc.split("|")[0].strip()
        level = re.search(r"\|level(\d+)", doc)
        levels[item.nodeid] = "level" + level.group(1) if level else "level2"
        parameters = item.callspec.params if hasattr(item, "callspec") else {}
        display_name = getattr(item.obj, "__allure_display_name__", None)
        title = display_name.format(**parameters) if display_name is not None else item.name
        cases.append({
            "identifier": item.nodeid,
            "name": title,
            "class_name": item.cls.__name__ if item.cls else None,
            "folder": folder or None,
            "automated": True,
            "source": "automated",
            "description": description,
            "tags": ["pytest", "ui-automation"],
        })
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cases": cases, "case_levels": levels}, ensure_ascii=False, indent=2), encoding="utf-8")
