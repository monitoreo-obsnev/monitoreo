"""The variables with one image per year (the GPP and the NPP of MODIS, dated on its 1 January): the step annual by
default, and an error before Earth Engine for a shorter step and for a season or a period without a 1 January, in the
package, the MCP server and the core of the Earth Engine app; and the incomplete sums that the anomalies and the recovery
metrics leave out, without Earth Engine (the series are faked)."""

import inspect
import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, cli, coverage, services, trends, warnings_es

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGION = {'bbox': [-3.0, 37.9, -2.8, 38.1]}
YEARS = ('2001-01-01', '2025-12-31')
YEARLY = [('GPP', 'MODIS/061/MOD17A3HGF'), ('NPP', 'MODIS/061/MOD17A3HGF'), ('GPP', 'MODIS/061/MYD17A3HGF')]
PERIODS = [  # period, season, whether it is an error, the end of its warnings
	(YEARS, None, False, []),
	(('2023-01-01', '2023-06-30'), None, False, []),
	(('2023-06-01', '2023-08-31'), None, True, 'Choose whole years, e.g. 2023-01-01 to 2023-12-31.'),
	(YEARS, ['04-01', '06-30'], True, 'Compute it without a season.'),
	(('2019-06-01', '2022-12-31'), None, False, ['2019-06-01 to 2019-12-31 has no 1 January, so it has no data.']),
	(('2010-10-01', '2020-05-31'), ['10-01', '05-31'], False, ['not that of the season.']),
]


@pytest.fixture
def series(monkeypatch):
	"""timeseries.series faked: it records the step of each call, and answers 100 for each step (10 for the last one)."""
	calls = []

	def fake(spec, regions, step, metric, *a, **k):
		calls.append(step)
		steps = services.timeseries.bins(spec, step) if step != 'daily' else [('2024-01-01', '2024-01-02')]
		return [{'region': 'x', 'date': d, 'value': 10.0 if d == steps[-1][0] else 100.0 + i % 3, 'n_pixels': 5,
		         'n_images': coverage.dates_of_images(spec, d, after) or 1, 'coverage': 1}
		        for i, (d, after) in enumerate(steps)], 500
	monkeypatch.setattr(services.timeseries, 'series', fake)
	monkeypatch.setattr(services.areas, 'region', lambda r: r)
	return calls


def test_the_step_of_the_yearly_variables_is_annual(series):
	assert [e['index'] for e in catalog.variables() if services.composite.is_yearly(e)] == ['GPP', 'GPP', 'NPP', 'NPP']
	assert not services.is_yearly('NDVI', 'Modis') and not services.is_yearly('MODIS/061/MOD17A3HGF')
	for index, col in YEARLY:
		sig = inspect.signature(inspect.unwrap(services.time_series))
		kw = services.with_defaults(sig, (REGION,), {'variable': index, 'sensor': 'Modis', 'collection': col})
		assert sig.bind_partial(*kw[0], **kw[1]).arguments['step'] == 'annual', (index, col)
	services.time_series(REGION, 'GPP', 'Modis', *YEARS)
	services.anomalies(REGION, 'NPP', 'Modis', *YEARS)
	services.anomalies(REGION, 'NPP', 'Modis', *YEARS, step=None)
	assert series == ['annual'] * 3


@pytest.mark.parametrize('call', [
	lambda: services.time_series(REGION, 'GPP', 'Modis', *YEARS, step='monthly'),
	lambda: services.time_series(REGION, 'GPP', 'Modis', *YEARS, step='daily'),
	lambda: services.anomalies(REGION, 'GPP', 'Modis', *YEARS, step='16-day'),
	lambda: services.trend_table(REGION, 'GPP', 'Modis', *YEARS, step='monthly'),
	lambda: services.trend_table(REGION, 'GPP', 'Modis', *YEARS, deseasonalize=True),
	lambda: services.compare_series(REGION, 'GPP', 'Modis', '2001-01-01', '2010-12-31', other_start='2011-01-01',
	                                other_end='2020-12-31', step='monthly'),
	lambda: services.make_spec('GPP', 'Modis', *YEARS, temporal='monthly'),
])
def test_a_shorter_step_is_refused(call, series):
	with pytest.raises(ValueError, match=r"GPP \(Modis\) has one image per year: use the step 'annual'"):
		call()
	assert series == []


@pytest.mark.parametrize('period, season, error, texts', PERIODS)
def test_the_period_of_a_yearly_variable(period, season, error, texts):
	with warnings.catch_warnings(record=True) as caught:
		warnings.simplefilter('always')
		if error:
			with pytest.raises(ValueError) as e:
				services.make_spec('GPP', 'Modis', *period, season=season)
			assert str(e.value).startswith('GPP (Modis) has one image per year') and str(e.value).endswith(texts)
			return
		services.make_spec('GPP', 'Modis', *period, season=season)
	found = [str(w.message) for w in caught if issubclass(w.category, coverage.DataDatesWarning)]
	assert len(found) == len(texts) and all(f.endswith(t) for f, t in zip(found, texts)), found
	for f in found:
		assert (warnings_es.spanish(f) or '').startswith('GPP (Modis) tiene una imagen por año')


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_says_the_same():
	code = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var given = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(given.gee, f), 'utf8'), {filename: f});
});
var mo = global.MonitorEO;
function said(f) { try { f(); return null; } catch (e) { return e.message; } }
var out = given.cases.map(function (c) {
	mo.resetNotes();
	var error = said(function () { mo.spec({ref: given.ref, period: c[0], season: c[1], metric: 'mean'}); });
	return [error, error ? [] : mo.notes().warnings];
});
var s = mo.spec({ref: given.ref, period: given.years, metric: 'mean'});
process.stdout.write(JSON.stringify({periods: out, step: said(function () { mo.seriesBins(s, 'monthly'); }),
	annual: mo.seriesBins(s, 'annual').length,
	left: mo.markPartial(s, [{date: '2023-10-01', value: 5}, {date: '2024-10-01', value: 1}], [],
		[['2024-10-01', '2025-10-01']], true)}));
"""
	given = {'gee': os.path.join(ROOT, 'gee'), 'ref': catalog.find('GPP', 'Modis')['ref'], 'years': YEARS,
	         'cases': [[p, s] for p, s, _, _ in PERIODS]}
	run = subprocess.run(['node', '-e', code], input=json.dumps(given), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	for (period, season, _, _), (error, notes) in zip(PERIODS, out['periods']):
		with coverage.collect() as mine, warnings.catch_warnings():
			warnings.simplefilter('ignore')
			try:
				services.make_spec('GPP', 'Modis', *period, season=season)
				expected = None
			except ValueError as e:
				expected = str(e)
		assert error == expected and (error or notes == list(mine.warnings)), (period, season)
	with pytest.raises(ValueError) as e:
		services.composite.check_step('mean', 'monthly', catalog.find('GPP', 'Modis'))
	assert out['step'] == str(e.value) and out['annual'] == 25
	assert [r['value'] for r in out['left']] == [5, None]


def test_an_image_without_a_valid_pixel_is_an_error(monkeypatch, capsys):
	grid = {'width': 2, 'height': 2}
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	monkeypatch.setattr(services, 'download_image', lambda *a, **k: {
		'file': 'x.tif', 'name': 'NDVI', 'grid': grid, 'resolution': 10, 'images': 0, 'min': None, 'max': None, 'unit': ''})
	with pytest.raises(SystemExit) as e:
		cli.main(['image', 'NDVI', '--sensor', 'Sentinel-2', '--region', json.dumps(REGION), '--start', '2023-01-01',
		          '--end', '2023-01-31', '--out', 'x.tif'])
	assert str(e.value).startswith('ERROR: no valid pixel in x.tif')


# The incomplete sums --------------------------------------------------------------------------------------------------

RAIN = dict(variable='PRECIP', sensor='TerraClimate', start='2000-10-01', end='2025-09-30', season=['10-01', '09-30'],
            step='annual')  # TerraClimate ends in December 2024: 3 months of the last hydrological year


def test_the_anomalies_leave_out_an_incomplete_sum(series):
	reference = ['2000-10-01', '2020-09-30']
	with pytest.warns(coverage.DataDatesWarning, match=r'The sum of PRECIP \(TerraClimate\) over 2024-10-01 to 2025-09-30 .+ it is left out'):
		out = services.anomalies(REGION, metric='sum', reference=reference, **RAIN)
	last = out['rows'][-1]
	assert (last['date'], last['value'], last['z']) == ('2024-10-01', None, None)
	assert all(r['z'] is not None for r in out['rows'][:-1])
	assert not [e for e in out['episodes'] if e['end'] >= '2024-10-01']
	# another metric is not a sum: its value stays
	out = services.anomalies(REGION, metric='mean', reference=reference, **RAIN)
	assert out['rows'][-1]['z'] < -10 and out['episodes'][-1]['start'] == '2024-10-01'


def test_the_daily_anomalies_do_not_ask_for_their_steps():
	spec = services.make_spec('PRECIP', 'CHIRPS', '2001-01-01', '2020-12-31', metric='sum')
	assert services._left_out(spec, 'daily', 'sum') == set()  # its days need Earth Engine


def test_the_recovery_leaves_out_an_incomplete_sum(series):
	with pytest.warns(coverage.DataDatesWarning, match='it is left out'):
		out = services.recovery_metrics(REGION, metric='sum', event='2015-10-01', **RAIN)
	assert [r['value'] for r in out['series']][-1] is None and out['series'][-2]['value'] is not None


def test_the_steps_of_the_trends_of_a_yearly_variable():
	spec = services.make_spec('GPP', 'Modis', *YEARS)
	assert len(trends.seasonal_bins(spec, 'annual')) == 25
