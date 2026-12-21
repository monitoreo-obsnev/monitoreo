"""The search of protected areas of WDPA (areas.find_protected_areas, and its port in the Earth Engine app): the strict
reserves and national parks first, the area of the polygons when WDPA reports 0, and its misspellings of DESIG_ENG
(found in the end-to-end test of December 2026 with Picos de Europa)."""
import json
import os
import shutil
import subprocess

import pytest

from monitoreo import areas

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
ROWS = [{'SITE_ID': 555722015, 'NAME': 'Picos de Europa', 'DESIG_ENG': 'Special Areas of Conservation (Habitats '
         'Directive)', 'REP_AREA': 0, 'GIS_AREA': 237.8}, {'SITE_ID': 71213, 'NAME': 'Picos de Europa',
         'DESIG_ENG': 'Nacional Park', 'REP_AREA': 660.3, 'GIS_AREA': 660.5}]
EXPECTED = [{'SITE_ID': 555722015, 'NAME': 'Picos de Europa', 'DESIG_ENG': 'Special Areas of Conservation (Habitats '
             'Directive)', 'REP_AREA': 237.8, 'AREA_FROM': 'GIS_AREA'},
            {'SITE_ID': 71213, 'NAME': 'Picos de Europa', 'DESIG_ENG': 'National Park', 'REP_AREA': 660.3}]


def test_the_row_of_a_protected_area():
	assert [areas.wdpa_row(r) for r in ROWS] == EXPECTED


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_row_in_the_app():
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var rows = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(rows.map(MonitorEO.wdpaRow)));
"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(ROWS), capture_output=True, text=True,
	                     timeout=120)
	assert run.returncode == 0, run.stderr
	assert json.loads(run.stdout.strip().splitlines()[-1]) == EXPECTED


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_picos_de_europa_in_earth_engine():
	"""The national park first, with its designation in English spelled right, and the Natura 2000 sites with an
	area."""
	from monitoreo import services
	services.init()
	got = services.find_protected_areas('Picos de Europa')
	assert got[0]['SITE_ID'] == 71213 and got[0]['DESIG_ENG'] == 'National Park'
	assert all(r['REP_AREA'] > 0 for r in got)
