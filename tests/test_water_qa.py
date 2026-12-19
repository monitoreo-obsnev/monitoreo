"""The suggestions of the QA about water (batch G2), without Earth Engine: the warnings of each result and the data of
its values in the viewer of results, the collection of a variable in its texts (README, HTML, viewer), the NDWI of
MODIS of the collection that goes on, the collection of the variable of the right axis, the ranges of the indices of
the catalog, Landsat 7 in the gap between Landsat 5 and Landsat 8 (quality landsat7 'gap') and the warning of its
stripes, and the warning of the open sea as a warning of the command line."""
import json
import os
import re
import shutil
import subprocess
import sys
import warnings

import pytest

from monitoreo import catalog, cli, coverage, publish, references, report, sensors, services
from monitoreo import variable as variables

from test_parameters_qgis import plugin  # noqa: F401 (the plugin of QGIS without QGIS)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEE = os.path.join(ROOT, 'gee')
VIEWER = os.path.join(os.path.dirname(publish.__file__), 'viewer', 'assets')
GAP = ['2012-06-01', '2013-02-28']  # between Landsat 5 (until 2012-05-05) and Landsat 8 (from 2013-03-18)
TERRA, AQUA, DAILY = 'MODIS/061/MOD09A1', 'MODIS/061/MYD09A1', 'MODIS/MOD09GA_006_NDWI'
LE07 = sensors.LANDSAT7['collection']


# 1. The viewer: the warnings of each result and the data of its values ---------------------------------------------

def test_the_results_of_report_json_keep_their_warnings_and_data(tmp_path):
	path = tmp_path / 'series.csv'
	path.write_text('region,date,value,n_pixels,n_images\npark,2012-06-01,0.4,5,1\n', encoding='utf-8')
	warns = ['The images of X start on 2017-03-28: its first 15 months have no data.', 'Part of the values come from '
	         'Landsat 7 after the failure of its scan line corrector', '']
	res = {'csv': str(path), 'unit': '1', 'warnings': warns + [warns[0]], 'data_source': 'LANDSAT/LE07/C02/T1_L2 (x)'}
	files = type('Files', (), {'folder': str(tmp_path), 'add': lambda self, f, *a, **k: os.path.basename(f)})()
	args = {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': GAP[0], 'end': GAP[1],
	        'step': 'monthly'}
	out = publish._results({'tool': 'time_series', 'args': args, 'result': res}, files, 0)
	assert [r['warnings'] for r in out] == [warns[:2]]  # once each, without the empty ones
	assert [r['data_source'] for r in out] == ['LANDSAT/LE07/C02/T1_L2 (x)']
	plain = publish._results({'tool': 'time_series', 'args': args, 'result': {'csv': str(path)}}, files, 0)
	assert 'warnings' not in plain[0] and 'data_source' not in plain[0]
	empty = {k: [] for k in ('variables', 'analyses', 'periods', 'files', 'sections', 'keywords')}
	rep = dict(empty, title='T', results=[dict(out[0], id='r1', title='T')])
	problems = [p for p in publish.check_report(rep) if 'warnings' in p or 'data_source' in p]
	assert problems == []
	bad = dict(empty, title='T', results=[dict(out[0], id='r1', title='T', warnings='one', data_source=['a'])])
	assert [p for p in publish.check_report(bad) if 'warnings' in p or 'data_source' in p] == [
		'result r1: warnings is a list of texts (those of its data, see _provenance)',
		'result r1: data_source is a text (the Earth Engine data of its values)']


def test_the_viewer_shows_them_on_the_card_in_both_languages():
	with open(os.path.join(VIEWER, 'report.js'), encoding='utf-8') as f:
		js = f.read()
	with open(os.path.join(VIEWER, 'viewer.css'), encoding='utf-8') as f:
		css = f.read()
	assert "class: 'result-warnings', role: 'note'" in js and 'r.warnings.map((w) => el(\'li\', {}, String(w)))' in js
	assert "L('Warnings about the data', 'Avisos sobre los datos')" in js
	assert "L('Data: ', 'Datos: '), String(r.data_source)" in js
	assert '.result-warnings {' in css and css.count('--warn-soft:') == 3  # light, and dark twice (auto and chosen)


# 2. The collection of a variable in its texts -----------------------------------------------------------------------

def test_the_texts_say_the_collection_of_every_tool():
	for tool in ('time_series', 'region_stats', 'map_layer', 'trend_map', 'download_image'):
		for col in (TERRA, AQUA, DAILY):
			args = {'region': {'wdpa_id': 1}, 'variable': 'NDWI', 'sensor': 'Modis', 'collection': col,
			        'start': '2020-01-01', 'end': '2020-12-31'}
			sensor = dict(report.item_facts(tool, args))['Sensor']
			assert sensor.endswith(f'collection {col}'), (tool, sensor)
		by_ref = dict(report.item_facts(tool, {'region': {'wdpa_id': 1}, 'variable': 'NDWI', 'sensor': 'Modis',
		                                       'ref': 170}))['Sensor']
		assert by_ref.endswith(f'collection {AQUA}')
	assert publish._entry('NDWI', 'Modis', AQUA)['col'] == AQUA and publish._entry(None, None, ref=29)['col'] == DAILY
	assert publish._entry('NDWI', 'Modis')['col'] == TERRA  # the default
	# a collection that is not one of the variable (data of Earth Engine by their ID): the variable alone
	assert publish._entry('NDVI', 'Sentinel-2', 'users/someone/x')['ref'] == catalog.find('NDVI', 'Sentinel-2')['ref']
	assert publish._entry('NDVI', 'Copernicus') is None and publish._entry(None, None) is None
	assert report._entry('NDWI', 'Modis', AQUA)['col'] == AQUA and report._entry('X', 'Y') is None
	# the variable of the right axis of a profile, with its collection
	args = {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Modis', 'doy': True, 'other_variable': 'NDWI',
	        'other_collection': AQUA, 'start': '2020-01-01', 'end': '2022-12-31', 'step': 'monthly'}
	assert publish._other_args(args)['collection'] == report._other_args(args)['collection'] == AQUA


# 3. The catalog -----------------------------------------------------------------------------------------------------

def test_the_ndwi_of_modis_is_that_which_goes_on():
	assert catalog.find('NDWI', 'Modis')['col'] == TERRA and catalog.find('ndwi', 'MODIS')['ref'] == 169
	assert catalog.find('NDWI', 'Modis', DAILY)['ref'] == 29 and catalog.find(None, ref=29)['col'] == DAILY
	assert coverage.dates(catalog.find('NDWI', 'Modis'))['end'] is None  # it goes on
	assert catalog.find('LSWI', 'Modis')['col'] == TERRA  # the first, as before
	assert 'by default MODIS/061/MOD09A1' in catalog._modis_hint('NDWI', 'Terra')
	with pytest.raises(KeyError, match='by default MODIS/061/MOD09A1'):
		catalog.find('NDWI', 'Aqua')
	for ref in (169, 170):  # its notes say so
		assert 'that of Terra (MOD09A1) is the NDWI of MODIS without collection' in catalog.find(None, ref=ref)['notes']['ft']


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_takes_the_same_ndwi_of_modis():
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
process.stdout.write(JSON.stringify([mo.findEntry('NDWI', 'Modis').ref, mo.findEntry('ndwi', 'MODIS').ref,
	mo.findEntry('NDWI', 'Modis', 'MODIS/MOD09GA_006_NDWI').ref, mo.findEntry('NDWI', 'Modis', 'MODIS/061/MYD09A1').ref,
	mo.findEntry('LSWI', 'Modis').ref, mo.findEntry('NDVI', 'Modis').ref]));
"""
	run = subprocess.run(['node', '-e', script, GEE], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	want = [catalog.find(*a)['ref'] for a in (('NDWI', 'Modis'), ('ndwi', 'MODIS'), ('NDWI', 'Modis', DAILY),
	                                          ('NDWI', 'Modis', AQUA), ('LSWI', 'Modis'), ('NDVI', 'Modis'))]
	assert json.loads(run.stdout) == want == [169, 169, 29, 170, 171, catalog.find('NDVI', 'Modis')['ref']]


def test_the_notes_have_no_todo_and_the_indices_their_range():
	for e in catalog.variables():
		for k, v in (e.get('notes') or {}).items():
			assert not re.search(r'\b(ESTO|AQUI|AQUÍ|TODO)\b', str(v)), (e['ref'], k, v)
		lo, hi = e.get('minp'), e.get('maxp')
		# a normalized difference of one image (not the indices of burn severity, of two images)
		if re.fullmatch(r'N\(\w+,\w+\)', str(e.get('ft'))) and not e.get('two_periods') and \
				isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
			assert -1 <= lo < hi <= 1, (e['ref'], e['index'], lo, hi)  # a normalized difference
	assert catalog.find(None, ref=29)['notes']['dr'].startswith('The daily NDWI of MODIS')  # the note kept
	assert catalog.find(None, ref=24)['notes']['aux'].startswith('One Landsat satellite')
	assert [(catalog.find(None, ref=r)['minp'], catalog.find(None, ref=r)['maxp']) for r in (3, 5, 9, 11, 20, 24)] == \
		[(-0.4, 0.6), (0, 1), (-1, 1), (0, 1), (-0.2, 1), (-0.2, 1)]


def test_the_ranges_of_the_app_are_those_of_the_catalog():
	"""catalog.js of the app and of the field app (gee/build.py, which computes in Earth Engine for other fields) has the
	minp and maxp of catalog.json."""
	want = {e['ref']: (e.get('minp'), e.get('maxp')) for e in catalog.variables()}
	for path in (os.path.join(GEE, 'catalog.js'),
	             os.path.join(ROOT, 'campo', 'app', 'src', 'main', 'assets', 'www', 'lib', 'catalog.js')):
		if not os.path.exists(path):
			continue
		with open(path, encoding='utf-8') as f:
			text = f.read()
		data = json.loads(text[text.index('{'):text.rindex('}') + 1])
		got = {e['ref']: (e.get('minp'), e.get('maxp')) for e in data['variables']}
		assert got == want, path


def test_the_right_axis_takes_its_collection(monkeypatch):
	spec = services._other_spec('NDWI', 'Modis', '2020-01-01', '2020-12-31', 'mean', None, {}, {}, AQUA)
	assert spec['collection'] == AQUA or variables.entry_of(spec)['col'] == AQUA
	assert variables.entry_of(services._other_spec('NDWI', 'Modis', '2020-01-01', '2020-12-31', 'mean', None, {},
	                                               {}))['col'] == TERRA
	with pytest.raises(ValueError, match='give other_variable'):
		services.time_series({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', '2020-01-01', '2020-12-31', doy=True,
		                     other_collection=AQUA)
	with pytest.raises(ValueError, match='other_collection: only for the chart by day of the year'):
		services.time_series({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', '2020-01-01', '2020-12-31', other_variable='NDWI',
		                     other_collection=AQUA)
	got = _series(monkeypatch, ['--doy', '--other-variable', 'NDWI', '--other-collection', AQUA])
	assert got['other_collection'] == AQUA and got['other_variable'] == 'NDWI'
	text = references.cite('time_series', {'variable': 'NDVI', 'sensor': 'Modis', 'doy': True, 'start': '2020-01-01',
	                                       'end': '2020-12-31', 'other_variable': 'NDWI', 'other_collection': AQUA})
	assert any(AQUA in str(c) or 'MYD09A1' in str(c) for c in text['references'])


def _series(monkeypatch, more, variable='NDVI', sensor='Modis', period=('2020-01-01', '2020-12-31')):
	"""The arguments that monitoreo series with the options MORE gives to services.time_series (faked)."""
	calls = []

	def fake(region, **kw):
		calls.append(kw)
		return {'rows': [], 'profile': [], 'variables': [], 'units': {}, 'scales': {}, 'csv': None, 'chart': None,
		        'scale': 10.0, 'unit': '', 'title': 't', 'ylim': None, 'other_ylim': None}
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	monkeypatch.setattr(services, 'time_series', fake)
	try:
		cli.main(['series', variable, '--sensor', sensor, '--region', json.dumps({'wdpa_id': 1}), '--start', period[0],
		          '--end', period[1]] + more)
	except SystemExit as e:  # the printing of the fake answer
		if e.code not in (0, None) and not calls:
			raise
	return calls[-1]


def test_the_right_axis_of_qgis_has_each_collection(plugin):  # noqa: F811
	dock = plugin.dock
	items = dock.right_axis_items(services.list_variables(lang='en'))
	ndwi = [(v['collection'], v['several']) for v in items if (v['variable'], v['sensor']) == ('NDWI', 'Modis')]
	assert ndwi == [(TERRA, True), (DAILY, True), (AQUA, True), ('MODIS/061/MOD09GA', True),
	                ('MODIS/061/MYD09GA', True)]  # first the default, what no collection means
	assert [v['several'] for v in items if (v['variable'], v['sensor']) == ('NDVI', 'Sentinel-2')] == [False]
	assert not any(v.get('static') for v in items)
	keys = [(v['variable'], v['sensor'], v['collection']) for v in items]
	assert len(keys) == len(set(keys))  # once each collection: the two LST of MOD11A1, the first one (as catalog.find)
	terra, aqua = ({'variable': 'NDWI', 'sensor': 'Modis', 'collection': c} for c in (TERRA, AQUA))
	assert dock.right_axis_ok(aqua, 'mean', terra) and not dock.right_axis_ok(terra, 'mean', terra)
	assert not dock.right_axis_ok({'variable': 'NDWI', 'sensor': 'Modis'}, 'mean', terra)  # no collection: Terra


# 4. Landsat 7 -------------------------------------------------------------------------------------------------------

def test_the_modes_of_landsat7():
	for v, want in ((True, 'all'), ('true', 'all'), ('yes', 'all'), ('all', 'all'), ('gap', 'gap'), (' GAP ', 'gap'),
	                (False, None), (None, None), ('no', None), ('', None), (0, None)):
		assert sensors.landsat7_mode({'landsat7': v}) == want, v
		assert sensors.landsat7({'landsat7': v}) is (want is not None)
	with pytest.raises(ValueError, match='quality landsat7: true .* "gap"'):
		sensors.landsat7_mode({'landsat7': 'gaps'})
	parts = sensors.landsat_parts({'landsat7': 'gap'})
	assert [(c, first, last) for c, _, first, last in parts if c == LE07] == [(LE07, None, '2003-06-01'),
	                                                                          (LE07, '2011-11-18', '2013-03-18')]
	assert [(c, last) for c, _, _, last in sensors.landsat_parts({'landsat7': True}) if c == LE07] == [(LE07, None)]
	assert [(c, last) for c, _, _, last in sensors.landsat_parts()] == [(c, last) for c, _, last in sensors.LANDSAT]


def _check(start, end, quality=None, index='NDVI'):
	entry = catalog.find(index, 'Landsat')
	spec = {'period': [start, end], 'season': None, 'quality': dict(quality or {})}
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		return coverage.check(spec, entry)


def test_landsat7_only_in_the_gap():
	entry = catalog.find('NDVI', 'Landsat')
	seven = [p for p in coverage.parts(entry, {'landsat7': 'gap'}) if p[0] == LE07]
	assert [p[1:] for p in seven][1] == ('2011-11-18', '2013-03-17') and seven[0][2] == '2003-05-31'
	with pytest.raises(ValueError, match='quality landsat7: "gap"'):
		_check(*GAP)
	stripes = _check(*GAP, {'landsat7': 'gap'})
	assert len(stripes) == 1 and stripes[0].startswith('Part of the values come from Landsat 7 after the failure of its '
	                                                   'scan line corrector on 2003-05-31 (quality landsat7: gap): its '
	                                                   'images of 2012-06-01 to 2013-02-28 have about 22 % of their '
	                                                   'pixels without data')
	assert 'Roy et al. 2016, https://doi.org/10.1016/j.rse.2015.12.024' in stripes[0]
	assert _check('2015-01-01', '2020-12-31', {'landsat7': 'gap'}) == []  # Landsat 8 and 9 alone
	assert _check('2000-01-01', '2002-12-31', {'landsat7': 'gap'}) == []  # Landsat 7 before its failure
	everything = _check('2015-01-01', '2020-12-31', {'landsat7': True})
	assert any('its images of 2015-01-01 to 2020-12-31 have about 22 %' in w for w in everything)
	assert _check('2015-01-01', '2020-12-31') == []
	assert references.datasets('LANDSAT', tuple(GAP), {'landsat7': 'gap'}) == [LE07]
	assert LE07 not in references.datasets('LANDSAT', ('2015-01-01', '2020-12-31'), {'landsat7': 'gap'})
	assert references.datasets('LANDSAT', ('1999-06-01', '2013-12-31'), {'landsat7': 'gap'}).count(LE07) == 1
	with coverage.collect() as notes:
		coverage.used({'period': GAP, 'quality': {'landsat7': 'gap'}}, entry)
	assert notes.source().count(LE07) == 1 and 'LC08' not in notes.source()


def test_the_warning_is_a_warning_of_its_own():
	assert issubclass(coverage.Landsat7Warning, coverage.DataDatesWarning)
	with pytest.warns(coverage.Landsat7Warning, match='scan line corrector'):
		coverage.check({'period': GAP, 'season': None, 'quality': {'landsat7': 'gap'}}, catalog.find('NDVI', 'Landsat'))


def test_roy_2016_is_cited_with_landsat7():
	ndwi = catalog.find('NDWI', 'Landsat')  # not harmonized (it measures water): cited for Landsat 7 alone
	ids, _ = references.of_variable(ndwi, {'landsat7': 'gap'}, ('2012-01-01', '2013-12-31'))
	assert 'roy2016' in ids and ids.count('roy2016') == 1
	assert 'roy2016' not in references.of_variable(ndwi, {}, ('2015-01-01', '2016-12-31'))[0]
	ndvi = catalog.find('NDVI', 'Landsat')
	assert references.of_variable(ndvi, {'landsat7': True}, ('2012-01-01', '2013-12-31'))[0].count('roy2016') == 1
	assert catalog.load()['references']['roy2016']['doi'] == '10.1016/j.rse.2015.12.024'


def test_the_tools_take_the_gap(monkeypatch, capsys):
	assert _series(monkeypatch, ['--landsat7-gap'], 'NDVI', 'Landsat', GAP)['quality'] == {'landsat7': 'gap'}
	assert _series(monkeypatch, ['--landsat7'], 'NDVI', 'Landsat', GAP)['quality'] == {'landsat7': True}
	with pytest.raises(SystemExit) as e:
		_series(monkeypatch, ['--landsat7', '--landsat7-gap'], 'NDVI', 'Landsat', GAP)
	assert e.value.code == 2 and 'not allowed with argument' in capsys.readouterr().err
	# a flag without a value: the variable after it stays the variable (as before the mode gap)
	calls = []
	monkeypatch.setattr(services, 'time_series', lambda region, **kw: calls.append(kw) or {
		'rows': [], 'profile': [], 'variables': [], 'units': {}, 'scales': {}, 'csv': None, 'chart': None,
		'scale': 30.0, 'unit': '', 'title': 't', 'ylim': None, 'other_ylim': None})
	for flag in ('--landsat7', '--landsat7-gap'):
		try:
			cli.main(['series', flag, 'NDVI', '--sensor', 'Landsat', '--region', json.dumps({'wdpa_id': 1}),
			          '--start', GAP[0], '--end', GAP[1]])
		except SystemExit as e:
			assert e.code in (0, None)
		assert (calls[-1]['variable'], calls[-1]['sensor']) == ('NDVI', 'Landsat')  # args.source
	assert [c['quality']['landsat7'] for c in calls] == [True, 'gap']
	# the Python package computes the mode: make_spec keeps 'gap' (and true as before)
	for given, kept in (('gap', 'gap'), (' GAP', 'gap'), (True, True), ('all', True), ('yes', True)):
		with warnings.catch_warnings():
			warnings.simplefilter('ignore')
			spec = services.make_spec('NDVI', 'Landsat', GAP[0], GAP[1], quality={'landsat7': given})
		assert spec['quality']['landsat7'] == kept, given
	assert 'landsat7' not in services.make_spec('NDVI', 'Landsat', '2015-01-01', '2015-12-31',
	                                            quality={'landsat7': False})['quality']
	with pytest.raises(ValueError, match='quality landsat7: true'):
		services.make_spec('NDVI', 'Landsat', GAP[0], GAP[1], quality={'landsat7': 'gaps'})
	assert variables.landsat7_text({'landsat7': 'gap'}) == variables.LANDSAT7_GAP_TEXT
	assert variables.landsat7_text({'landsat7': True}) == variables.LANDSAT7_TEXT
	assert variables.landsat7_text({}) is None
	facts = dict(report.item_facts('time_series', {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Landsat',
	                                               'start': GAP[0], 'end': GAP[1], 'quality': {'landsat7': 'gap'}}))
	assert facts['Landsat 7'] == variables.LANDSAT7_GAP_TEXT and '2011-11-18 to 2013-03-17' in facts['Landsat 7']


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_checks_the_gap_as_the_package():
	cases = [(GAP, 'gap'), (GAP, True), (GAP, False), (['2015-01-01', '2020-12-31'], 'gap'),
	         (['2015-01-01', '2020-12-31'], True), (['2000-01-01', '2002-12-31'], 'gap'), (['2011-01-01', '2014-12-31'], 'gap')]
	ref = catalog.find('NDVI', 'Landsat')['ref']
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
var out = input.cases.map(function (c) {
	mo.resetNotes();
	var s = {ref: input.ref, period: c[0], season: null, quality: {landsat7: c[1]}};
	try {
		var w = mo.checkPeriod(s);
		mo.used(s);
		return {value: w, source: mo.sourceText()};
	} catch (e) {
		return {error: e.message};
	}
});
out.push(['gap', 'GAP', true, 'all', false, 'no'].map(function (v) { return mo.landsat7Mode({landsat7: v}); }));
var bad;
try { mo.landsat7Mode({landsat7: 'gaps'}); } catch (e) { bad = e.message; }
out.push(bad);
process.stdout.write(JSON.stringify(out));
"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps({'cases': cases, 'ref': ref}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	entry = catalog.find(None, ref=ref)
	for (period, q), app in zip(cases, out):
		spec = {'period': period, 'season': None, 'quality': {'landsat7': q}}
		try:
			with coverage.collect() as notes, warnings.catch_warnings():
				warnings.simplefilter('ignore')
				want = {'value': coverage.check(spec, entry)}
				coverage.used(spec, entry)
			want['source'] = notes.source()
		except ValueError as e:
			want = {'error': str(e)}
		assert app == want, (period, q)
	assert out[-2] == ['gap', 'gap', 'all', 'all', None, None]
	with pytest.raises(ValueError) as e:
		sensors.landsat7_mode({'landsat7': 'gaps'})
	assert out[-1] == str(e.value)


# 5. The warning of the open sea, a warning of the command line ------------------------------------------------------

def test_the_sea_warning_is_a_python_warning(monkeypatch):
	monkeypatch.setattr(services, 'sea_warning', lambda a: 'NDVI of Modis has no data over the open sea: x.')

	@services._cited
	def region_stats(region, variable=None, sensor=None):
		return {}

	monkeypatch.setattr(services.references, 'cite', lambda *a, **k: {})
	with pytest.warns(coverage.DataDatesWarning, match='no data over the open sea'):
		out = region_stats({'sea': 'x'}, 'NDVI', 'Modis')
	assert out['warnings'] == ['NDVI of Modis has no data over the open sea: x.']


def test_the_r_functions_give_their_warnings():
	with open(os.path.join(ROOT, 'r', 'monitoreo', 'R', 'monitoreo.R'), encoding='utf-8') as f:
		r = f.read()

	def body(name):
		start = r.index(f'{name} <- function(')
		return r[start:r.index('\n}\n', start)]

	assert 'answer(services()$recovery_map(' in body('mo_recovery_map')
	assert 'answer(res)' in body('mo_control_ring')
	assert 'if (is.list(out)) data_warnings(out)' in body('mo_run_parameters')
	assert 'other_collection = other_collection' in body('mo_time_series')


def test_the_variable_of_qgis_without_collection_is_the_default_one(plugin):  # noqa: F811
	# parameters without collection (command line, MCP, Earth Engine app) open in QGIS the entry of catalog.find
	from monitoreo_qgis import dock as module
	row = module.variable_row({'variable': 'ndwi', 'sensor': 'MODIS'})
	assert row['ref'] == catalog.find('NDWI', 'Modis')['ref'] and row['collection'] == 'MODIS/061/MOD09A1'
	assert module.variable_row({'variable': 'NDWI', 'sensor': 'Modis',
	                            'collection': 'MODIS/MOD09GA_006_NDWI'})['collection'] == 'MODIS/MOD09GA_006_NDWI'
	daily = catalog.find('NDWI', 'Modis', 'MODIS/MOD09GA_006_NDWI')['ref']
	assert module.variable_row({'variable': 'NDWI', 'sensor': 'Modis', 'ref': daily})['ref'] == daily
	assert module.variable_row({'variable': 'NDVI', 'sensor': 'Sentinel-2'})['ref'] == catalog.find('NDVI', 'Sentinel-2')['ref']
	assert module.variable_row({'variable': 'RBR', 'sensor': 'Sentinel-2'}) is None


def test_the_recipe_files_of_the_old_default_ndwi_are_made_again():
	from monitoreo import recipe
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		spec = services.make_spec('NDWI', 'Modis', '2020-01-01', '2020-12-31')
		ndvi = services.make_spec('NDVI', 'Modis', '2020-01-01', '2020-12-31')
	old = json.loads(json.dumps({k: v for k, v in spec.items() if k != 'file'}, sort_keys=True))  # before G2
	assert recipe.spec_key(spec) != old and recipe.spec_key(spec)['collection'] == 'MODIS/061/MOD09A1'
	assert recipe.spec_key(dict(spec, collection='MODIS/MOD09GA_006_NDWI'))['collection'] == 'MODIS/MOD09GA_006_NDWI'
	assert recipe.spec_key(ndvi) == json.loads(json.dumps({k: v for k, v in ndvi.items() if k != 'file'},
	                                                      sort_keys=True))  # the others: the same records
