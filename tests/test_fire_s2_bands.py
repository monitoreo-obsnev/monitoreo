"""The NBR of Sentinel-2 of the burn severity (batch G3), without Earth Engine: its dNBR (the NBR, ref 102), RBR (103)
and RdNBR (144) all use the narrow NIR B8A and B12 (20 m), in the package, the Earth Engine app and the field app, and
their texts say that the dNBR and RdNBR of earlier versions (B8) are not comparable, while the classes stay."""
import json
import os
import shutil
import subprocess

import pytest

from monitoreo import catalog, fire, report, sensors

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEE = os.path.join(ROOT, 'gee')
CAMPO = os.path.join(ROOT, 'campo', 'app', 'src', 'main', 'assets', 'www', 'lib')
S2 = {102: 'NBR', 103: 'RBR', 144: 'RdNBR'}
BANDS = ['B8A', 'B12']
# the bands of Harmonized Sentinel-2 SR in Earth Engine, so that parse_formula needs no Earth Engine
S2_BANDS = ['B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B8A', 'B9', 'B11', 'B12', 'AOT', 'WVP', 'SCL', 'TCI_R',
            'TCI_G', 'TCI_B', 'MSK_CLDPRB', 'MSK_SNWPRB', 'QA10', 'QA20', 'QA60']


def test_the_three_indices_of_sentinel2_use_b8a_and_b12(monkeypatch):
	monkeypatch.setattr(sensors, 'band_names', lambda entry: S2_BANDS)
	for ref, index in S2.items():
		e = catalog.find(None, ref=ref)
		assert (e['index'], e['sensor'], e['col']) == (index, 'Sentinel-2', 'COPERNICUS/S2_SR_HARMONIZED')
		assert e['ft'] == 'N(B8A,B12)' and e['f'] == '(B8A - B12) / (B8A + B12)' and e['m'] == 20, ref
		assert sensors.parse_formula(e) == ('nd', BANDS), ref
		assert 'B8A' in e['notes']['ft'] and ('as always' if index == 'RBR' else 'not comparable') in e['notes']['ft']
	# those found by index and sensor, as the burn severity finds them
	assert catalog.find('NBR', 'Sentinel-2')['ref'] == 102 and catalog.find('RBR', 'Sentinel-2')['ref'] == 103
	assert catalog.find('RdNBR', 'Sentinel-2')['ref'] == 144
	# Landsat and MODIS keep theirs
	assert catalog.find('NBR', 'Landsat')['ft'] == catalog.find('RdNBR', 'Landsat')['ft'] == 'N(nir,swir2)'


def test_the_thresholds_of_the_classes_do_not_change():
	assert [c[1] for c in fire.SEVERITY] == [None, -0.25, -0.1, 0.1, 0.27, 0.44, 0.66]
	assert fire.BURNED == 0.1 and fire.RDNBR_BURNED == 0.069
	assert [c[1] for c in fire.RDNBR_SEVERITY] == [None, 0.069, 0.316, 0.641]


def _method(**args):
	args = dict({'region': {'wdpa_id': 1}, 'start': '2021-06-01', 'end': '2021-09-07', 'other_start': '2021-09-16',
	             'other_end': '2021-11-30'}, **args)
	return dict(report.item_facts('burn_severity', args))['Method']


def test_the_texts_of_the_results_say_it():
	assert 'B8A and B12' in report.METHODS['burn_severity'] and 'B8A and B12' in report.METHODS['burn_severity_rdnbr']
	assert 'B8A and B12' in report.METHODS['burn_severity_rbr']
	# the change, only for the dNBR and the RdNBR of Sentinel-2 (the default sensor)
	for args, index, classes in (({}, 'dNBR', 'the USGS'), ({'sensor': 'Sentinel-2', 'index': 'RdNBR'}, 'RdNBR',
	                                                         'Miller and Thode 2007')):
		text = _method(**args)
		assert f'the {index} of Sentinel-2 of earlier versions is not comparable' in text and 'v0.3.127' in text
		assert f'the classes of {classes} do not change' in text
	assert 'Miller' not in _method()
	for args in ({'sensor': 'Landsat'}, {'sensor': 'Landsat', 'index': 'RdNBR'}, {'sensor': 'Modis', 'index': 'RdNBR'},
	             {'index': 'RBR'}):
		assert 'v0.3.127' not in _method(**args), args


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
@pytest.mark.parametrize('folder', [GEE, CAMPO])
def test_the_apps_use_b8a_and_b12(folder):
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
process.stdout.write(JSON.stringify([102, 103, 144].map(function (r) {
	var e = mo.byRef(r);
	return [e.index, e.ft, e.fk, e.fb];
}).concat(['dNBR', 'RBR', 'RdNBR'].map(function (i) {  // the entries of the burn severity of the app
	var e = mo.burnEntry(i, 'Sentinel-2');
	return [e.ref, e.fb, e.m];
}))));
"""
	run = subprocess.run(['node', '-e', script, folder], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out[:3] == [[index, 'N(B8A,B12)', 'nd', BANDS] for index in S2.values()]
	assert out[3:] == [[ref, BANDS, 20] for ref in S2]
