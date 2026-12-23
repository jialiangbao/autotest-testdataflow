from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace

from src.utils import tdf_reporting


def collected_item(title, params=None):
    def scenario():
        """Independent scenario description.
        |level1
        """

    if title is not None:
        scenario.__allure_display_name__ = title
    item = SimpleNamespace(
        nodeid='src/testcase/testdataflow_demo_test.py::IndependentTest::test_example[param]',
        name='test_example[param{literal]', obj=scenario,
        cls=type('IndependentTest', (), {}), user_properties=[],
        iter_markers=lambda name: [
            SimpleNamespace(kwargs={'label_type': 'epic'}, args=('TestDataFlow',)),
            SimpleNamespace(kwargs={'label_type': 'feature'}, args=('Independent feature',)),
        ],
    )
    if params is not None:
        item.callspec = SimpleNamespace(params=params)
    return item


def test_parameterized_manifest_keeps_exact_node_id_and_resolved_title(tmp_path):
    item = collected_item('Independent {state} scenario', {'state': 'passed'})
    manifest = tmp_path / 'cases.json'
    session = SimpleNamespace(items=[item], config=SimpleNamespace(getoption=lambda name: str(manifest)))
    tdf_reporting.pytest_collection_modifyitems([item])
    tdf_reporting.pytest_collection_finish(session)
    result = json.loads(manifest.read_text(encoding='utf-8'))
    case = result['cases'][0]
    assert case['identifier'] == item.nodeid
    assert case['name'] == 'Independent passed scenario'
    assert case['folder'] == 'TestDataFlow/Independent feature'
    assert result['case_levels'] == {item.nodeid: 'level1'}
    assert item.user_properties == [('pytest_nodeid', item.nodeid)]


def test_literal_braces_in_an_untitled_node_are_not_formatted(tmp_path):
    item = collected_item(None)
    manifest = tmp_path / 'cases.json'
    session = SimpleNamespace(items=[item], config=SimpleNamespace(getoption=lambda name: str(manifest)))
    tdf_reporting.pytest_collection_finish(session)
    assert json.loads(manifest.read_text(encoding='utf-8'))['cases'][0]['name'] == item.name


def test_jenkins_case_choices_match_real_collection_including_parameters(tmp_path):
    root = Path(__file__).resolve().parents[1]
    manifest = tmp_path / 'collected.json'
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', '--collect-only', '-q', '--tdf-manifest', str(manifest)],
        cwd=root, env={**os.environ, 'PYTHONUTF8': '1'}, capture_output=True, text=True, encoding='utf-8',
    )
    assert result.returncode == 0, result.stdout + result.stderr
    cases = json.loads(manifest.read_text(encoding='utf-8'))['cases']
    properties = dict(line.split('=', 1) for line in (root / 'caseList.cfg').read_text(encoding='utf-8').splitlines())
    selected = []
    for name, value in properties.items():
        if name.endswith('_case'):
            nodes = value.split(',')
            descriptions = properties[name + '_des'].split(',')
            assert len(nodes) == len(descriptions) == int(properties[name + '_count'])
            selected.extend(nodes)
    assert len(selected) == len(set(selected)) == len(cases)
    assert set(selected) == {case['identifier'] for case in cases}
    assert any('[' in node for node in selected)
    assert all(case['name'] and case['folder'] and case['description'] for case in cases)
    for case in cases:
        assert re.fullmatch(r'[A-Za-z0-9 ]+', case['name']), f"Unclean case name: {case['name']}"
        assert re.fullmatch(r'[A-Za-z0-9 .]+', case['description']), f"Unclean case description: {case['description']}"
        parameter = re.search(r'\[(.*)\]$', case['identifier'])
        if parameter:
            assert re.fullmatch(r'[A-Za-z0-9_]+', parameter.group(1)), f"Unclean parameter ID: {case['identifier']}"
