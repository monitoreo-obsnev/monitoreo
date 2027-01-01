"""Several protected areas of the same name in a region (the WDPA has six called Sierra Nevada, with other boundaries): each with
its WDPA ID in its name, so that its rows and its line are not taken for those of another, in Python and in the core of the Earth
Engine app; without Earth Engine."""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

from monitoreo import areas

ROWS = [{'name': 'Sierra Nevada', 'id': 389011}, {'name': 'Sierra Nevada', 'id': 349467}, {'name': 'Urdaibai', 'id': 555523190}]
NAMES = ['Sierra Nevada (WDPA 389011)', 'Sierra Nevada (WDPA 349467)', 'Urdaibai']


def test_areas_of_the_same_name_are_told_apart(monkeypatch):
	found = areas.told_apart(ROWS)
	assert [f['name'] for f in found] == NAMES and [f['plain'] for f in found] == [r['name'] for r in ROWS]
	assert [f['name'] for f in areas.told_apart([{'name': 'A', 'id': None}, {'name': 'A', 'id': None}])] == ['A', 'A']
	# the names of some IDs for a title stay without the number, each once
	ids = [r['id'] for r in ROWS]
	monkeypatch.setitem(areas._wdpa, json.dumps({'wdpa_id': ids}), found)
	assert areas.wdpa_names(ids) == ['Sierra Nevada', 'Urdaibai']


@pytest.mark.skipif(shutil.which('node') is None, reason='needs node')
def test_the_app_names_them_the_same():
	core = (pathlib.Path(__file__).parents[1] / 'gee' / 'core.js').read_text(encoding='utf-8')
	body = re.search(r'\tfunction wdpaToldApart\(rows\) \{.*?\n\t\}', core, re.S).group(0)
	out = subprocess.run(['node', '-e', f'{body}\nconsole.log(JSON.stringify(wdpaToldApart({json.dumps(ROWS)})))'],
	                     capture_output=True, text=True, check=True).stdout
	assert json.loads(out) == NAMES
