"""The options of Landsat and of the series, without Earth Engine: Landsat 5 and 7 harmonized with Landsat 8 and 9
(quality {'harmonize': True}, functions fitted on Collection 2 in harmonization/), Landsat 7 after the failure of its
scan line corrector (quality {'landsat7': True}) and the minimum coverage of the steps of a series (min_coverage). Which
variables take them, the errors of the others, the specs (unchanged when they are off), the dates of the images and
their gap, the datasets and references, the facts of the README, the command line and the rows of the series. The port
of gee/core.js: tests/test_coverage.py and the tests of the app."""

import json
import os
import shutil
import subprocess

import pytest

from monitoreo import catalog, cli, coverage, references, report, sensors, services, timeseries
from monitoreo import variable as variables

PERIOD = ['2010-01-01', '2015-12-31']
GAP = ['2012-06-01', '2013-02-28']  # between Landsat 5 and Landsat 8


def _spec(index, sensor, period=PERIOD, defaults=None, **quality):
	return variables.specs({'index': index, 'sensor': sensor, 'metric': 'mean', 'period': period,
	                        **({'quality': quality} if quality else {})}, defaults)[0]


FIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harmonization')


def test_the_harmonization_is_the_fit_on_collection_2():
	"""OLI = intercept + slope x TM or ETM+ on the reflectance, with the functions of harmonization/coefficients.json
	(fitted on Collection 2 by harmonization/fit_c2.py): those of ETM+ for Landsat 7, those of TM (TM to ETM+, then
	ETM+ to OLI) for Landsat 5. _harmonized does it on the raw values (scale and offset of Collection 2 Level-2), so the
	formulas read them as those of Landsat 8 and 9."""
	with open(os.path.join(FIT, 'coefficients.json')) as f:
		fit = json.load(f)
	for sensor, pair in (('ETM+', 'ETM+/OLI'), ('TM', 'TM/OLI')):
		got = {b: (c['slope'], c['intercept']) for b, c in fit[pair]['coefficients'].items()}
		assert sensors.HARMONIZE[sensor] == got, sensor
	tm, etm = fit['TM/ETM+']['coefficients'], fit['ETM+/OLI']['coefficients']
	for b, c in fit['TM/OLI']['coefficients'].items():  # the composition of both
		assert c['slope'] == pytest.approx(etm[b]['slope'] * tm[b]['slope'], abs=1e-4)
		assert c['intercept'] == pytest.approx(etm[b]['intercept'] + etm[b]['slope'] * tm[b]['intercept'], abs=1e-4)
	assert sensors.HARMONIZE_OF == {c: s for c, s in (('LANDSAT/LT05/C02/T1_L2', 'TM'), ('LANDSAT/LE07/C02/T1_L2', 'ETM+'))}
	assert set(sensors.HARMONIZE_OF) <= {c for c, _, _ in sensors.LANDSAT}
	for table in sensors.HARMONIZE.values():
		assert set(table) == set(sensors.REFLECTANCE['Landsat'])


class _RecordingEE:
	"""An ee that computes nothing and logs the collections it opens (ImageCollection of an ID) and the constants of the
	images (Image.constant), in order: what raw_collection and _harmonized ask of Earth Engine."""

	def __init__(self, log):
		self.log = log

	def __getattr__(self, name):
		if name == 'ImageCollection':
			return lambda *a, **k: (self.log.append(('collection', a[0])) if a and isinstance(a[0], str) else None) or self
		if name == 'constant':
			return lambda v: self.log.append(('constant', v)) or self
		return self

	def __call__(self, *args, **kwargs):
		return self


def test_each_collection_gets_the_functions_of_its_sensor(monkeypatch):
	"""raw_collection harmonizes Landsat 5 with the functions of TM and Landsat 7 with those of ETM+, as raw values
	(raw x slope + (intercept + (slope - 1) offset) / scale, whose reflectance is intercept + slope x the reflectance),
	and leaves Landsat 8 and 9 as they are; off, nothing is harmonized."""
	log = []
	monkeypatch.setattr(sensors, 'ee', _RecordingEE(log))
	entry = catalog.find('NDVI', 'Landsat')
	sensors.raw_collection(entry, None, '1984-01-01', '2026-01-01', {'harmonize': True})
	opened = [i for i, (kind, _) in enumerate(log) if kind == 'collection']
	scale, offset = sensors.LANDSAT_SR
	bands = list(sensors.HARMONIZE['TM'])
	for k, i in enumerate(opened):
		col = log[i][1]
		after = log[i + 1:opened[k + 1] if k + 1 < len(opened) else len(log)]
		if col not in sensors.HARMONIZE_OF:
			assert after == [], col  # Landsat 8 and 9: as they are
			continue
		table = sensors.HARMONIZE[sensors.HARMONIZE_OF[col]]
		(_, slope), (_, add) = after
		assert slope == [table[b][0] for b in bands], col
		for b, s, a in zip(bands, slope, add):
			raw = 12345.0
			assert (raw * s + a) * scale + offset == pytest.approx(table[b][1] + table[b][0] * (raw * scale + offset))
	assert {log[i][1] for i in opened} == {c for c, _, _ in sensors.LANDSAT}  # Landsat 5, 7, 8 and 9
	log.clear()
	sensors.raw_collection(entry, None, '1984-01-01', '2026-01-01', {'harmonize': False})
	assert [kind for kind, _ in log if kind == 'constant'] == []


def _fit_c2():
	import importlib.util
	spec = importlib.util.spec_from_file_location('fit_c2', os.path.join(FIT, 'fit_c2.py'))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def test_the_fit_reproduces_its_coefficients(tmp_path, capsys):
	"""harmonization/fit_c2.py on harmonization/samples.csv.gz gives harmonization/coefficients.json again (local, numpy,
	well under a second)."""
	fit = _fit_c2()
	out = tmp_path / 'coefficients.json'
	fit.main(os.path.join(FIT, 'samples.csv.gz'), os.path.join(FIT, 'points_biome_area.csv'), str(out),
	         str(tmp_path / 'results.md'))
	capsys.readouterr()
	got = json.loads(out.read_text())
	with open(os.path.join(FIT, 'coefficients.json')) as f:
		kept = json.load(f)
	assert got.keys() == kept.keys() == {'ETM+/OLI', 'TM/ETM+', 'TM/OLI'}
	for pair, fitted in kept.items():  # the same functions; the intervals and scores to the last bits of the floats
		assert got[pair]['method'] == fitted['method'] and got[pair]['coefficients'] == fitted['coefficients'], pair
		for key in ('pairs', 'points'):
			assert got[pair].get(key) == fitted.get(key), pair
		assert got[pair].get('score') == pytest.approx(fitted.get('score'), abs=1e-9), pair
		if 'ci95' in fitted:
			for band, ci in fitted['ci95'].items():
				assert all(g == pytest.approx(k, abs=1e-9) for g, k in zip(got[pair]['ci95'][band], ci)), (pair, band)


def test_the_functions_of_the_fit():
	"""RMA recovers a line when both sensors carry noise, where OLS flattens it; compose is the second function of the
	first."""
	import numpy as np
	fit = _fit_c2()
	rng = np.random.default_rng(0)
	truth = rng.uniform(0.02, 0.5, 20000)
	x = truth + rng.normal(0, 0.03, truth.size)
	y = 0.01 + 0.95 * truth + rng.normal(0, 0.03 * 0.95, truth.size)
	w = np.full(truth.size, 1 / truth.size)
	b, a = fit.fit(x, y, w, 'RMA')
	assert b == pytest.approx(0.95, abs=0.01) and a == pytest.approx(0.01, abs=0.004)
	assert fit.fit(x, y, w, 'OLS')[0] < 0.92  # attenuated by the noise of x
	first = {band: (0.9, 0.01) for band in fit.BANDS}
	then = {band: (1.1, -0.02) for band in fit.BANDS}
	X = rng.uniform(0, 0.5, (10, 6))
	assert np.allclose(fit.apply(fit.compose(first, then), X), fit.apply(then, fit.apply(first, X)))


def test_specs_keep_them_only_when_on():
	"""harmonize is on by default where it applies, and off when given false; landsat7 is off unless asked. Off, the
	spec does not keep them."""
	before = _spec('NDVI', 'Landsat')
	assert before['quality']['harmonize'] is True and 'landsat7' not in before['quality']
	assert _spec('NDVI', 'Landsat', harmonize=True) == before
	off = _spec('NDVI', 'Landsat', harmonize=False, landsat7='off')
	assert 'harmonize' not in off['quality'] and 'landsat7' not in off['quality']
	assert _spec('NDVI', 'Landsat', harmonize='no') == off
	assert _spec('NDVI', 'Landsat', defaults={'quality': {'harmonize': False}}) == off  # off for a whole recipe
	assert _spec('NDVI', 'Landsat', defaults={'quality': {'harmonize': False}}, harmonize=True) == before
	q = _spec('NDVI', 'Landsat', harmonize='yes', landsat7=True)['quality']
	assert q['harmonize'] is True and q['landsat7'] is True
	with pytest.raises(ValueError, match='true or false'):
		_spec('NDVI', 'Landsat', harmonize='maybe')


@pytest.mark.parametrize('index, sensor', [('NDVI', 'Sentinel-2'), ('NDVI', 'Modis'), ('LST', 'Landsat'),
                                           ('SCF', 'Landsat'), ('NDWI', 'Landsat'), ('NDSI', 'Landsat')])
def test_not_by_default_where_it_does_not_apply(index, sensor):
	"""The default of harmonize goes only to the variables that can have it, without an error for the others."""
	q = _spec(index, sensor, period=['2020-01-01', '2020-12-31'])['quality']
	assert 'harmonize' not in q


@pytest.mark.parametrize('index, sensor, option, match', [
	('NDVI', 'Sentinel-2', 'harmonize', 'not a variable of Landsat'), ('LST', 'Landsat', 'harmonize', 'reflectances'),
	('SCF', 'Landsat', 'harmonize', r'SCF \(Landsat\) measures snow'), ('NDWI', 'Landsat', 'harmonize', 'NDWI of open water of 0.33'),
	('NDSI', 'Landsat', 'harmonize', 'fitted on land without snow'), ('NDVI', 'Modis', 'landsat7', 'for the variables of Landsat'),
	('NDVI', 'Sentinel-2', 'landsat7', 'for the variables of Landsat')])
def test_the_others_refuse_them(index, sensor, option, match):
	with pytest.raises(ValueError, match=match):
		_spec(index, sensor, period=['2020-01-01', '2020-12-31'], **{option: True})


def test_not_for_the_variables_of_water_and_snow():
	"""The sample of the functions left out water and snow (their QA flags), so the functions were not checked on them:
	the NDWI and the NDSI of Landsat refuse harmonize, and the other indices of reflectances take it."""
	assert 'without water' in sensors.NO_HARMONIZE_MEASURES['water']
	assert 'without snow' in sensors.NO_HARMONIZE_MEASURES['snow']
	refused = {e['index'] for e in catalog.variables() if e['sensor'] == 'Landsat' and sensors.no_harmonize(e)}
	assert {'NDWI', 'NDSI'} <= refused and {'LST', 'SCF', 'SCD', 'SMOD'} <= refused
	taken = {e['index'] for e in catalog.variables() if e['sensor'] == 'Landsat' and not sensors.no_harmonize(e)}
	assert {'NDVI', 'EVI', 'LSWI', 'MSI', 'MSAVI2', 'TCB', 'TCG', 'TCW', 'ALBEDO'} <= taken
	assert not taken & (sensors.MEASURES['water'] | sensors.MEASURES['snow'])
	for index in ('NDWI', 'NDSI'):  # from the options of a whole recipe, left out without an error
		q = _spec(index, 'Landsat', defaults={'quality': {'harmonize': True}})['quality']
		assert 'harmonize' not in q, index
	row = next(r for r in services.list_variables() if r['variable'] == 'NDWI' and r['sensor'] == 'Landsat')
	assert not row.get('harmonize')  # the QGIS plugin leaves its check box off


def test_from_the_defaults_of_a_recipe_only_where_they_apply():
	"""As snow_ndsi: the options of a whole recipe go to the variables that can have them, without an error."""
	defaults = {'quality': {'harmonize': True, 'landsat7': True}}
	q = _spec('NDVI', 'Sentinel-2', period=['2020-01-01', '2020-12-31'], defaults=defaults)['quality']
	assert 'harmonize' not in q and 'landsat7' not in q
	q = _spec('LST', 'Landsat', defaults=defaults)['quality']
	assert 'harmonize' not in q and q['landsat7'] is True
	q = _spec('NDVI', 'Landsat', defaults=defaults)['quality']
	assert q['harmonize'] is True and q['landsat7'] is True


def test_landsat7_fills_the_gap_of_2012():
	with pytest.raises(ValueError, match='quality landsat7: "gap"') as e:
		_spec('NDVI', 'Landsat', period=GAP)
	assert '2012-05-06 to 2013-03-17' in str(e.value)
	assert _spec('NDVI', 'Landsat', period=GAP, landsat7=True)['quality']['landsat7'] is True
	entry = catalog.find('NDVI', 'Landsat')
	last = {p[0]: p[2] for p in coverage.parts(entry)}
	seven = {p[0]: p[2] for p in coverage.parts(entry, {'landsat7': True})}
	assert last['LANDSAT/LE07/C02/T1_L2'] == '2003-05-31' and seven['LANDSAT/LE07/C02/T1_L2'] > '2013-03-18'
	assert references.datasets('LANDSAT', tuple(GAP)) == []
	assert references.datasets('LANDSAT', tuple(GAP), {'landsat7': True}) == ['LANDSAT/LE07/C02/T1_L2']
	assert [c for c, _, _, last in sensors.landsat_parts({'landsat7': True}) if last] == []


def test_the_data_of_the_values_name_landsat7():
	spec = _spec('NDVI', 'Landsat', period=GAP, landsat7=True)
	with coverage.collect() as notes:
		coverage.used(spec, variables.entry_of(spec))
	assert 'LANDSAT/LE07/C02/T1_L2' in notes.source() and 'LC08' not in notes.source()
	index = coverage.app_index()
	assert [p[0] for p in index['landsat7']] == [c for c, _, _ in sensors.LANDSAT]


def test_references_and_facts():
	entry = catalog.find('NDVI', 'Landsat')
	ids, _ = references.of_variable(entry, {'harmonize': True})
	assert 'roy2016' in ids and 'roy2016' not in references.of_variable(entry, {'harmonize': False})[0]
	assert 'warton2006' in ids  # the reduced major axis of the functions fitted on Collection 2 (harmonization/)
	assert catalog.load()['references']['warton2006']['doi'] == '10.1017/S1464793106007007'
	for quality in ({}, None, {'clouds': False}):  # by default: cited, as variable.specs harmonizes
		assert 'roy2016' in references.of_variable(entry, quality)[0], quality
	assert 'roy2016' not in references.of_variable(catalog.find('NDWI', 'Landsat'), {})[0]
	args = {'variable': 'NDVI', 'sensor': 'Landsat', 'start': '1990-01-01', 'end': '2020-12-31'}
	assert 'Roy' in ' '.join(r['citation'] for r in references.cite('time_series', args)['references'])
	assert catalog.load()['references']['roy2016']['doi'] == '10.1016/j.rse.2015.12.024'
	spec = _spec('NDVI', 'Landsat', harmonize=True, landsat7=True)
	d = variables.describe(spec)
	assert d['harmonization'] == variables.HARMONIZE_TEXT and d['landsat7'] == variables.LANDSAT7_TEXT
	assert variables.describe(_spec('NDVI', 'Landsat'))['harmonization'] == variables.HARMONIZE_TEXT  # by default
	off = variables.describe(_spec('NDVI', 'Landsat', harmonize=False))
	assert 'harmonization' not in off and 'landsat7' not in off
	for sensor in ('ETM+', 'TM'):
		slope, intercept = sensors.HARMONIZE[sensor]['nir']
		assert f'{sensor}: OLI = ' in variables.HARMONIZE_TEXT
		assert f'{intercept:.4f} + {slope:.4f} x nir' in variables.HARMONIZE_TEXT
	assert 'Collection 2' in variables.HARMONIZE_TEXT


def test_the_minimum_coverage():
	assert timeseries.check_min_coverage(0.5) == 0.5 and timeseries.check_min_coverage('0.25') == 0.25
	for off in (None, False, '', 'off', 0):
		assert timeseries.check_min_coverage(off) is None, off
	for bad in (50, -0.1, True, 'half'):
		with pytest.raises(ValueError, match='min_coverage'):
			timeseries.check_min_coverage(bad)


def test_the_rows_without_value_have_coverage(monkeypatch):
	seen = []

	def table(spec, regions, step, metric, stat, scale, steps, crs, **kw):
		seen.append(kw)

		class FC:
			def getInfo(self):
				return {'features': [{'properties': {'date': s, 'n_images': 1}} for s in steps]}
		return FC()
	monkeypatch.setattr(timeseries, 'table', table)
	rows = timeseries._fetch(None, None, 'monthly', 'mean', 'mean', 30, ['a'], 'EPSG:32630', min_coverage=0.5)
	assert rows == [{'value': None, 'n_pixels': 0, 'coverage': 0, 'date': 'a', 'n_images': 1}]
	assert seen == [{'min_coverage': 0.5}]
	rows = timeseries._fetch(None, None, 'monthly', 'mean', 'mean', 30, ['a'], 'EPSG:32630')
	assert 'coverage' not in rows[0] and seen[-1] == {}


def test_the_services_pass_it(monkeypatch):
	got = []

	def series(spec, regions, step, metric, stat, scale, progress=None, steps=None, **kw):
		got.append(kw)
		return [], 30
	monkeypatch.setattr(timeseries, 'series', series)
	monkeypatch.setattr(services.areas, 'region', lambda r: None)
	services.time_series({'wdpa_id': 1}, 'NDVI', 'Landsat', '2014-01-01', '2014-12-31', min_coverage=0.4)
	assert got[-1] == {'min_coverage': 0.4, 'coverage': True, 'days': True}
	with pytest.raises(ValueError, match='min_coverage'):
		services.time_series({'wdpa_id': 1}, 'NDVI', 'Landsat', '2014-01-01', '2014-12-31', min_coverage=40)


def test_the_command_line(capsys):
	import argparse
	args = argparse.Namespace(harmonize=True, landsat7=True, topographic_correction=False, snow_ndsi=None)
	assert cli._topographic(args) == {'quality': {'harmonize': True, 'landsat7': True}}
	for cmd in ('series', 'trend', 'compare'):
		with pytest.raises(SystemExit):
			cli.main([cmd, '--help'])
		text = ' '.join(capsys.readouterr().out.split())
		assert '--harmonize' in text and '--landsat7' in text and '--min-coverage' in text, cmd


def test_the_facts_of_the_readme():
	args = {'variable': 'NDVI', 'sensor': 'Landsat', 'start': '1990-01-01', 'end': '2020-12-31',
	        'quality': {'harmonize': True, 'landsat7': True}, 'min_coverage': 0.5}
	facts = dict(report.item_facts('time_series', args, {'scale': 30}))
	assert facts['Landsat 5 and 7 harmonized'] == variables.HARMONIZE_TEXT
	assert facts['Landsat 7'] == variables.LANDSAT7_TEXT and '0.5' in facts['Minimum coverage']
	default = dict(args, quality={'clouds': True})  # not given: harmonized, as variable.specs does
	assert dict(report.item_facts('time_series', default, {}))['Landsat 5 and 7 harmonized'] == variables.HARMONIZE_TEXT
	for off in (dict(args, quality={'harmonize': False}), dict(args, variable='NDWI', quality={})):
		assert 'Landsat 5 and 7 harmonized' not in dict(report.item_facts('time_series', off, {})), off


GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
CORE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
function tried(f) { try { return f(); } catch (e) { return 'error'; } }
process.stdout.write(JSON.stringify({
	coverage: input.coverage.map(function (v) { return tried(function () { return mo.checkMinCoverage(v); }); }),
	harmonize: input.refs.map(function (r) { return mo.noHarmonize(mo.byRef(r)) === null; }),
	parts: [false, true, 'gap'].map(function (q) { return mo.landsatParts({landsat7: q}); }),
	table: mo.HARMONIZE, of: mo.HARMONIZE_OF}));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_takes_them_as_the_package():
	coverage = [0.5, '0.25', 1, 0, None, False, '', 'off', 50, -0.1, True, 'half']
	refs = [e['ref'] for e in catalog.variables()]
	run = subprocess.run(['node', '-e', CORE, GEE], input=json.dumps({'coverage': coverage, 'refs': refs}),
	                     capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	app = json.loads(run.stdout.strip().splitlines()[-1])

	def python(v):
		try:
			return timeseries.check_min_coverage(v)
		except ValueError:
			return 'error'

	assert app['coverage'] == [python(v) for v in coverage]
	assert app['harmonize'] == [sensors.no_harmonize(catalog.find(None, ref=r)) is None for r in refs]
	assert True in app['harmonize'] and False in app['harmonize']
	for q, parts in zip((False, True, 'gap'), app['parts']):
		assert [[c, first, last] for c, _, first, last in sensors.landsat_parts({'landsat7': q})] == \
			[[p[0], p[2], p[3]] for p in parts]
	assert {s: {k: tuple(v) for k, v in t.items()} for s, t in app['table'].items()} == sensors.HARMONIZE
	assert app['of'] == sensors.HARMONIZE_OF
