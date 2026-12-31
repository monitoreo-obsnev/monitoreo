"""The snow cover days (SCD) and the mean of the SCF of a step that is not over, and the years cut by the period
(coverage.partial_sums), in the package and in the Earth Engine app, without Earth Engine."""
import datetime as dt
import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import coverage, services, timeseries, trends, variable as variables

GEE = os.path.join(os.path.dirname(__file__), '..', 'gee')
TODAY = dt.date(2026, 12, 27)
PERIOD, SEASON = ['2000-10-01', '2027-05-31'], ['10-01', '05-31']
LAST = ('2026-10-01', '2027-06-01')  # the season that is not over


def _spec(index='SCD', sensor='Modis', metric='days', period=PERIOD, season=SEASON):
	return variables.specs({'index': index, 'sensor': sensor, 'metric': metric, 'period': period, 'season': season})[0]


def _app(spec, metric, step, left_out):
	node = shutil.which('node')
	if not node:
		pytest.skip('needs node')
	given = {'ref': variables.entry_of(spec)['ref'], 'period': spec['period'], 'season': spec['season'], 'metric': metric,
	         'step': step, 'out': left_out, 'today': TODAY.isoformat()}
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, given = ' + json.dumps(given) + ';'
	        'var s = mo.spec({ref: given.ref, period: given.period, season: given.season, metric: given.metric}); mo.resetNotes();'
	        'var out = mo.partialSums(s, mo.seriesBins(s, given.step), given.metric, given.out, given.today, given.step);'
	        'process.stdout.write(JSON.stringify([out, mo.notes().warnings]));')
	done = subprocess.run([node, '-e', code], cwd=GEE, capture_output=True, text=True, timeout=60)
	assert done.returncode == 0, done.stderr[-2000:]
	out, texts = json.loads(done.stdout)
	return [tuple(x) for x in out], texts


def _both(spec, metric, step='annual', left_out=True):
	"""(the steps left out, the warnings) of the package, the same as those of the app."""
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		out = coverage.partial_sums(spec, timeseries.bins(spec, step), metric, left_out, TODAY, step)
	assert _app(spec, metric, step, left_out) == (out, list(notes.warnings))
	return out, list(notes.warnings)


@pytest.fixture
def today(monkeypatch):
	class Date(dt.date):
		@classmethod
		def today(cls):
			return cls(TODAY.year, TODAY.month, TODAY.day)
	monkeypatch.setattr(coverage.dt, 'date', Date)


def test_the_snow_cover_days_of_a_season_that_is_not_over_are_left_out():
	spec = _spec()
	steps = timeseries.bins(spec, 'annual')
	assert len(steps) == 27 and steps[-1] == LAST
	out, texts = _both(spec, 'days')
	assert out == [LAST] and len(texts) == 1  # 26 seasons with a value
	assert texts[0].startswith('SCD (Modis) over 2026-10-01 to 2027-05-31 has only a part of its days with data of ')
	assert texts[0].endswith('it is left out.') and 'sum' not in texts[0]
	out, texts = _both(spec, 'days', left_out=False)  # the time series: only the warning
	assert out == [LAST] and texts[0].endswith('do not read it as a change.')


def test_the_months_and_the_first_images_of_the_snow_cover_days():
	assert _both(_spec(), 'days', 'monthly')[0] == [('2026-12-01', '2027-01-01')]  # those after it have no data at all
	landsat = _spec(sensor='Sentinel-2', period=['2016-10-01', '2020-05-31'])  # its images start in March 2017
	assert _both(landsat, 'days')[0] == [('2016-10-01', '2017-06-01')]


def test_the_means_of_a_season_that_is_not_over_are_left_out():
	for index in ('SCF', 'NDSI'):
		out, texts = _both(_spec(index, metric='mean'), 'mean')
		assert [a for a, _ in out] == ['2026-10-01'] and len(texts) == 1
		assert texts[0].startswith(f'{index} (Modis) over 2026-10-01 to 2027-05-31 has only') and texts[0].endswith('it is left out.')
	assert _both(_spec('SCF', metric='mean', period=['2000-10-01', '2026-05-31']), 'mean') == ([], [])


@pytest.mark.parametrize('index, sensor, metric, name', [
	('SCD', 'Modis', 'days', 'SCD (Modis)'), ('SCF', 'Modis', 'mean', 'SCF (Modis)'),
	('PRECIP', 'CHIRPS', 'sum', 'the sum of PRECIP (CHIRPS)')])
def test_the_years_cut_by_the_period_without_a_season(index, sensor, metric, name):
	cut = _spec(index, sensor, metric, ['2000-10-01', '2025-05-31'], None)
	out, texts = _both(cut, metric)
	assert out == [('2000-10-01', '2001-01-01'), ('2025-01-01', '2025-06-01')] and texts == [
		f'The period has only a part of some years of {name} (2000-10-01 to 2000-12-31, 2025-01-01 to 2025-05-31): they are left '
		'out. Choose a period of whole years, or a season with the same months of every year.']
	assert 'do not compare their values with those of whole years' in _both(cut, metric, left_out=False)[1][0]
	assert _both(_spec(index, sensor, metric, ['2001-01-01', '2024-12-31'], None), metric) == ([], [])
	assert _both(cut, metric, 'monthly') == ([], [])
	spring = _spec(index, sensor, metric, ['2020-03-01', '2020-05-31'], None)  # a part of a year, on purpose
	assert _both(spring, metric) == ([], [])


def test_a_last_year_without_data_yet_is_not_named():
	spec = _spec(period=['2001-01-01', '2027-05-31'], season=None)
	out, texts = _both(spec, 'days')
	assert out == [('2026-01-01', '2027-01-01')] and len(texts) == 1 and '2027-05-31' not in texts[0]


def test_the_series_the_anomalies_and_the_trends(monkeypatch, today):
	monkeypatch.setattr(services.timeseries, 'series', lambda *a, steps=None, **k: (
		[{'region': 'x', 'date': d, 'value': 1.0} for d, _ in steps], 500.0))
	spec = _spec()
	with pytest.warns(coverage.DataDatesWarning, match=r'SCD \(Modis\) over .+ it is left out'):
		assert services._left_out(spec, 'annual', 'days') == {LAST[0]}
	with pytest.warns(coverage.DataDatesWarning, match='do not read it as a change'):
		services._warn_partial_sums(spec, 'annual', 'days')
	with pytest.warns(coverage.DataDatesWarning, match='it is left out'):  # the trends and the comparisons of periods
		rows, _ = services._seasonal_rows(spec, None, 'annual', 'days', 'mean', None, None)
	assert [r['year'] for r in rows if r['value'] is not None] == list(range(2000, 2026)) and rows[-1]['value'] is None


def test_the_maps_of_the_trend_and_of_the_comparison(monkeypatch, today):
	monkeypatch.setattr(trends.variables, 'collection', lambda *a: 'images')
	monkeypatch.setattr(trends.composite, 'reduce_span', lambda col, metric, a, b: (a, b))
	monkeypatch.setattr(trends.composite, 'enough', lambda img, *a: img)  # the gaps: tests/test_gaps.py
	with pytest.warns(coverage.DataDatesWarning, match='it is left out'):
		years = [y for y, _ in trends._yearly_images(_spec(), None, 500, 'annual', 0, 'days')]
	assert years == list(range(2000, 2026))


class _Stop(Exception):
	pass


@pytest.mark.parametrize('tool, more', [('recovery_map', {'event': '2015-07-01'}), ('breaks_map', {})])
def test_the_maps_of_each_year_leave_them_out(monkeypatch, today, tool, more):
	"""recovery_map and breaks_map reduce the images of each year themselves: those of 2026 are not asked for."""
	asked = []

	class Image:
		rename = clipToCollection = lambda self, *a: self

	def reduce_span(col, metric, a, b):
		asked.append(a[:4])
		return Image()

	def stop(*a, **k):
		raise _Stop
	monkeypatch.setattr(services.areas, 'region', lambda r: type('Regions', (), {'geometry': lambda self: None})())
	monkeypatch.setattr(services.variables, 'native_scale', lambda s: 500)
	monkeypatch.setattr(services, '_fit_grid', lambda *a: ('grid', 500))
	monkeypatch.setattr(services.variables, 'collection', lambda *a: 'images')
	monkeypatch.setattr(services.composite, 'reduce_span', reduce_span)
	monkeypatch.setattr(services, '_gaps', lambda *a, **k: set())  # they need Earth Engine
	monkeypatch.setattr(services.ee.Image, 'cat', lambda *a: Image())
	monkeypatch.setattr(services, 'download', lambda *a, **k: None)
	monkeypatch.setattr(services, '_read_stack', stop)  # after the images of every year
	monkeypatch.setattr(services.breaks, 'image', stop)
	with pytest.warns(coverage.DataDatesWarning, match='it is left out'), pytest.raises(_Stop):
		getattr(services, tool)({'wdpa_id': 389011}, 'SCD', 'Modis', '2001-01-01', '2026-12-31', metric='days', **more)
	assert asked == [str(y) for y in range(2001, 2026)]


# A period that ends inside a step, and the maps of a comparison -------------------------------------------------------

@pytest.mark.parametrize('end', ['2026-12-20', '2026-12-27'])
def test_a_season_that_is_not_over_when_the_period_ends_today(end):
	out, texts = _both(_spec(period=['2000-10-01', end]), 'days')
	assert [a for a, _ in out] == ['2026-10-01'] and len(texts) == 1 and '2026-10-01 to 2027-05-31' in texts[0]
	out, texts = _both(_spec('SCF', metric='mean', period=['2000-10-01', end]), 'mean')
	assert [a for a, _ in out] == ['2026-10-01'] and '2026-10-01 to 2027-05-31' in texts[0]
	assert [a for a, _ in _both(_spec(period=['2000-10-01', end]), 'days', 'monthly')[0]] == ['2026-12-01']
	assert _both(_spec(period=['2000-10-01', '2026-05-31']), 'days') == ([], [])  # over


def test_some_days_chosen_on_purpose_are_kept():
	"""The autumn of this year, without a season, against that of another year: one step each."""
	autumn = _spec(period=['2026-10-01', '2026-12-20'], season=None)
	assert _both(autumn, 'days') == ([], [])


def test_the_yearly_variables_are_not_cut():
	spec = _spec('GPP', 'Modis', 'sum', ['2001-01-01', '2024-05-31'], None)
	assert _both(spec, 'sum') == ([], [])


@pytest.mark.parametrize('temporal, season, period, whole', [
	('annual', SEASON, ['2020-10-01', '2026-12-27'], ['2020-10-01', '2026-05-31']),
	('period', SEASON, ['2020-10-01', '2027-05-31'], ['2020-10-01', '2026-05-31']),
	('monthly', None, ['2025-01-01', '2027-05-31'], ['2025-01-01', '2026-11-30']),
	('annual', None, ['1999-01-01', '2005-12-31'], ['2001-01-01', '2005-12-31']),
	('annual', SEASON, ['2020-10-01', '2025-05-31'], ['2020-10-01', '2025-05-31'])])
def test_the_period_of_a_map_of_a_comparison(today, temporal, season, period, whole):
	spec = _spec(period=period, season=season)
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		assert list(services._whole(spec, temporal)['period']) == whole
	node = shutil.which('node')
	if not node:
		pytest.skip('needs node')
	given = {'ref': variables.entry_of(spec)['ref'], 'period': period, 'season': season, 'temporal': temporal}
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, g = ' + json.dumps(given) + ';'
	        "var s = mo.spec({ref: g.ref, period: g.period, season: g.season, metric: 'days'}); mo.resetNotes();"
	        f"process.stdout.write(JSON.stringify(mo.wholePeriod(s, g.temporal, '{TODAY}').period));")
	done = subprocess.run([node, '-e', code], cwd=GEE, capture_output=True, text=True, timeout=60)
	assert done.returncode == 0, done.stderr[-2000:]
	assert json.loads(done.stdout) == whole


def test_the_map_of_a_comparison_keeps_its_pixels_and_needs_a_whole_season(today):
	where = [{'variable': 'NDVI', 'sensor': 'Modis', 'min': 0.2}]
	spec = dict(_spec(period=['2020-10-01', '2026-12-27']), where=where)
	with pytest.warns(coverage.DataDatesWarning, match='it is left out'):
		assert services._whole(spec, 'annual')['where'][0]['period'] == ['2020-10-01', '2026-12-27']
	with pytest.warns(coverage.DataDatesWarning), pytest.raises(ValueError, match='has no season with data in all'):
		services._whole(_spec(period=['2026-10-01', '2027-05-31']), 'annual')


@pytest.mark.parametrize('z', [False, True])
def test_the_maps_of_a_comparison_leave_them_out(monkeypatch, today, z):
	asked = []

	class Image:
		def __getattr__(self, name):
			return lambda *a, **k: self
	monkeypatch.setattr(services.areas, 'region', lambda r: Image())
	monkeypatch.setattr(services.variables, 'native_scale', lambda s: 500)
	monkeypatch.setattr(services, '_gaps', lambda *a, **k: set())  # they need Earth Engine
	monkeypatch.setattr(services.variables, 'image', lambda s, *a: asked.append(s['period'][1]) or Image())
	monkeypatch.setattr(services.ee.Image, 'cat', lambda *a: Image())
	monkeypatch.setattr(services.trends, 'student_p_image', lambda *a: Image())
	with pytest.warns(coverage.DataDatesWarning, match='it is left out'):
		services._comparison(None, 'SCD', 'Modis', '2000-10-01', '2020-05-31', '2022-10-01', '2026-12-27', 'days', 'period',
		                     'mean', SEASON, None, None, {}, z=z)
	assert set(asked) == {'2020-05-31', '2026-05-31'}
