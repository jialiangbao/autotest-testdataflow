from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import urlsplit


class ConfigUtil:
    def __init__(self, config_file_name="config.json"):
        raw = os.environ.get("config", "").strip()
        if raw:
            self._data = json.loads(raw)
        else:
            path = Path(__file__).resolve().parents[2] / config_file_name
            with path.open(encoding="utf-8") as stream:
                self._data = json.load(stream)
        if not isinstance(self._data, dict):
            raise ValueError("配置必须是 JSON 对象")
        for section, key, variable in (
            ("product", "url", "TDF_TEST_URL"),
            ("user", "user", "TDF_TEST_USERNAME"),
            ("user", "pwd", "TDF_TEST_PASSWORD"),
        ):
            if variable in os.environ:
                self._data.setdefault(section, {})[key] = os.environ[variable]
        product = self._data.get("product", {})
        user = self._data.get("user", {})
        parsed = urlsplit(product.get("url", ""))
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("product.url 必须是 HTTP/HTTPS 地址")
        if not user.get("user") or not user.get("pwd") or user["pwd"] == "change-me":
            raise ValueError("请配置实际测试账号，或通过 Jenkins 凭据注入 TDF_TEST_USERNAME/TDF_TEST_PASSWORD")

    def get_value(self, section, key):
        return self._data.get(section, {}).get(key)

    def get_section_as_dict(self, section=None):
        if section:
            return dict(self._data.get(section, {}))
        return {name: dict(values) for name, values in self._data.items()}
