"""The tide in the images of Sentinel-2 and Landsat: the warning of the regions with tidal land (coverage.tide_warning,
services.tide_warning) and the yearly values without its cycle (monitoreo.tides, tide='m2' of time_series and trend_table), in the
package and in the core of the Earth Engine app. Without Earth Engine, but for the last ones."""

import csv
import datetime as dt
import inspect
import json
import math
import os
import random
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, coverage, references, report, report_es, services, tides, warnings_es

from test_open_water_mean import NODE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEE = os.path.join(ROOT, 'gee')
CALL = {'region': {'bbox': [-3.5, 43.41, -3.42, 43.47]}, 'variable': 'WAVI', 'sensor': 'Sentinel-2', 'start': '2017-01-01',
        'end': '2026-12-31', 'season': ['07-01', '09-30'], 'step': 'annual', 'metric': 'mean'}
WINDOWS = [(y, dt.date(y, 7, 1), dt.date(y, 10, 1)) for y in range(2017, 2027)]
LEVEL = {y: 0.2 + 0.01 * (y - 2017) for y in range(2017, 2027)}


def series(size=0.1, noise=0.01, each=8, region='a marsh', seed=1, period=tides.PERIOD):
	"""The daily rows of summers with EACH images on random days, of a region with a trend of 0.01 a year and a tide of SIZE."""
	rng, rows = random.Random(seed), []
	for y, a, _ in WINDOWS:
		for k in sorted(rng.sample(range(92), each)):
			d = a + dt.timedelta(days=k)
			tide = size * math.cos(2 * math.pi * (d - tides.ORIGIN).days / period + 1)
			rows.append({'region': region, 'date': d.isoformat(), 'value': LEVEL[y] + tide + rng.gauss(0, noise), 'n_pixels': 100,
			             'n_images': 1, 'coverage': 0.95})
	return rows


def error(rows, key='value'):
	"""The mean error of the yearly values of ROWS around the trend, without the mean of both."""
	diff = [r[key] - LEVEL[r['year']] for r in rows]
	mean = sum(diff) / len(diff)
	return sum(abs(d - mean) for d in diff) / len(diff)


def test_the_period_is_that_of_the_spring_and_neap_tides():
	assert tides.PERIOD == pytest.approx(14.765, abs=0.001)


def test_a_known_tide_is_taken_out():
	rows, [info] = tides.years(series(), WINDOWS)
	assert info['applied'] and info['n'] == 80 and info['years'] == 10 and 'reason' not in info
	assert info['amplitude'] == pytest.approx(0.1, abs=0.005) and info['r2_out'] > 0.95 and info['r2'] >= info['r2_out']
	assert error(rows) < 0.005 < 0.01 < error(rows, 'value_images')
	assert [r['n_images'] for r in rows] == [8] * 10 and [r['year'] for r in rows] == list(range(2017, 2027))
	assert all(r['seen'][0] <= r['seen'][1] for r in rows)


def test_without_a_tide_the_values_stay():
	"""Where there is no cycle it is hardly ever applied (MIN_R2), and the values are then the means of the images."""
	applied = 0
	for seed in range(60):
		rows, [info] = tides.years(series(size=0, seed=seed), WINDOWS)
		applied += info['applied']
		if not info['applied']:
			assert info['reason'] == 'no_cycle' and all(r['value'] == r['value_images'] for r in rows)
	assert applied <= 4
	other = tides.years(series(period=23), WINDOWS)[1][0]  # a cycle, but not that of the tide
	assert not other['applied'] and other['r2_out'] < tides.MIN_R2['Sentinel-2']


def test_the_images_left_out_of_the_fit():
	"""r2_out is that of predicting each image from a fit without it, not only its formula."""
	rows = series(size=0.02, noise=0.02, each=5)
	images = [(dt.date.fromisoformat(r['date']), int(r['date'][:4]), r['value']) for r in rows]
	info = tides.fit(images)
	assert 0 < info['r2_out'] < info['r2'] < 1
	numpy = pytest.importorskip('numpy')
	years = sorted({y for _, y, _ in images})
	of = [(d - dt.date(y, 1, 1)).days for d, y, _ in images]
	t = [2 * math.pi * (d - tides.ORIGIN).days / tides.PERIOD for d, _, _ in images]
	base = numpy.array([[float(y == k) for k in years] + [(u - 226) / 45, ((u - 226) / 45) ** 2] for (_, y, _), u in zip(images, of)])
	whole = numpy.hstack([base, [[math.cos(x), math.sin(x)] for x in t]])
	v = numpy.array([x for _, _, x in images])

	def press(x):
		out = 0
		for i in range(len(v)):
			keep = numpy.arange(len(v)) != i
			out += float(v[i] - x[i] @ numpy.linalg.lstsq(x[keep], v[keep], rcond=None)[0]) ** 2
		return out
	assert info['r2_out'] == pytest.approx(1 - press(whole) / press(base), abs=1e-6)


def test_few_images_and_images_in_one_part_of_the_cycle():
	info = tides.years(series(each=2), WINDOWS)[1][0]
	assert not info['applied'] and info['reason'] == 'few' and info['n'] == 0
	rows = []  # each year, its images at one moment of the cycle: the tide cannot be told from the year
	for k, (y, a, _) in enumerate(WINDOWS):
		first = math.ceil((a - tides.ORIGIN).days / tides.PERIOD) + k / 10
		for i in range(5):
			d = tides.ORIGIN + dt.timedelta(days=round((first + i) * tides.PERIOD))
			rows.append({'region': 'a marsh', 'date': d.isoformat(), 'value': 0.1 * k + 0.001 * i, 'coverage': 1, 'n_pixels': 9})
	info = tides.years(rows, WINDOWS)[1][0]
	assert not info['applied'] and info['reason'] == 'spread' and info['spread'] < tides.MIN_SPREAD


def test_the_images_that_see_little_and_the_years_without_value():
	rows = series()
	for r in rows:
		if r['date'] < '2018':
			r['coverage'] = 0.3
	rows[1]['coverage'] = rows[2]['coverage'] = 0.9
	out, found = tides.years(rows, WINDOWS)
	assert out[0]['n_images'] == 2 and out[0]['value'] is None and found[0]['n'] == 72
	text = tides.warning(found, out)
	assert text == 'Years without a value, with fewer than 3 images that see enough of the region: 2017.'
	assert warnings_es.spanish(text) == 'Años sin valor, con menos de 3 imágenes que ven bastante de la región: 2017.'


def test_each_region_on_its_own():
	out, found = tides.years(series() + series(size=0, region='the land', seed=3), WINDOWS)
	assert [(i['region'], i['applied']) for i in found] == [('a marsh', True), ('the land', False)]
	assert tides.title(found) == ' | without the tide (M2) in a marsh' and tides.title(found[:1]) == ' | without the tide (M2)'
	assert tides.title(found[1:]) == '' and tides.note(found[1:]) is None
	assert 'the land' not in tides.note(found) and 'se ha quitado la marea' in tides.note(found, 'es')
	text = tides.warning(found, out)
	assert text.startswith('the land: the tide was not taken out') and 'a marsh' not in text
	for info in (found[1], dict(found[1], reason='few'), dict(found[1], reason='spread')):
		assert warnings_es.spanish(tides.warning([info], [])) == tides.text(info, 'es')


def test_what_is_refused_before_earth_engine():
	source = {}
	assert services.check_tide('m2', 'WAVI', 'Sentinel-2', 'annual', 'mean', source, ring=None, doy=False) == 'm2'
	assert services.check_tide(None, 'NDVI', 'Modis', 'monthly', 'max', source) is None
	for args, text in (({'sensor': 'Modis', 'variable': 'NDVI'}, 'only for the variables of Sentinel-2 and Landsat'),
	                   ({'step': 'monthly'}, 'step annual'), ({'metric': 'median'}, 'metric mean'),
	                   ({'variable': 'NDSI'}, 'not for NDSI'), ({'tide': 's2'}, 'unknown tide'), ({'min_coverage': 0}, 'min_coverage')):
		with pytest.raises(ValueError, match=text):
			services.time_series(**dict(CALL, tide='m2', **args) if 'tide' not in args else dict(CALL, **args))
	for args in ({'deseasonalize': True}, {'common_pixels': True}, {'min_coverage': 0.5}, {'check_metric': True}):
		with pytest.raises(ValueError, match=next(iter(args))):
			services.trend_table(**dict(CALL, tide='m2', **args))


def test_landsat_when_its_hour_changed():
	"""Landsat 5 and the last years of Landsat 7 passed at other hours: another phase of the tide in each year."""
	landsat = dict(variable='NDVI', sensor='Landsat', step='annual', metric='mean', source={})
	for period, moved in ((('1985-01-01', '2026-12-31'), 54), (('2000-01-01', '2026-12-31'), None)):
		with pytest.raises(ValueError, match=f'up to {moved or ""}.* minutes apart.*from 2013'):
			services.check_tide('m2', period=period, season=['07-01', '09-30'], **landsat)
	for period in (('2013-01-01', '2026-12-31'), ('2005-01-01', '2019-12-31')):
		assert services.check_tide('m2', period=period, **landsat) == 'm2'


def test_a_single_landsat_needs_a_clearer_cycle():
	"""At 16 days between images the cycle looks like a slow wave, which a season without tide can imitate: MIN_R2."""
	rows = series(size=0.03, noise=0.03)
	info = tides.years(rows, WINDOWS)[1][0]
	assert tides.MIN_R2['Landsat'] > tides.MIN_R2['Sentinel-2'] and info['applied']
	strict = tides.years(rows, WINDOWS, info['r2_out'] + 0.01)[1][0]
	assert not strict['applied'] and strict['reason'] == 'no_cycle' and strict['r2_out'] == info['r2_out']


def test_a_region_without_images_is_said():
	rows, found = tides.years([], WINDOWS, names=['a marsh'])
	assert len(rows) == 10 and all(r['value'] is None for r in rows) and 'only 0 images' in tides.warning(found, rows)


def test_the_water_filter_is_one_mask():
	"""The water flagged in each image is the tide itself: by default, the permanent water instead."""
	sig = inspect.signature(services.time_series.__wrapped__)

	def quality(**args):
		positional, named = services.with_tide(sig, (), dict(CALL, **args))
		return {**dict(zip(sig.parameters, positional)), **named}.get('quality')
	assert quality(tide='m2', variable='NDVI') == {'water': 'permanent'}
	assert quality(tide='m2', variable='NDVI', quality={'water': True, 'snow': False}) == {'water': 'permanent', 'snow': False}
	for given in ({'water': 'qa'}, {'water': False}):
		assert quality(tide='m2', variable='NDVI', quality=given) == given
	assert not quality(tide='m2')  # the WAVI, whose filter of the water is off
	assert not quality(variable='NDVI')


@pytest.fixture
def computed(monkeypatch, tmp_path):
	"""time_series and trend_table without Earth Engine: their daily values are those of series()."""
	asked = []

	def daily(spec, regions, step, metric, stat, scale, progress, **more):
		asked.append((step, metric, spec['quality']))
		return series() + series(size=0, region='the land', seed=3), 10

	class Regions:
		def geometry(self):
			return None
	monkeypatch.setattr(services.timeseries, 'series', daily)
	monkeypatch.setattr(services.areas, 'region', lambda r: Regions())
	monkeypatch.setattr(services, 'valid_area_warnings', lambda a: [])
	monkeypatch.setattr(services, '_tidal_share', lambda a: pytest.fail('the tide is asked: no warning of the map'))
	return asked


def test_the_series_and_the_trend_without_the_tide(computed, tmp_path):
	with pytest.warns(coverage.TideWarning, match='the land: the tide was not taken out'):
		out = services.time_series(**CALL, tide='M2', csv=str(tmp_path / 's.csv'))
	assert [x[:2] for x in computed] == [('daily', 'mean')]
	assert len(out['rows']) == 20 and out['title'].endswith('without the tide (M2) in a marsh') and out['tide_note'].startswith('a marsh: ')
	assert {'eleveld2014', 'bishoptaylor2019'} <= {r['id'] for r in out['references']}
	with open(out['csv'], encoding='utf-8') as f:
		head, first = f.readline().strip().split(','), f.readline().strip().split(',')
	got = dict(zip(head, first))
	assert got['tide_applied'] == '1' and float(got['tide_r2_out']) > 0.9 and got['tide'] == 'm2' and got['value_images'] != got['value']
	with open(out['readme'], encoding='utf-8') as f:
		text = f.read()
	assert 'tide_amplitude' in text and '14.77 days' in text
	with pytest.warns(coverage.TideWarning):
		table = services.trend_table(**CALL, tide='m2', csv=str(tmp_path / 't.csv'))
	marsh = next(r for r in table['rows'] if r['region'] == 'a marsh')
	with open(table['csv'], encoding='utf-8') as f:  # what was done in each region, not only what was asked
		lines = list(csv.DictReader(f))
	assert {x['region']: x['tide_applied'] for x in lines} == {'a marsh': '1', 'the land': '0'}
	assert marsh['slope'] == pytest.approx(0.01, abs=0.002) and marsh['significant'] and table['tide_note'] == out['tide_note']
	assert all(r['value_images'] is not None for r in table['yearly'])
	fact = dict(report.item_facts('trend_table', dict(CALL, tide='m2'), table))['Tide']
	assert 'in 1 of the 2 regions' in fact
	for pattern, spanish in report_es.RULES['Tide']:
		assert re.sub(pattern, spanish, fact).startswith('el ciclo de 14,77 días') and 'en 1 de las 2 regiones' in re.sub(pattern, spanish, fact)


# The warning of the regions with tidal land ------------------------------------------------------------------------

def test_the_limit_and_the_words():
	assert coverage.tide_warning(None) is None and coverage.tide_warning(0.049) is None
	text = coverage.tide_warning(0.377)
	assert text.startswith('About 38 % of the region is land that the tide can cover') and 'do not correct it' in text and 'tide m2' in text
	assert warnings_es.spanish(text).startswith('Alrededor del 38 % de la región es tierra que la marea puede cubrir')


def test_the_variables_and_the_tools_that_warn(monkeypatch):
	counted = {(e['index'], e['sensor']) for e in catalog.variables() if coverage.tide_counts(e)}
	assert {s for _, s in counted} == {'Sentinel-2', 'Landsat'} and {('WAVI', 'Sentinel-2'), ('NDVI', 'Landsat'), ('LST', 'Landsat')} <= counted
	assert not {'NDSI', 'Chl-a', 'SCF'} & {i for i, _ in counted}
	asked = []
	monkeypatch.setattr(services, '_tidal_share', lambda args: asked.append(args) or 0.4)
	for tool in services.OF_THE_REGION + coverage.CHANGES:
		assert hasattr(services, tool) and services.tide_warning(tool, CALL), tool
	assert services.tide_warning('area_by_class', dict(CALL, breaks=[0.1]))
	assert services.tide_warning('time_series', dict(CALL, variable='NDVI', sensor='Modis', other_variable='WAVI', other_sensor='Sentinel-2'))
	n = len(asked)
	for tool, args in (('map_layer', CALL), ('region_stats', CALL), ('time_series', dict(CALL, variable='NDVI', sensor='Modis')),
	                   ('time_series', dict(CALL, tide='m2')), ('time_series', dict(CALL, metric='count')),
	                   ('area_by_class', dict(CALL, step=None)), ('area_by_class', dict(CALL, landcover='CORINE'))):
		assert services.tide_warning(tool, args) is None, (tool, args)
	assert len(asked) == n  # Earth Engine is asked nothing for them

	def fails(args):
		raise RuntimeError('Computation timed out')
	monkeypatch.setattr(services, '_tidal_share', fails)
	assert services.tide_warning('time_series', CALL) is None


def test_it_goes_in_the_answer_with_its_reference(monkeypatch):
	monkeypatch.setattr(services, '_tidal_share', lambda args: 0.4)

	def time_series(region, variable=None, sensor=None, start=None, end=None, season=None, step=None, metric=None, **source):
		return {'rows': []}
	with pytest.warns(coverage.TideWarning, match='About 40 %'):
		out = services._cited(time_series)(**CALL)
	assert sum('the tide can cover' in w for w in out['warnings']) == 1 and 'murray2022' in [r['id'] for r in out['references']]


def test_every_tool_has_the_option():
	from monitoreo import cli, mcp_server
	for name in ('time_series', 'trend_table'):
		assert 'tide' in inspect.signature(getattr(services, name)).parameters and 'tide' in inspect.signature(getattr(mcp_server, name)).parameters
	with open(os.path.join(ROOT, 'r', 'monitoreo', 'R', 'monitoreo.R'), encoding='utf-8') as f:
		r = f.read()
	for name in ('mo_time_series', 'mo_trend_table'):
		body = r.split(f'{name} <- function(')[1].split('\n}\n')[0]
		assert 'tide = NULL' in body and 'tide = tide' in body
	assert cli.TIDE_HELP
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		ui = f.read()
	assert ui.count('tideSeries(') == 3 and ui.count('noteTide(') == 2
	for ref in references._methods('tide'):
		assert references.get(ref)['doi'] in ui
	with open(os.path.join(ROOT, 'campo', 'app', 'src', 'main', 'assets', 'www', 'app.js'), encoding='utf-8') as f:
		assert 'tideWarnings' in f.read()


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_gives_the_same():
	ref = catalog.find('WAVI', 'Sentinel-2')['ref']
	cases = [series(), series(size=0), series(each=2), series(each=4) + series(size=0, region='the land', seed=3)]
	full = [dict(r, date=r['date'].replace('-08-', '-02-').replace('-09-', '-11-')) for r in series() if r['date'][8:] < '29']  # all the year
	shares = [0, 0.04, 0.05, 0.125, 0.377, 1, None]
	script = NODE[:NODE.index('process.stdout.write')] + """
	var mo = MonitorEO, n = ['2017-01-01', '2026-12-31'], e = mo.byRef(input.ref);
	function of(rows, season) {
		var g = mo.tideYears(rows, mo.windows(n, season));
		return {rows: g.rows, tide: g.tide, en: mo.tideNote(g.tide, 'en'), es: mo.tideNote(g.tide, 'es'), no: mo.tideNotTaken(g.tide, g.rows)};
	}
	function refused(f) { try { f(); return null; } catch (x) { return x.message; } }
	process.stdout.write(JSON.stringify({cases: input.cases.map(function (c) { return of(c, ['07-01', '09-30']); }).concat([of(input.full, null)]),
		texts: input.shares.map(function (s) { return mo.tideWarning(s); }),
		counted: mo.CATALOG.variables.filter(function (v) { return mo.tideCounts(v); }).map(function (v) { return v.ref; }),
		refused: [['monthly', 'mean', {}], ['annual', 'max', {}], ['annual', 'mean', {ring: false, min_coverage: 0}], ['annual', 'mean', {ring: false}]]
			.map(function (a) { return refused(function () { mo.checkTide(e, a[0], a[1], a[2]); }); }),
		hours: [['1985-01-01', '2026-12-31'], ['2013-01-01', '2026-12-31']].map(function (p) {
			return refused(function () { mo.checkTide(mo.byRef(input.landsat), 'annual', 'mean', {}, p, null, {}); }); }),
		least: mo.tideYears(input.cases[0], mo.windows(n, ['07-01', '09-30']), 0.999).tide[0].reason,
		quality: [mo.tideQuality(mo.byRef(input.ndvi), {water: true}), mo.tideQuality(mo.byRef(input.ndvi), {water: 'qa'}), mo.tideQuality(e, {})]}));
	"""
	data = {'ref': ref, 'landsat': catalog.find('NDVI', 'Landsat')['ref'], 'ndvi': catalog.find('NDVI', 'Sentinel-2')['ref'], 'cases': cases, 'full': full, 'shares': shares}
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	whole = [(y, dt.date(y, 1, 1), dt.date(y + 1, 1, 1)) for y in range(2017, 2027)]
	for rows, wins, js in zip(cases + [full], [WINDOWS] * len(cases) + [whole], got['cases']):
		out, found = tides.years(rows, wins)
		assert [js['en'], js['es'], js['no']] == [tides.note(found), tides.note(found, 'es'), tides.warning(found, out)]
		for a, b in zip(out, js['rows']):
			assert all(b[k] == a[k] for k in ('region', 'year', 'date', 'n_images', 'n_pixels') ) and b.get('seen') == a.get('seen')
			assert b['value'] == (a['value'] if a['value'] is None else pytest.approx(a['value'], abs=1e-12))
	assert got['texts'] == [coverage.tide_warning(s) for s in shares]
	assert set(got['counted']) == {e['ref'] for e in catalog.variables() if coverage.tide_counts(e)}
	for text, args in zip(got['refused'], (('monthly', 'mean', {}), ('annual', 'max', {}), ('annual', 'mean', {'ring': False, 'min_coverage': 0}))):
		with pytest.raises(ValueError) as e:
			services.check_tide('m2', 'WAVI', 'Sentinel-2', args[0], args[1], {}, **args[2])
		assert str(e.value) == text
	with pytest.raises(ValueError) as e:
		services.check_tide('m2', 'NDVI', 'Landsat', 'annual', 'mean', {}, ('1985-01-01', '2026-12-31'))
	assert got['hours'] == [str(e.value), None] and got['least'] == 'no_cycle'
	assert got['refused'][3] is None and got['quality'] == [{'water': 'permanent'}, {'water': 'qa'}, {}]


@pytest.mark.ee
def test_the_marshes_of_santona_and_an_inland_one():
	services.init(shared=not os.environ.get('EE_PROJECT'))
	marsh = {'region': {'wdpa_id': 555523129}, 'where': [{'landcover': 'CORINE', 'year': 2018, 'classes': [421, 423]}]}
	call = dict(CALL, start='2017-07-01', end='2026-09-30')
	assert 'the tide can cover' in services.tide_warning('time_series', dict(call, **marsh))
	[info] = services.time_series(**dict(call, **marsh), tide='m2')['tide']
	assert info['applied'] and info['r2_out'] > 0.7
	inland = {'region': {'bbox': [-3.76, 39.10, -3.62, 39.18]}, 'where': [{'landcover': 'CORINE', 'year': 2018, 'classes': [411]}]}
	with warnings.catch_warnings(record=True):
		warnings.simplefilter('always')
		out = services.time_series(**dict(call, **inland), tide='m2')
	assert not out['tide'][0]['applied'] and out['tide'][0]['reason'] == 'no_cycle'
