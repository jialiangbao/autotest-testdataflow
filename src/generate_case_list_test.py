from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


class GenerateCaseListTest:
    def generator_case(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory(prefix="tdf-case-collection-") as directory:
            manifest = Path(directory) / "cases.json"
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "--collect-only", "-q", "--tdf-manifest", str(manifest)],
                cwd=root, env={**os.environ, "PYTHONUTF8": "1"},
                capture_output=True, text=True, encoding="utf-8",
            )
            if result.returncode:
                raise RuntimeError("pytest case collection failed:\n" + result.stdout + result.stderr)
            payload = json.loads(manifest.read_text(encoding="utf-8"))
        groups = {}
        for case in payload["cases"]:
            level = payload["case_levels"][case["identifier"]]
            groups.setdefault(level, []).append(case)
        lines = []
        for level, cases in sorted(groups.items()):
            descriptions = [' '.join(case['name'].split()).replace(',', ';') for case in cases]
            lines.extend([
                f"{level}_case=" + ','.join(case['identifier'] for case in cases),
                f"{level}_case_des=" + ','.join(descriptions),
                f"{level}_case_count={len(cases)}",
            ])
        (root / "caseList.cfg").write_text('\n'.join(lines) + '\n', encoding="utf-8")
        print(f"Collected {len(payload['cases'])} independently selectable pytest cases")


if __name__ == "__main__":
    GenerateCaseListTest().generator_case()
