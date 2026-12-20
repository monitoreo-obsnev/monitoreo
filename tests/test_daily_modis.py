"""The daily NDWI and LSWI of MODIS (MODIS/061/MOD09GA of Terra, MYD09GA of Aqua: refs 193 to 196), with the flags of
state_1km and the largest view zenith angle (quality view_zenith, 40 degrees by default), without Earth Engine: the
catalog (the NDWI and LSWI of MODIS without collection stay those of MOD09A1), the option in the package, the command
line, the Earth Engine app and the QGIS plugin."""
import json
import os
import re
import shutil
import subprocess

import pytest

from monitoreo import catalog, cli, report, sensors, services
from monitoreo import variable as variables

from test_parameters_qgis import _panel, plugin  # noqa: F401 (the plugin of QGIS without QGIS)
from test_water_qa import _series

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEE = os.path.join(ROOT, 'gee')
TERRA, AQUA = 'MODIS/061/MOD09GA', 'MODIS/061/MYD09GA'
DAILY = {193: ('NDWI', TERRA), 194: ('NDWI', AQUA), 195: ('LSWI', TERRA), 196: ('LSWI', AQUA)}
REGION = {'wdpa_id': 1}


def _spec(index='NDWI', col=TERRA, quality=None):
	return services.make_spec(index, 'Modis', '2020-01-01', '2020-12-31', quality=quality, collection=col)


def test_the_catalog_has_the_four_and_the_defaults_stay():
	for ref, (index, col) in DAILY.items():
		e = catalog.find(index, 'Modis', col)
		assert e['ref'] == ref and e['col'] == col and e['tr'] == 'daily' and e['QA'] == 'state_1km'
		assert all(e[f'{f}_bandQA'] == 'state_1km' for f in sensors.FILTERS)
		assert not sensors.no_view_zenith(e)
	assert catalog.find('NDWI', 'Modis')['ref'] == 169 and catalog.find('LSWI', 'Modis')['ref'] == 171
	assert catalog.find('NDWI', 'Modis')['col'] == 'MODIS/061/MOD09A1'
	assert catalog.find(None, ref=193)['dr'] == '2000/02/24-now' and catalog.find(None, ref=194)['dr'] == '2002/07/04-now'


def test_catalog_js_has_them_as_the_package():
	text = open(os.path.join(GEE, 'catalog.js'), encoding='utf-8').read()
	for ref, (index, col) in DAILY.items():
		m = re.search(r'\{[^{}]*"ref": %d,[^{}]*\}' % ref, text)
		assert m, ref
		entry = m.group(0)
		assert f'"col": "{col}"' in entry and f'"index": "{index}"' in entry and '"tr": "daily"' in entry
		bands = re.search(r'"fb": \[([^\]]*)\]', entry).group(1)
		assert 'sur_refl_b02' in bands and ('sur_refl_b05' if index == 'NDWI' else 'sur_refl_b06') in bands


def test_the_view_zenith_angle_as_the_package_reads_it():
	for v, want in ((None, None), (40, 40.0), ('25', 25.0), (90, 90.0), (False, 'off'), ('off', 'off'),
	                ('no', 'off'), (0.5, 0.5)):
		assert sensors.view_zenith({'view_zenith': v}) == want, v
	assert sensors.view_zenith({}) is None and sensors.view_zenith(None) is None
	for bad in (0, -1, 95, 'far', [40], '0x1E', True):
		with pytest.raises(ValueError):
			sensors.view_zenith({'view_zenith': bad})


def test_the_spec_keeps_the_default_or_the_one_given():
	assert _spec()['quality']['view_zenith'] == sensors.VIEW_ZENITH_DEFAULT == 40
	assert _spec(quality={'view_zenith': 30})['quality']['view_zenith'] == 30
	assert _spec('LSWI', AQUA, {'view_zenith': False})['quality']['view_zenith'] is False
	assert _spec(quality={'view_zenith': 'off'})['quality']['view_zenith'] is False
	with pytest.raises(ValueError):
		_spec(quality={'view_zenith': 95})
	# the NDWI of MOD09A1 (the default), the NDVI: without it, and refused when given as a number
	assert 'view_zenith' not in _spec(col=None)['quality']
	with pytest.raises(ValueError, match='view_zenith'):
		_spec(col=None, quality={'view_zenith': 30})
	assert 'view_zenith' not in _spec(col=None, quality={'view_zenith': False})['quality']
	d = variables.describe(_spec(quality={'view_zenith': 30}))
	assert d.get('view_zenith_max') == 30


def test_the_right_axis_takes_it_only_if_it_can():
	q = {'view_zenith': 30}
	other = services._other_spec('NDWI', 'Modis', '2020-01-01', '2020-12-31', 'mean', None, q, {}, TERRA)
	assert other['quality']['view_zenith'] == 30
	other = services._other_spec('NDVI', 'Modis', '2020-01-01', '2020-12-31', 'mean', None, q, {})
	assert 'view_zenith' not in other['quality']


def test_a_profile_with_it_only_on_the_right_axis(monkeypatch):
	"""NDVI on the left, the daily NDWI on the right with {'view_zenith': 30}: the left one does without it (one quality
	for both, as _other_spec), and the daily LSWI on the left keeps it."""
	specs = []
	real = services.make_spec

	class Stop(Exception):
		pass

	def stop(*a, **k):
		raise Stop

	monkeypatch.setattr(services, 'make_spec', lambda *a, **k: specs.append(real(*a, **k)) or specs[-1])
	monkeypatch.setattr(services.areas, 'region', stop)
	for variable, collection in (('NDVI', None), ('LSWI', TERRA)):
		specs.clear()
		with pytest.raises(Stop):
			services.time_series(REGION, variable, 'Modis', '2020-01-01', '2020-12-31', doy=True,
			                     other_variable='NDWI', other_collection=TERRA, quality={'view_zenith': 30},
			                     **({'collection': collection} if collection else {}))
		left = specs[0]['quality']
		assert left.get('view_zenith') == (30 if collection else None), variable


def test_not_for_the_data_given_by_their_id():
	custom = dict(catalog.find('NDWI', 'Modis', TERRA), custom=True)
	assert sensors.no_view_zenith(custom) and sensors.view_zenith_of(custom, {}) is None
	assert 'not of the daily surface reflectance of MODIS' in sensors.no_view_zenith(catalog.find('NDVI', 'Modis'))


def test_the_rdnbr_and_the_cloud_frequency_of_modis_too():
	"""The RdNBR (its NBR before and after the fire) and the cloud frequency of the daily MOD09GA: the pixels seen at
	40° or less by default too, a number or off as the NDWI and the LSWI."""
	for e in (catalog.find('RdNBR', 'Modis'), catalog.find('CF', 'Modis')):
		assert e['col'] == TERRA and sensors.no_view_zenith(e) is None, e['index']
		assert sensors.view_zenith_of(e, {}) == 40 and sensors.view_zenith_of(e, {'view_zenith': 30}) == 30
		assert sensors.view_zenith_of(e, {'view_zenith': False}) is None
	for e in (catalog.find('CF', 'Sentinel-2'), catalog.find('NBR', 'Sentinel-2')):  # without SensorZenith
		assert sensors.no_view_zenith(e) and sensors.view_zenith_of(e, {}) is None


def test_the_command_line(monkeypatch, capsys):
	assert _series(monkeypatch, ['--collection', TERRA, '--view-zenith', '30'], 'NDWI')['quality'] == {'view_zenith': 30}
	assert _series(monkeypatch, ['--collection', TERRA, '--view-zenith', 'off'], 'NDWI')['quality'] == {'view_zenith': False}
	assert 'quality' not in _series(monkeypatch, ['--collection', TERRA], 'NDWI')
	with pytest.raises(SystemExit) as e:
		_series(monkeypatch, ['--view-zenith', '95'], 'NDWI')
	assert e.value.code == 2 and '--view-zenith' in capsys.readouterr().err
	assert cli._view_zenith('40') == 40.0 and cli._view_zenith('false') is False


def test_the_report_says_it():
	e = {'ref': 193}
	assert 'view zenith angle over 40°' in report._discarded(e, {})
	assert 'view zenith angle over 30°' in report._discarded(e, {'view_zenith': 30})
	assert 'view zenith' not in report._discarded(e, {'view_zenith': False})
	assert 'view zenith' not in report._discarded({'ref': 169}, {})


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_reads_and_checks_it_as_the_package():
	values = [None, 40, '25', ' 7.5 ', '1e1', 90, False, 'off', 0, 95, 'far', [40], '0x1E', True, '']
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
var read = input.values.map(function (v) {
	try { return mo.viewZenith(v === null ? {} : {view_zenith: v}); } catch (e) { return 'error'; }
});
var refs = input.refs.map(function (r) { return [r, mo.noViewZenith(mo.byRef(r)) ? 'no' : 'yes']; });
var custom = mo.byRef(193), copy = {};
for (var k in custom) copy[k] = custom[k];
copy.custom = true;
refs.push(['custom', mo.noViewZenith(copy) ? 'no' : 'yes', mo.spec({entry: copy, quality: {view_zenith: 30}}).quality.view_zenith]);
var specs = input.specs.map(function (c) {
	return mo.spec({ref: c[0], quality: c[1] === null ? {} : {view_zenith: c[1]}}).quality.view_zenith;
});
var found = [mo.findEntry('NDWI', 'Modis').ref, mo.findEntry('LSWI', 'Modis').ref,
	mo.findEntry('NDWI', 'Modis', 'MODIS/061/MOD09GA').ref, mo.findEntry('LSWI', 'Modis', 'MODIS/061/MYD09GA').ref];
process.stdout.write(JSON.stringify({read: read, refs: refs, specs: specs, found: found,
	default: mo.VIEW_ZENITH_DEFAULT}));
"""
	refs = [193, 194, 195, 196, 169, 171, catalog.find('NDVI', 'Modis')['ref']]
	specs = [[193, None], [193, 30], [195, False], [169, None]]
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps({'values': values, 'refs': refs, 'specs': specs}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	want = []
	for v in values:
		try:
			want.append(sensors.view_zenith({} if v is None else {'view_zenith': v}))
		except ValueError:
			want.append('error')
	assert out['read'] == want
	assert out['refs'][-1] == ['custom', 'no', None]  # the data of MOD09GA given by their ID: not theirs
	assert out['refs'][:-1] == [[r, 'no' if sensors.no_view_zenith(catalog.find(None, ref=r)) else 'yes'] for r in refs]
	assert out['specs'] == [40, 30, False, None]  # None: none for the NDWI of MOD09A1
	assert out['found'] == [169, 171, 193, 196] and out['default'] == sensors.VIEW_ZENITH_DEFAULT


def test_the_qgis_plugin(plugin, monkeypatch, tmp_path):  # noqa: F811
	rows = {(r['variable'], r.get('collection')): r for r in services.list_variables(lang='en')}
	assert rows[('NDWI', TERRA)]['view_zenith'] == 40 and 'view_zenith' not in rows[('NDWI', 'MODIS/061/MOD09A1')]
	panel = _panel(plugin, monkeypatch, tmp_path)
	assert 'view_zenith' not in panel.quality_args()  # greyed out: the variable cannot have it
	panel.view_zenith.enabled = True  # as variable_changed leaves it with the daily NDWI of MODIS
	assert 'view_zenith' not in panel.quality_args()  # the default: not written
	panel.view_zenith_degrees.setValue(30.0)
	assert panel.quality_args()['view_zenith'] == 30.0
	panel.view_zenith.setChecked(False)
	assert panel.quality_args()['view_zenith'] is False
	args = {'region': REGION, 'variable': 'NDWI', 'sensor': 'Modis', 'collection': TERRA, 'start': '2020-01-01',
	        'end': '2020-12-31'}
	for given, kept in ((25, 25.0), ('off', False), (False, False)):
		_, fields, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'view_zenith': given}))
		q = fields['quality']['value']
		assert q['filters']['view_zenith'] == kept and not reports, given
		assert panel.put_quality(q, True, 'quality') == []
		assert panel.view_zenith.isChecked() is (kept is not False)
	assert panel.view_zenith_degrees.value() == 40  # off: the default in its box
	_, _, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'view_zenith': 95}))
	assert [r['name'] for r in reports] == ['quality.view_zenith']
	panel.view_zenith.enabled = False
	_, fields, _ = plugin.dock.panel_fields('map_layer', dict(args, quality={'view_zenith': 25}))
	assert [r['name'] for r in panel.put_quality(fields['quality']['value'], True, 'quality')] == ['quality.view_zenith']


def test_the_qgis_plugin_for_the_right_axis(plugin, monkeypatch, tmp_path):  # noqa: F811
	"""The NDVI on the left and the daily NDWI of MODIS on the right axis of a seasonal profile: the view zenith angle
	enabled for that axis only (services.time_series gives it to the axis that can have it), and written only with the
	profile; without the profile or with another right axis, greyed out."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.doy_other.items.append(('NDWI (Modis, MOD09GA)', {'variable': 'NDWI', 'sensor': 'Modis', 'collection': TERRA}))
	panel.zenith_enabled()
	assert not panel.view_zenith.isEnabled()  # NDVI on the left, nothing on the right
	panel.doy.setChecked(True)
	panel.doy_other.setCurrentIndex(2)
	panel.zenith_enabled()
	assert panel.view_zenith.isEnabled() and panel.view_zenith.tip == 'Only for the variable of the right axis'
	panel.view_zenith_degrees.setValue(30.0)
	assert 'view_zenith' not in panel.quality_args()  # the left axis alone: not its option
	assert panel.quality_args(own=True, auto=True, right=True)['view_zenith'] == 30.0
	panel.doy_other.setCurrentIndex(1)  # the NDSI of Sentinel-2 on the right: greyed out again
	panel.zenith_enabled()
	assert not panel.view_zenith.isEnabled() and 'view_zenith' not in panel.quality_args(right=True)
	panel.doy_other.setCurrentIndex(2)
	panel.doy.setChecked(False)  # no profile: no right axis
	panel.zenith_enabled()
	assert not panel.view_zenith.isEnabled()
