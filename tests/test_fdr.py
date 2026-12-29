"""The false discovery rate of the maps of trends (fdr, Benjamini & Hochberg 1995): the threshold p* from the histogram
of log10 p that Earth Engine gives (monitoreo.trends), against the exact procedure on simulated p-values, and the
option in every tool (services, command line, MCP server, references, reports, assistant and the Earth Engine app,
gee/core.js in Node), without Earth Engine: the histogram and the maps are faked."""

import inspect
import json
import math
import os
import shutil
import subprocess
import types

import numpy as np
import pytest

from monitoreo import assistant, cli, references, report, services, trends

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
REGION = {'bbox': [-3.5, 37.0, -3.4, 37.1]}


def exact_bh(p, q):
	"""p* and the number of discoveries of the procedure of Benjamini-Hochberg on the p-values P (sorted, i/m q)."""
	p = np.sort(np.asarray(p))
	m = len(p)
	passed = np.nonzero(p <= np.arange(1, m + 1) / m * q)[0]
	return (float(p[passed[-1]]), int(passed[-1]) + 1) if len(passed) else (0.0, 0)


def counts_of(p):
	"""The counts of the histogram of fdr_histogram (log10 p clamped as there, FDR_BINS bins from FDR_LOG_MIN to 0)."""
	lp = np.log10(np.clip(p, 10.0 ** trends.FDR_LOG_MIN, 1 - 1e-9))
	counts, _ = np.histogram(lp, bins=trends.FDR_BINS, range=(trends.FDR_LOG_MIN, 0))
	return counts.tolist()


def simulated(seed, n_null=90000, n_trend=10000, a=0.05, b=5.0):
	"""P-values of a region: N_NULL pixels without a trend (uniform) and N_TREND with one (near 0, beta)."""
	rng = np.random.default_rng(seed)
	return np.concatenate([rng.uniform(size=n_null), rng.beta(a, b, size=n_trend)])


@pytest.mark.parametrize('seed,q', [(1, 0.1), (2, 0.05), (3, 0.2), (4, 0.01)])
def test_the_threshold_of_the_histogram_is_that_of_the_procedure_or_a_bit_smaller(seed, q):
	p = simulated(seed)
	want, n_want = exact_bh(p, q)
	got = trends.bh_threshold(counts_of(p), q)
	assert got['m'] == len(p) and got['q'] == q
	assert 0 < got['p_star'] <= want * (1 + 1e-12)  # never more discoveries than the exact procedure
	assert got['significant'] == int((p <= got['p_star']).sum())  # the pixels the mask keeps
	assert n_want * 0.97 <= got['significant'] <= n_want, (got, want, n_want)  # within 3 % of them
	# the false discoveries among them (the pixels without a trend) about q or less, as the procedure promises
	false = int((p[:90000] <= got['p_star']).sum())
	assert false / got['significant'] <= q * 1.5


def test_without_a_trend_nothing_is_significant_and_the_edge_cases():
	p = np.random.default_rng(7).uniform(size=50000)  # every pixel without a trend
	assert exact_bh(p, 0.1)[1] <= 5 and trends.bh_threshold(counts_of(p), 0.1)['significant'] <= 5
	assert trends.bh_threshold([0] * trends.FDR_BINS, 0.1) == {'q': 0.1, 'p_star': None, 'm': 0, 'significant': 0}
	none = [0] * trends.FDR_BINS
	none[-1] = 100  # every p-value near 1
	assert trends.bh_threshold(none, 0.1) == {'q': 0.1, 'p_star': 0.0, 'm': 100, 'significant': 0, 'min_q': None,
	                                             'min_p': 1.0}
	every = [0] * trends.FDR_BINS
	every[0] = 10  # every p-value below 1e-12: all significant
	assert trends.bh_threshold(every, 0.1)['significant'] == 10
	with pytest.raises(ValueError, match='bins'):
		trends.bh_threshold([1, 2, 3], 0.1)
	edges = trends.fdr_edges()
	assert len(edges) == trends.FDR_BINS and edges[-1] == pytest.approx(1) and all(a < b for a, b in zip(edges, edges[1:]))
	assert edges[0] == pytest.approx(10 ** (trends.FDR_LOG_MIN + 0.01))  # 100 bins per decade


def test_the_rate_is_checked_before_earth_engine():
	assert trends.check_fdr(None) is None and trends.check_fdr(0.1) == 0.1 and trends.check_fdr('0.2') == 0.2
	for bad in (0, 1, -0.1, 1.5, 'x'):
		with pytest.raises(ValueError, match='fdr'):
			trends.check_fdr(bad)
	with pytest.raises(ValueError, match='not both'):
		trends.check_fdr(0.1, 0.05)
	assert trends.check_fdr(0.1, None) == 0.1


def test_the_mask_and_its_note(monkeypatch):
	"""fdr_mask: the histogram of Earth Engine (faked), then the pixels with p <= p*; none when no p-value passes."""
	p = simulated(5)
	answer = {'p_value': [[trends.FDR_LOG_MIN + k * 0.01, c] for k, c in enumerate(counts_of(p))]}
	asked = []

	class Histogram:
		def getInfo(self):
			return answer

	monkeypatch.setattr(trends, 'fdr_histogram', lambda img, geometry, scale, grid=None, sample=None: asked.append(scale) or Histogram())

	class Image:
		def __init__(self, ops=()):
			self.ops = list(ops)

		def select(self, band):
			return Image(self.ops + [('select', band)])

		def lte(self, value):
			return Image(self.ops + [('lte', value)])

		def updateMask(self, mask):
			return Image(self.ops + [('mask', mask.ops)])

	img, info = trends.fdr_mask(Image(), 'geometry', 30, 0.1)
	assert asked == [30] and info == dict(trends.bh_threshold(counts_of(p), 0.1), scale=30)
	assert img.ops == [('mask', [('select', 'p_value'), ('lte', info['p_star'])])]
	note = trends.fdr_note(info)
	assert note.startswith('FDR q = 0.1 (Benjamini-Hochberg): p <= ') and \
		note.endswith(f"{info['significant']} of 100000 pixels of 30 m")
	assert trends.fdr_note({'q': 0.1, 'p_star': None, 'm': 0}) == 'FDR q = 0.1 (Benjamini-Hochberg): no pixel with a p-value'
	assert trends.fdr_note({'q': 0.05, 'p_star': 0, 'm': 9}).endswith('no significant pixel of 9')


def test_the_services_take_it(monkeypatch, tmp_path):
	for f in (services.trend_map, services.download_trend):
		assert inspect.signature(f).parameters['fdr'].default is None
	monkeypatch.setattr(services, '_trend', lambda *a, **k: pytest.fail('computed before checking fdr'))
	with pytest.raises(ValueError, match='not both'):
		services.trend_map(REGION, 'NDVI', 'Sentinel-2', '2018-01-01', '2022-12-31', alpha=0.05, fdr=0.1)
	with pytest.raises(ValueError, match='fdr'):
		services.download_trend(REGION, 'NDVI', 'Sentinel-2', '2018-01-01', '2022-12-31', fdr=2)
	# the GeoTIFF: the threshold over the pixels of its grid (its resolution), in its name, its file and its metadata
	info = {'q': 0.1, 'p_star': 0.003, 'm': 400, 'significant': 25}
	got = {}

	class Regions:
		def geometry(self):
			return Geometry('geometry')

	class Every:  # the trend of every pixel: cut to the regions, with the pixels of their edges
		def clipToCollection(self, regions):
			return 'every'

	class Geometry(str):
		def buffer(self, distance, error):
			return (str(self), distance, error)

	every = Every()

	class Grid:
		def describe(self):
			return {'width': 20, 'height': 20}

	monkeypatch.setattr(services.areas, 'region', lambda region: Regions())
	monkeypatch.setattr(services.variables, 'native_scale', lambda spec: 10)
	monkeypatch.setattr(services, '_fit_grid', lambda *a: (Grid(), 30.0))
	monkeypatch.setattr(services, '_trend', lambda *a, **k: ({'unit': '1'}, Regions(), 'img', None, 10, 'NDVI trend',
	                                                       every, 3, 5))
	monkeypatch.setattr(services.trends, 'few_years', lambda img, geometry, scale, k, grid=None, sample=None: got.update(
		few=(img, geometry, scale, k)) or {'min_years': k, 'left_out': 0, 'm': 400, 'scale': scale})
	monkeypatch.setattr(services.trends, 'fdr_mask', lambda img, geometry, scale, q, grid=None: got.update(
		mask=(img, geometry, scale, q), grid=grid) or ('masked', info))
	monkeypatch.setattr(services, 'download', lambda img, grid, path, **kw: got.update(img=img, path=path, **kw))
	monkeypatch.setattr(services, '_file_colours', lambda *a, **k: ({'min': -1, 'max': 1}, {'text': 'p1-p99'}))
	monkeypatch.setattr(services.variables, 'describe', lambda spec: {'variable': 'NDVI'})
	monkeypatch.setattr(services, 'make_spec', lambda *a, **k: {'unit': '1'})
	monkeypatch.setattr(services.variables, 'check_dates', lambda spec, what: None)
	monkeypatch.setattr(services, '_unit', lambda spec: '1')
	res = services.download_trend(REGION, 'NDVI', 'Sentinel-2', '2018-01-01', '2022-12-31', fdr=0.1,
	                              path=str(tmp_path / 'trend.tif'))
	assert got['mask'] == ('img', 'geometry', 30.0, 0.1) and got['img'] == 'masked'
	assert got['few'] == ('every', ('geometry', 60.0, 30.0), 30.0, 3) and res['few_years']['min_years'] == 3  # before the mask
	assert isinstance(got['grid'], Grid)  # the p-values of the pixels of the GeoTIFF (its crs and transform)
	assert res['fdr'] == info and res['name'] == 'NDVI trend, ' + trends.fdr_note(info)
	assert json.loads(got['metadata']['monitoreo'])['fdr'] == info
	res = services.download_trend(REGION, 'NDVI', 'Sentinel-2', '2018-01-01', '2022-12-31', fdr=0.1)
	assert got['path'].endswith('_fdr0_1.tif') and 'fdr' in res
	masked = types.SimpleNamespace(lt=lambda alpha: ('p <', alpha))  # with alpha, the pixels with p < alpha
	trend = types.SimpleNamespace(select=lambda band: masked, updateMask=lambda mask: ('masked', mask))
	monkeypatch.setattr(services, '_trend', lambda *a, **k: ({'unit': '1'}, Regions(), trend, None, 10, 'NDVI trend',
	                                                       every, 3, 5))
	res = services.download_trend(REGION, 'NDVI', 'Sentinel-2', '2018-01-01', '2022-12-31', alpha=0.05)
	assert 'fdr' not in res and '_fdr' not in got['path'] and got['img'] == ('masked', ('p <', 0.05))
	monkeypatch.setattr(services, '_trend', lambda *a, **k: ({'unit': '1'}, Regions(), 'img', None, 10, 'NDVI trend',
	                                                       every, 3, 5))
	# the map of tiles: every pixel of the data, or those under FDR_POINTS random points in a big region (as the app)
	monkeypatch.setattr(services, '_fit_grid', lambda regions, resolution, crs, max_pixels=None, native=None: got.update(
		fit=(resolution, crs, max_pixels, native)) or (Grid(), 250.0))

	class Stop(Exception):
		pass

	monkeypatch.setattr(services.trends, 'fdr_mask', lambda img, geometry, scale, q, grid=None, sample=None: got.update(
		mask=(img, geometry, scale, q, sample)) or (_ for _ in ()).throw(Stop()))
	with pytest.raises(Stop):  # a big region: the pixels of the data under random points, at their scale
		services.trend_map(REGION, 'NDVI', 'Sentinel-2', '2018-01-01', '2022-12-31', fdr=0.2)
	assert got['fit'] == (None, 'auto', trends.FDR_PIXELS, 10)
	assert got['mask'] == ('img', 'geometry', 10, 0.2, trends.FDR_POINTS)
	monkeypatch.setattr(services, '_fit_grid', lambda *a, **k: (Grid(), 10.0))
	with pytest.raises(Stop):  # a small one: every pixel of the data
		services.trend_map(REGION, 'NDVI', 'Sentinel-2', '2018-01-01', '2022-12-31', fdr=0.2)
	assert got['mask'] == ('img', 'geometry', 10, 0.2, None)


def test_the_command_line_the_mcp_server_and_the_references(monkeypatch):
	sent = {}
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	monkeypatch.setattr(services, 'download_trend', lambda region, **kw: sent.update(kw) or (_ for _ in ()).throw(
		ValueError('faked')))
	with pytest.raises(SystemExit):
		cli.main(['trend-map', 'NDVI', '--sensor', 'Sentinel-2', '--start', '2018-01-01', '--end', '2022-12-31',
		          '--region', json.dumps(REGION), '--fdr', '0.1'])
	assert sent['fdr'] == 0.1 and sent['alpha'] is None
	assert '--fdr Q' in cli.__doc__
	from monitoreo import mcp_server
	for name in ('trend_map', 'download_trend'):
		tool = getattr(mcp_server, name)
		assert inspect.signature(getattr(tool, 'fn', tool)).parameters['fdr'].default is None
	args = {'region': {'wdpa_id': 389011}, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2001-01-01',
	        'end': '2020-12-31'}
	ids = lambda tool, **more: {r['id'] for r in references.cite(tool, dict(args, **more))['references']}  # noqa: E731
	assert {'benjamini1995', 'wilks2016'} <= ids('trend_map', fdr=0.1) and {'benjamini1995', 'wilks2016'} <= ids(
		'download_trend', fdr=0.1)
	assert not {'benjamini1995', 'wilks2016'} & ids('trend_map') and not {'benjamini1995'} & ids('trend_table')
	dois = {r['id']: r['doi'] for r in references.cite('trend_map', dict(args, fdr=0.1))['references']}
	assert dois['benjamini1995'] == '10.1111/j.2517-6161.1995.tb02031.x' and dois['wilks2016'] == \
		'10.1175/BAMS-D-15-00267.1'


def test_the_reports_and_the_assistant():
	info = {'q': 0.1, 'p_star': 0.0031, 'm': 48210, 'significant': 1520}
	facts = dict(report.item_facts('download_trend', {'region': {'wdpa_id': 1}, 'fdr': 0.1}, {'fdr': info}))
	assert facts['Pixels'] == ('only those with a significant trend (Mann-Kendall) at the false discovery rate q = 0.1 '
	                           'of Benjamini-Hochberg, p ≤ 0.0031 (1,520 of 48,210 pixels)')
	facts = dict(report.item_facts('trend_map', {'region': {'wdpa_id': 1}, 'fdr': 0.1}, {'fdr': dict(info, p_star=0)}))
	assert facts['Pixels'].endswith('no significant pixel')


	# the assistant: a trend map with fdr is its trend table and, with «Significant pixels only», the maps at that rate
	import asyncio
	calls = []

	class Maps(assistant.Assistant):
		async def call(self, name, args):
			calls.append((name, args))
			return None, [json.dumps({'url': 'https://ee/{z}/{x}/{y}', 'bounds': [-3.6, 36.9, -3.5, 37.0],
			                          'unit': '[unitless] / year'})], []

	async def significant():
		a = Maps({**assistant.DEFAULTS, 'project': 'p'})
		args = {'region': {'wdpa_id': 389011}, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2018-01-01',
		        'end': '2024-12-31'}
		a.results.append({'id': 1, 'tool': 'trend_table', 'args': args, 'result': {}, 'image': None, 'title': 'T',
		                  'fdr': 0.1})
		shown = await a.period_map(a.results[0])
		calls.clear()
		return shown, await a.step_map(1, '', True)

	async def point():  # a trend map on a point keeps its fdr: «Significant pixels only» never adds alpha to it
		a = Maps({**assistant.DEFAULTS, 'project': 'p'})
		args = {'region': {'point': [-3.55, 36.95]}, 'variable': 'NDVI', 'sensor': 'Sentinel-2',
		        'start': '2018-01-01', 'end': '2024-12-31', 'fdr': 0.1}
		a.results.append({'id': 1, 'tool': 'trend_map', 'args': args, 'title': 'T', 'image': None,
		                  'result': {'url': 'https://ee/{z}/{x}/{y}', 'bounds': [-3.6, 36.9, -3.5, 37.0]}})
		calls.clear()
		return await a.step_map(1, '', True)

	shown = asyncio.run(point())
	assert calls[-1][0] == 'trend_map' and calls[-1][1]['fdr'] == 0.1 and 'alpha' not in calls[-1][1]
	assert shown['map']['fdr'] == 0.1
	calls.clear()
	shown, main = asyncio.run(significant())
	assert shown['map']['fdr'] == 0.1 and shown['map']['trend']
	assert calls[0][0] == 'trend_map' and calls[0][1]['fdr'] == 0.1 and 'alpha' not in calls[0][1]
	assert main['title'].split(' · ')[0].endswith(', significant pixels only (FDR q = 0.1, Benjamini-Hochberg)')
	with open(os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html'), encoding='utf-8') as f:
		page = f.read()
	assert 'Significant pixels only (FDR q = ${q})' in page and 'Solo píxeles significativos (FDR q = ' in page


def test_the_histogram_takes_the_p_values_of_pixels_of_the_data(monkeypatch):
	"""The histogram of a map of tiles: the p-value of the pixel of the data under each random point (sampleRegions
	at their scale: never a reduction at a bigger scale, where Earth Engine would compute the trend from inputs averaged
	over its pixels, nor an average of p-values); without points, reduceRegion at the scale or on the grid of a GeoTIFF."""
	ops = []

	class Fake:
		def __init__(self, name):
			self.name = name

		def __getattr__(self, attr):
			def call(*args, **kw):
				ops.append((self.name, attr, args, kw))
				return Fake(attr)
			return call

	class Reducer:
		@staticmethod
		def fixedHistogram(lo, hi, bins):
			ops.append(('Reducer', 'fixedHistogram', (lo, hi, bins), {}))
			return Fake('reducer')

	monkeypatch.setattr(trends, 'ee', type('ee', (), {'Reducer': Reducer, 'FeatureCollection': Fake('FeatureCollection'),
	                                                   'Filter': Fake('Filter')}))
	trends.fdr_histogram(Fake('img'), 'geometry', 10, sample=20000)
	names = [o[1] for o in ops]
	assert 'sampleRegions' in names and 'reduceRegion' not in names and 'reduceColumns' in names
	points = next(o for o in ops if o[1] == 'randomPoints')[3]
	assert points == {'region': 'geometry', 'points': 20000, 'seed': 0, 'maxError': 1}
	sample = next(o for o in ops if o[1] == 'sampleRegions')[3]
	assert sample['scale'] == 10 and sample['collection'].name == 'randomPoints' and sample['geometries'] is False
	assert next(o for o in ops if o[1] == 'notNull')[2] == (['lp'],)  # the points without a value left out
	assert names.index('filter') < names.index('reduceColumns')  # the points without a value left out
	assert next(o for o in ops if o[1] == 'reduceColumns')[2][1] == ['lp']
	ops.clear()
	trends.fdr_histogram(Fake('img'), 'geometry', 10)
	region = next(o for o in ops if o[1] == 'reduceRegion')[3]
	assert region['scale'] == 10 and 'sampleRegions' not in [o[1] for o in ops]
	assert trends.fdr_counts({'histogram': [[-12, 5], [-11.99, 6]]}) == [5, 6]  # the answer of reduceColumns
	assert trends.fdr_note({'q': 0.1, 'p_star': 0.001, 'm': 20000, 'significant': 90, 'scale': 10,
	                        'sampled': True}).endswith('90 of 20000 pixels of 10 m (random points)')


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_earth_engine_app_computes_the_same():
	"""gee/core.js (in Node, with an ee that computes nothing): the same bins, threshold, checks and note."""
	cases = [(counts_of(simulated(seed)), q) for seed, q in ((1, 0.1), (2, 0.05), (9, 0.2))]
	cases.append(([0] * trends.FDR_BINS, 0.1))
	rng = np.random.default_rng(3)  # without any significant pixel: also the smallest rate and p-value
	cases += [(counts_of(rng.uniform(low, 1, size=size)), 0.05) for low, size in ((0.2, 5000), (0.011, 40), (0.9, 7))]
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO, out = {bins: mo.FDR_BINS, logMin: mo.FDR_LOG_MIN, edges: mo.fdrEdges(), errors: []};
out.thresholds = input.cases.map(function (c) { return mo.bhThreshold(c[0], c[1]); });
out.notes = out.thresholds.map(function (t) { return mo.fdrNote(t, "en"); });
out.scaled = mo.fdrNote({q: 0.1, p_star: 0.0031, m: 48210, significant: 1520, scale: 30}, "es");
out.sampled = mo.fdrNote({q: 0.1, p_star: 0.001, m: 20000, significant: 90, scale: 10, sampled: true}, "en");
out.counts = mo.fdrCounts({p_value: [[-12, 3], [-11.99, 4]]});
out.checks = [mo.checkFdr(null), mo.checkFdr(0.1), mo.checkFdr('0.2'), mo.checkFdr('0,05')];
out.empty = mo.bhThreshold([], 0.1);
out.pixels = [mo.FDR_PIXELS, mo.FDR_POINTS];
var calls = [];
var fake = function (name) { return new Proxy(function () {}, {get: function (t, k) { return function () {
	calls.push([name, k, arguments[0]]); return fake(k); }; }}); };
global.ee = {FeatureCollection: fake('FeatureCollection'), Filter: fake('Filter'),
	Reducer: {fixedHistogram: function () { return 'reducer'; }}};
mo.fdrHistogram(fake('img'), 'geometry', 10, mo.FDR_POINTS);
out.calls = calls.map(function (c) { return c[1]; });
out.points = calls.filter(function (c) { return c[1] === 'randomPoints'; })[0][2];
out.sampled_at = calls.filter(function (c) { return c[1] === 'sampleRegions'; })[0][2].scale;
[[0, null], [1, null], ['x', null], [0.1, 0.05], ['', null]].forEach(function (a) {
	try { mo.checkFdr(a[0], a[1]); out.errors.push(null); } catch (e) { out.errors.push(e.message); }
});
process.stdout.write(JSON.stringify(out));
"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps({'cases': cases}), capture_output=True,
	                     text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert (out['bins'], out['logMin']) == (trends.FDR_BINS, trends.FDR_LOG_MIN)
	assert out['edges'] == pytest.approx(trends.fdr_edges(), rel=1e-12)
	for (counts, q), got in zip(cases, out['thresholds']):
		want = trends.bh_threshold(counts, q)
		assert got['m'] == want['m'] and got['significant'] == want['significant'] and got['q'] == q
		assert (got['p_star'] is None) == (want['p_star'] is None)
		if want['p_star'] is not None:
			assert got['p_star'] == pytest.approx(want['p_star'], rel=1e-12)
		assert [got.get('min_q'), got.get('min_p')] == [want.get('min_q'), want.get('min_p')]
	assert out['notes'][0].startswith('FDR q = 0.1 (Benjamini-Hochberg): p ≤ ') and out['notes'][3].endswith(
		'no pixel with a p-value')
	assert out['counts'] == [3, 4] and out['checks'] == [None, 0.1, 0.2, 0.05]  # a decimal comma too
	assert out['pixels'] == [trends.FDR_PIXELS, trends.FDR_POINTS]
	assert {'randomPoints', 'sampleRegions', 'notNull', 'reduceColumns'} <= set(out['calls'])  # as fdr_histogram
	assert 'reduceRegion' not in out['calls'] and out['sampled_at'] == 10
	assert out['points'] == {'region': 'geometry', 'points': 20000, 'seed': 0, 'maxError': 1}
	assert out['sampled'].endswith('90 of 20000 pixels of 10 m (random points)')
	assert out['empty'] == {'q': 0.1, 'p_star': None, 'm': 0, 'significant': 0}  # no pixel with a trend
	assert out['scaled'] == 'FDR q = 0.1 (Benjamini-Hochberg): p ≤ 0.0031, 1520 de 48210 píxeles de 30 m'
	assert trends.fdr_note({'q': 0.1, 'p_star': 0.0031, 'm': 48210, 'significant': 1520, 'scale': 30}) == \
		'FDR q = 0.1 (Benjamini-Hochberg): p <= 0.0031, 1520 of 48210 pixels of 30 m'
	assert all(out['errors'][:3]) and 'not both' in out['errors'][3] and out['errors'][4]  # '' refused, as in Python
	assert not math.isnan(out['thresholds'][0]['p_star'])


def test_the_earth_engine_app_has_the_option():
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		ui = f.read()
	assert "mo.fdrHistogram(trend, geom, fdrScale, fdrSample).evaluate(" in ui and \
		'var fdrScale = Number(e.m), fdrSample = rangeScale(e) > fdrScale ? mo.FDR_POINTS : null;' in ui and 'mo.fdrApply(trend, info)' in ui
	assert "'alpha', 'test', 'fdr', 'deseasonalize', 'min_years'].concat(SOURCE," in ui and 'if (state.fdr) p.fdr = mo.checkFdr(state.fdr);' in ui
	with open(os.path.join(GEE, 'monitoreo_app.js'), encoding='utf-8') as f:
		assert 'fdrHistogram' in f.read()  # the app built (gee/build.py --app-only)


def test_the_z_that_the_fdr_of_a_map_of_z_asks():
	"""The |z| that a pixel needs to pass p*: t* (two-sided, n - 1 degrees of freedom) × sqrt(1/k + 1/n). Student's t
	of reference (tables): 2.093 for p 0.05 and 19 df, 12.706 for p 0.05 and 1 df, 2.861 for p 0.01 and 19 df. The
	review of the end-to-end test (December 2026): with m = 3184 pixels a threshold near |z| 4.3."""
	assert trends.student_t(0.05, 19) == pytest.approx(2.093, abs=1e-3)
	assert trends.student_t(0.05, 1) == pytest.approx(12.706, abs=1e-3)
	assert trends.student_t(0.01, 19) == pytest.approx(2.861, abs=1e-3)
	assert trends.z_threshold(0.05, 20, 1) == pytest.approx(2.093 * (1 + 1 / 20) ** 0.5, abs=1e-3)
	assert trends.z_threshold(None, 20, 1) is None and trends.z_threshold(0.05, 1, 1) is None
	note = trends.fdr_note({'q': 0.1, 'p_star': 0.001, 'm': 3184, 'significant': 73, 'z_star': 4.31, 'years': [14, 1]})
	assert note.endswith('73 of 3184 pixels; |z| >= 4.4 with 14 and 1 years')  # rounded up: 4.31 fails 4.3


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_z_of_the_fdr_in_the_earth_engine_app():
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
var info = mo.zStar({q: 0.1, p_star: 0.001, m: 3184, significant: 73}, {period: ['2003-01-01', '2016-12-31'],
	season: ['05-09', '06-25']}, ['2017-01-01', '2017-12-31']);
process.stdout.write(JSON.stringify({t: [mo.studentT(0.05, 19), mo.studentT(0.01, 7)], z: mo.zThreshold(0.002, 12, 2),
	info: info, note: mo.fdrNote(info, 'en')}));
"""
	run = subprocess.run(['node', '-e', script, GEE], capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['t'] == pytest.approx([trends.student_t(0.05, 19), trends.student_t(0.01, 7)], rel=1e-9)
	assert out['z'] == pytest.approx(trends.z_threshold(0.002, 12, 2), rel=1e-9)
	assert out['info']['years'] == [14, 1]
	assert out['info']['z_star'] == pytest.approx(trends.z_threshold(0.001, 14, 1), rel=1e-9)
	assert out['note'].replace('≤', '<=').replace('≥', '>=') == trends.fdr_note(out['info'])
