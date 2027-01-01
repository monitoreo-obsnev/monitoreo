"""Whether a trend depends on the metric of each year, the mean or the median (trends.metric_differs, metric_warning): in the
package, its services and wrappers, and the same in the Earth Engine app."""
import csv as csvlib
import json
import math
import os
import random
import shutil
import subprocess
import warnings

import pytest

from monitoreo import assistant, cli, coverage, readme, report, report_es, services, trends, warnings_es

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEE = os.path.join(ROOT, 'gee')
REGION = {'wdpa_id': 555523129}
NDVI = dict(variable='NDVI', sensor='Sentinel-2', start='2017-07-01', end='2026-09-30', season=('07-01', '09-30'))
YEARS = range(2017, 2027)
UP = dict(zip(YEARS, [0.20, 0.23, 0.21, 0.25, 0.24, 0.27, 0.26, 0.29, 0.28, 0.31]))  # significant
DOWN = {y: 0.5 - v for y, v in UP.items()}
FLAT = dict(zip(YEARS, [0.20, 0.26, 0.21, 0.25, 0.19, 0.27, 0.22, 0.26, 0.20, 0.25]))  # up, not significant

HEAD = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO, input = JSON.parse(fs.readFileSync(0, 'utf8'));
"""


def _rows(values, region='Park'):
	return [{'region': region, 'part': 0, 'year': y, 'date': f'{y}-07-01', 'value': v, 'n_pixels': 10, 'n_images': 9,
	         'coverage': 1.0} for y, v in values.items()]


def _trend(mine, other, metric='mean', **more):
	rows = trends.trend_rows(_rows(mine, **more), 'annual', 2017)
	return trends.metric_columns(rows, trends.trend_rows(_rows(other, **more), 'annual', 2017), trends.other_metric(metric))


@pytest.fixture
def faked(monkeypatch):
	"""trend_table with the values of {metric: {year: value}} in place of those of Earth Engine; what was asked."""
	from monitoreo import areas, timeseries
	asked, data = [], {'mean': UP, 'median': DOWN}
	monkeypatch.setattr(areas, 'region', lambda r: 'regions')
	monkeypatch.setattr(timeseries, 'auto_scale', lambda *a, **k: 100)

	def seasonal(spec, regions, step, metric, stat, scale, progress, common=None, days=True):
		asked.append((spec['metric'], metric, step, common and common['metric']))
		if isinstance(data[metric], Exception):
			coverage._warn('a warning of the check')
			raise data[metric]
		return _rows(data[metric]), scale or 100
	monkeypatch.setattr(services, '_seasonal_rows', seasonal)
	monkeypatch.setattr(services, '_seen_in_part', lambda spec, rows, *a, **k: (rows, []))
	return asked, data


def _said(**more):
	with warnings.catch_warnings(record=True) as w:
		warnings.simplefilter('always')
		res = services.trend_table(REGION, **{**NDVI, **more})
	return res, [str(x.message) for x in w if issubclass(x.category, coverage.MetricWarning)]


def test_the_three_answers():
	"""Another sign, only one significant, or the same; nothing if neither is significant or one could not be computed."""
	assert [trends.other_metric(m) for m in ('mean', 'median', 'P50', 'max', 'sum')] == ['median', 'mean', 'mean', None, None]
	(up,), (near,), (same,) = _trend(UP, DOWN), _trend(UP, FLAT), _trend(UP, UP)
	assert up['p_value'] < 0.05 and trends.metric_differs(up) == 'sign'
	assert near['slope_other'] > 0 and near['p_other'] > 0.05 and trends.metric_differs(near) == 'significance'
	assert trends.metric_differs(same) is None
	assert trends.metric_differs(_trend(FLAT, UP)[0]) == 'significance'  # the one asked for is not the significant one
	assert trends.metric_differs(_trend(FLAT, DOWN)[0]) == 'sign'
	assert trends.metric_differs(_trend(FLAT, {y: 0.5 - v for y, v in FLAT.items()})[0]) is None  # noise against noise
	assert trends.metric_differs(dict(up, p_other=None)) is None and trends.metric_differs({'p_value': 0.01, 'slope': 1}) is None


def test_the_digits_of_p():
	assert [trends.p_near(p) for p in (0.0318, 0.858, 0.0496, 0.05, 0.0504, 0.0002)] == [
		'p = 0.032', 'p = 0.86', 'p = 0.0496', 'p = 0.05', 'p = 0.0504', 'p < 0.001']
	assert trends.p_near(0.04999) == 'p = 0.04999' and trends.p_near(0.0007, 0.0005) == 'p = 0.0007'


def test_the_warning_tells_a_change_of_sign_from_a_crossing_of_alpha():
	sign = trends.metric_warning(_trend(UP, DOWN), 'mean', 0.05, '[unitless]')
	assert sign.startswith('the sign of the slope depends on') and 'mean +' in sign and ', median -' in sign and 'weak evidence' not in sign
	near = trends.metric_warning(_trend(UP, FLAT), 'mean', 0.05, '[mm]')
	assert 'without a change of sign' in near and ' mm per year' in near and 'weak evidence, not a contradiction' in near
	assert 'do not choose the metric by its p-value' in near
	assert trends.metric_warning(_trend(UP, UP), 'mean') is None
	back = trends.metric_warning(_trend(UP, DOWN, 'median'), 'median')
	assert 'median +' in back and ', mean -' in back  # the metric asked for, first
	several = _trend(UP, DOWN, region='A') + _trend(UP, FLAT, region='B') + _trend(UP, UP, region='C')
	both = trends.metric_warning(several, 'mean')
	assert 'summarized (in 1 of 3 trends): A: mean' in both and 'of sign (in 1 of 3 trends): B' in both
	assert 'A: mean' in both and 'B: mean' in both and 'C:' not in both and '. The trend is significant' in both


def test_the_service(faked, tmp_path):
	asked, _ = faked
	file = str(tmp_path / 't.csv')
	res, (text,) = _said(csv=file)
	assert sorted(asked) == [('mean', 'mean', 'annual', None), ('median', 'median', 'annual', None)]
	row, = res['rows']
	assert row['slope'] > 0 > row['slope_other'] and row['other_metric'] == 'median' and row['p_other'] < 0.05
	assert text in str(res) or text[:40] in json.dumps(res, default=str)
	with open(file, encoding='utf-8') as f:
		written, = csvlib.DictReader(f)
	assert written['other_metric'] == 'median' and float(written['slope_other']) == pytest.approx(row['slope_other'])
	_, (text,) = _said(metric='median')
	assert ', mean +' in text


def test_also_when_the_first_trend_is_not_significant(faked):
	faked[1].update(mean=FLAT, median=UP)
	_, (text,) = _said()
	assert 'with only one of the two' in text


def test_only_the_years_of_the_trend_count(faked, monkeypatch):
	"""A year left out of the trend (here without a value) is left out of the other one too."""
	gone = {2017, 2018}
	faked[1].update(mean={y: None if y in gone else v for y, v in UP.items()}, median=UP)
	res, _ = _said()
	want, = trends.trend_rows([r for r in _rows(UP) if r['year'] not in gone], 'annual', 2017)
	assert res['rows'][0]['slope_other'] == pytest.approx(want['slope']) and res['rows'][0]['p_other'] == pytest.approx(want['p_value'])


@pytest.mark.parametrize('more, other', [
	({}, 'median'), ({'metric': 'median'}, 'mean'), ({'metric': 'max'}, None), ({'check_metric': False}, None),
	({'variable': 'SCD', 'sensor': 'Modis', 'metric': 'days', 'start': '2000-10-01', 'season': ('10-01', '06-30')}, None),
	({'variable': 'TMEAN', 'sensor': 'ERA5-Land'}, None),
	({'variable': 'TMEAN', 'sensor': 'ERA5-Land', 'check_metric': True}, 'median'),
	({'variable': 'GPP', 'sensor': 'Modis', 'season': None}, None)])
def test_when_it_is_checked(more, other):
	"""Not with the climate data unless asked for, nor with one image or one metric per year."""
	a = {**NDVI, **more}
	metric = a.get('metric', 'mean')
	spec = services.make_spec(a['variable'], a['sensor'], a['start'], a['end'], metric=metric, season=a['season'])
	assert services._checked_metric(spec, metric, 'annual', a.get('check_metric')) == other
	assert services._checked_metric(spec, metric, 'monthly', True) is None


def test_the_trend_survives_a_failure_of_the_check(faked):
	"""Earth Engine could not compute the other metric: the trend asked for is there, and a warning says it was not checked."""
	faked[1]['median'] = RuntimeError('Computation timed out.')
	with warnings.catch_warnings(record=True) as w:
		warnings.simplefilter('always')
		res = services.trend_table(REGION, **NDVI)
	said = [str(x.message) for x in w]
	assert res['rows'][0]['slope'] > 0 and res['rows'][0].get('p_other') is None
	assert any('it could not be checked whether the trend depends on the metric: the median of each year' in s and 'timed out' in s
	           for s in said)
	assert not any('a warning of the check' in s for s in said)


def test_the_warnings_of_the_process_are_as_before(faked, monkeypatch):
	"""The check runs in another thread: it does not touch the filters of the warnings, which are of the whole process
	(coverage.silent), and the warnings of the trend asked for are shown."""
	import threading
	inside, done = threading.Event(), threading.Event()
	before = services._seasonal_rows

	def seasonal(spec, regions, step, metric, *a, **k):
		if metric == 'mean':
			with coverage.collect(), coverage.silent():
				inside.set()
				done.wait(5)  # the other thread ends inside, or begins inside and would end after
		else:
			inside.wait(5)
			with coverage.collect(), coverage.silent():
				coverage._warn('of the check')
				done.set()
				import time
				time.sleep(0.2)
		return before(spec, regions, step, metric, *a, **k)
	monkeypatch.setattr(services, '_seasonal_rows', seasonal)
	with warnings.catch_warnings(record=True) as w:
		warnings.simplefilter('always')
		filters = list(warnings.filters)
		services.trend_table(REGION, **NDVI)
		assert list(warnings.filters) == filters
		assert any('the sign of the slope' in str(x.message) for x in w) and not any('of the check' in str(x.message) for x in w)


def test_the_steps_of_landsat7_are_known_before(faked, monkeypatch):
	"""Quality landsat7 fill: asked once, before the two computations, with its warning."""
	from monitoreo import variable
	order = []
	monkeypatch.setattr(variable, 'filled', lambda spec, regions, steps, step: order.append((spec['metric'], len(faked[0]))))
	services.trend_table(REGION, **{**NDVI, 'sensor': 'Landsat'}, quality={'landsat7': 'fill'})
	assert order == [('mean', 0)]


def test_an_error_stops_what_waits(faked, monkeypatch):
	stopped = []
	monkeypatch.setattr(services._Beside, 'stop', lambda self: stopped.append(True))
	faked[1]['mean'] = RuntimeError('User memory limit exceeded.')
	with pytest.raises(Exception, match='memory'):
		services.trend_table(REGION, **NDVI)
	assert stopped


def test_deseasonalized(faked, monkeypatch):
	"""The check uses the months of the years of the trend."""
	def monthly(values):
		return [dict(_rows({y: v + m / 50})[0], part=m, date=f'{y}-{m:02d}-01') for y, v in values.items() for m in (7, 8, 9)]
	monkeypatch.setattr(services, '_seasonal_rows', lambda spec, regions, step, metric, *a, **k: (monthly(faked[1][metric]), 100))
	res, (text,) = _said(deseasonalize=True)
	assert res['rows'][0]['slope'] > 0 > res['rows'][0]['slope_other'] and 'the sign' in text


def test_by_zones(faked, monkeypatch):
	"""Each zone against its own values with the other metric, in the same mask."""
	from monitoreo import areas

	class Regions:
		def map(self, f):
			return self
	monkeypatch.setattr(areas, 'region', lambda r: Regions())
	names = {0: 'low', 1: 'high'}
	monkeypatch.setattr(services, '_trend_zones', lambda zones, spec, regions, scale: (
		[(z, names[z], None, None, {'zone_mask': lambda region, res, z=z: z}) for z in names], {'Park': {0: 500.0, 1: 400.0}}, regions))
	by = {(0, 'mean'): UP, (0, 'median'): DOWN, (1, 'mean'): FLAT, (1, 'median'): FLAT}

	def seasonal(spec, regions, step, metric, *a, **k):
		z = spec['where'][-1]['zone_mask'](None, None)
		return _rows(by[z, metric], f'Park: {names[z]}'), 100
	monkeypatch.setattr(services, '_seasonal_rows', seasonal)
	res, (text,) = _said(zones={'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [1000]})
	assert {r['zone']: trends.metric_differs(r) for r in res['rows']} == {0: 'sign', 1: None}
	assert 'in 1 of 2 trends' in text and 'Park: low: mean' in text


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_same_variables_are_checked_in_the_app():
	from monitoreo import catalog
	keys = [(e['index'], e['sensor'], e['ref']) for e in catalog.variables()]
	run = subprocess.run(['node', '-e', HEAD + """
process.stdout.write(JSON.stringify(input.map(function (k) { return mo.checkedMetric({ref: k[2]}, 'mean', 'annual'); })));""", GEE],
	                     input=json.dumps(keys), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	want = [services._checked_metric({'index': v, 'sensor': s}, 'mean', 'annual') for v, s, _ in keys]
	assert json.loads(run.stdout) == want and {'median', None} == set(want)


def test_without_the_check_nothing_changes(faked):
	res, said = _said(check_metric=False)
	assert not said and len(faked[0]) == 1 and not set(trends.METRIC_COLUMNS) & set(res['rows'][0])
	checked, _ = _said()
	assert {k: v for k, v in checked['rows'][0].items() if k not in trends.METRIC_COLUMNS} == res['rows'][0]


def test_in_spanish():
	for other, start in ((DOWN, 'el signo de la pendiente depende de'), (FLAT, 'la tendencia es significativa (p < 0,05) con solo uno')):
		es = warnings_es.spanish(trends.metric_warning(_trend(UP, other), 'mean', 0.05, '[mm]'))
		assert es.startswith(start) and 'media +0,0' in es and ', mediana ' in es and ' mm por año' in es and 'per year' not in es


def test_the_wrappers_and_the_outputs(faked, monkeypatch, capsys):
	assert set(trends.METRIC_COLUMNS) <= set(readme.COLUMNS) and set(trends.METRIC_COLUMNS) <= set(services.TREND_COLUMNS)
	for name in ('trend_table', 'trend_table_zones'):
		labels = dict(report.TABLES[name][1])
		assert labels['p_other'] == 'p-value with it'
	assert report_es is not None
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	command = ['trend', 'NDVI', '--sensor', 'Sentinel-2', '--start', '2017-07-01', '--end', '2026-09-30', '--season', '07-01', '09-30',
	           '--region', json.dumps(REGION)]
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		cli.main(command)
		assert 'slope_other' in capsys.readouterr().out
		cli.main(command + ['--no-check-metric'])
		assert 'slope_other' not in capsys.readouterr().out


def test_the_key_figures_of_the_assistant():
	args = {**NDVI, 'region': REGION}

	def said(rows, lang):
		item = {'tool': 'trend_table', 'args': args, 'result': {'trends': rows, 'unit': ''}}
		return json.dumps(assistant.key_figures(item, lang), ensure_ascii=False)
	assert 'changes its sign with the median of each year' in said(_trend(UP, DOWN), 'en')
	assert 'cambia de signo con la mediana de cada año' in said(_trend(UP, DOWN), 'es')
	assert 'but it is not with the median' in said(_trend(UP, FLAT), 'en')
	assert 'aunque con la mediana de cada año sí lo es' in said(_trend(FLAT, UP), 'es')
	assert 'median' not in said(_trend(UP, UP), 'en')


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_earth_engine_app_says_the_same():
	"""The rows and the warnings in both languages of gee/core.js are those of the package."""
	rng, cases = random.Random(3), [(UP, DOWN), (UP, FLAT), (FLAT, UP), (UP, UP), (FLAT, FLAT)]
	for _ in range(40):
		n, trend = rng.randint(6, 30), rng.uniform(-0.01, 0.01)
		cases.append(tuple({2017 - n + i: 0.5 + trend * i + rng.gauss(0, 0.04) for i in range(n)} for _ in range(2)))
	script = HEAD + r"""
process.stdout.write(JSON.stringify(input.map(function (c) {
	var rows = mo.trendRows(c[0], 'annual', c[2], 'en', null, null, 'mk');
	mo.otherMetricRows(rows, c[1], c[0], 'median', 'annual', c[2], 'mk', false);
	return {rows: rows, differs: rows.map(function (r) { return mo.metricDiffers(r); }),
		en: mo.metricWarning(rows, 'mean', null, '[mm]', 'en'), es: mo.metricWarning(rows, 'mean', null, '[mm]', 'es')};
})));"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps([[_rows(a), _rows(b), min(a)] for a, b in cases]),
	                     capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	kinds = set()
	for got, (a, b) in zip(json.loads(run.stdout), cases):
		rows = trends.metric_columns(trends.trend_rows(_rows(a), 'annual', min(a)), trends.trend_rows(_rows(b), 'annual', min(a)), 'median')
		for g, w in zip(got['rows'], rows):
			assert g['slope_other'] == pytest.approx(w['slope_other']) and g['p_other'] == pytest.approx(w['p_other'])
			assert not math.isnan(g['p_other'])
		assert got['differs'] == [trends.metric_differs(r) for r in rows]
		text = trends.metric_warning(rows, 'mean', 0.05, '[mm]')
		assert got['en'] == text and got['es'] == (text and warnings_es.spanish(text))
		kinds |= set(got['differs'])
	assert kinds == {'sign', 'significance', None}
