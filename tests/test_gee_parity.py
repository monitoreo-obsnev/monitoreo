"""What the Earth Engine app computes as the package, without Earth Engine: in Node, gee/core.js gives the yearly values
from the months (mo.deseasonalizedYears as trends.deseasonalized_years) and on each pixel (mo.deseasonalize, with a fake
ee of arrays, NaN where masked, as trends._deseasonalized_images), refuses deseasonalize with other steps as
trends.check_deseasonalize, gives the standardized anomalies and their episodes (mo.anomalyOfSeries as
anomalies.of_series, monthly, 16-day with a season, annual and daily) with the errors of anomalies.check, and the
statistics of the whole region (mo.regionStatsRows: the coefficient of variation of composite.cv_number)."""

import datetime as dt
import json
import math
import os
import shutil
import subprocess

import numpy as np
import pytest

from monitoreo import anomalies, composite, trends

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
pytestmark = pytest.mark.skipif(not shutil.which('node'), reason='no Node')

# a fake ee of images of a few pixels (arrays, NaN where masked) and of their collections: what mo.deseasonalize uses
CORE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
function Img(a) { this.a = a; }
function other(o) { return o instanceof Img ? o.a : null; }
function map2(a, o, f) { var b = other(o); return a.map(function (x, i) { return f(x, b ? b[i] : o); }); }
Img.prototype.rename = function () { return this; };
Img.prototype.toDouble = function () { return this; };
Img.prototype.add = function (o) { return new Img(map2(this.a, o, function (x, y) { return x + y; })); };
Img.prototype.subtract = function (o) { return new Img(map2(this.a, o, function (x, y) { return x - y; })); };
Img.prototype.divide = function (o) { return new Img(map2(this.a, o, function (x, y) { return x / y; })); };
Img.prototype.ceil = function () { return new Img(this.a.map(Math.ceil)); };
Img.prototype.gte = function (o) {
	return new Img(map2(this.a, o, function (x, y) { return isNaN(x) ? NaN : x >= y ? 1 : 0; }));
};
Img.prototype.updateMask = function (m) {
	return new Img(this.a.map(function (x, i) { return isNaN(m.a[i]) || m.a[i] === 0 ? NaN : x; }));
};
function Col(images) { this.images = images; }
Col.prototype.mean = function () {
	var n = this.images[0].a.length, out = [];
	for (var i = 0; i < n; i++) {
		var v = this.images.map(function (im) { return im.a[i]; }).filter(function (x) { return !isNaN(x); });
		out.push(v.length ? v.reduce(function (a, b) { return a + b; }, 0) / v.length : NaN);
	}
	return new Img(out);
};
Col.prototype.count = function () {
	var n = this.images[0].a.length, out = [];
	for (var i = 0; i < n; i++) out.push(this.images.filter(function (im) { return !isNaN(im.a[i]); }).length);
	return new Img(out);
};
global.ee = new Proxy({}, {get: function (t, p) { return p in t ? t[p] : nothing(); }});  // nothing but these
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
ee.ImageCollection = {fromImages: function (images) { return new Col(images); }};
function attempt(f) { try { return f(); } catch (e) { return 'error: ' + e.message; } }
function nan(a) { return a.map(function (x) { return isNaN(x) ? null : x; }); }
var out = {};
out.years = input.years.map(function (c) { return mo.deseasonalizedYears(c); });
out.pixels = input.pixels.map(function (c) {
	var monthly = {};
	Object.keys(c).forEach(function (y) {
		monthly[y] = {};
		Object.keys(c[y]).forEach(function (m) {
			monthly[y][m] = new Img(c[y][m].map(function (x) { return x === null ? NaN : x; }));
		});
	});
	var months = {};
	Object.keys(c).forEach(function (y) { Object.keys(c[y]).forEach(function (m) { months[m] = true; }); });
	return mo.deseasonalize(monthly, Object.keys(months)).map(function (p) { return [p[0], nan(p[1].a)]; });
});
out.check = input.check.map(function (c) { return attempt(function () { mo.checkDeseasonalize(c[0], c[1]); return 'ok'; }); });
out.anomalies = input.anomalies.map(function (c) {
	var wins = c.step === '16-day' ? mo.windows(c.period, c.season) : [];
	return mo.anomalyOfSeries(c.rows, c.step, c.reference, c.threshold, c.min_years, wins, c.season);
});
out.anomalyCheck = input.anomalyCheck.map(function (c) { return attempt(function () { return mo.anomalyCheck.apply(null, c); }); });
out.stats = mo.regionStatsRows(input.stats);
out.episodeMaps = (input.episodeMaps || []).map(function (c) { return mo.episodeMap(c[0], c[1], c[2], c[3]); });
out.studentP = (input.p || []).map(function (c) { return mo.studentP(c[0], c[1]); });
out.anomalyWarnings = (input.anomalyWarnings || []).map(function (c) { return mo.anomalyWarnings(c[0], c[1], c[2], c[3]); });
process.stdout.write(JSON.stringify(out));
"""


def _node(data):
	run = subprocess.run(['node', '-e', CORE, GEE], input=json.dumps(data), capture_output=True, text=True,
	                     timeout=120)
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout)


def _close(a, b, where=''):
	if isinstance(a, dict):
		assert set(a) == set(b), (where, sorted(a), sorted(b))
		for k in a:
			_close(a[k], b[k], f'{where}.{k}')
	elif isinstance(a, (list, tuple)):
		assert len(a) == len(b), (where, a, b)
		for i, (x, y) in enumerate(zip(a, b)):
			_close(x, y, f'{where}[{i}]')
	elif isinstance(a, float) and b is not None and not isinstance(b, str):
		assert b == pytest.approx(a, rel=1e-9, abs=1e-12), (where, a, b)
	else:
		assert a == b, (where, a, b)


def _monthly(seed, gaps=0.2):
	"""Monthly rows of two regions (a seasonal cycle, a trend, noise and gaps) and the same values on 3 pixels of the
	first region: {year: {month: [pixel values or None]}}."""
	rng = np.random.default_rng(seed)
	rows, pixels = [], {}
	for y in range(2015, 2023):
		for m in range(1, 13):
			v = 0.4 + 0.2 * math.sin(2 * math.pi * m / 12) + 0.01 * (y - 2015) + rng.normal(0, 0.02, 3)
			v[rng.random(3) < gaps] = np.nan
			if m in (1, 2, 12):
				v[2] = np.nan  # the snow: no value in winter on the third pixel
			pixels.setdefault(str(y), {})[str(m)] = [None if math.isnan(x) else float(x) for x in v]
			for k, region in enumerate(('a', 'b')):
				if not math.isnan(v[k]):
					rows.append({'region': region, 'part': m, 'year': y, 'value': float(v[k]), 'n_pixels': 10 + m,
					             'n_images': 2})
	return rows, pixels


def test_the_years_from_their_months_as_the_package():
	cases = [_monthly(seed) for seed in (1, 2, 3)]
	out = _node({'years': [c[0] for c in cases], 'pixels': [c[1] for c in cases], 'check': [], 'anomalies': [],
	             'anomalyCheck': [], 'stats': []})
	for (rows, pixels), years, image in zip(cases, out['years'], out['pixels']):
		_close(trends.deseasonalized_years(rows), years)
		for k in range(3):  # each pixel as a region: the values of deseasonalized_years, masked as it leaves out
			one = [{'region': 'p', 'part': int(m), 'year': int(y), 'value': v[k]} for y in pixels for m, v in
			       pixels[y].items() if v[k] is not None]
			want = {r['year']: r['value'] for r in trends.deseasonalized_years(one)}
			got = {y: p[k] for y, p in image if p[k] is not None}
			assert set(got) == set(want), (k, sorted(got), sorted(want))
			for y in want:
				assert got[y] == pytest.approx(want[y], rel=1e-9), (k, y)


def test_deseasonalize_only_with_the_annual_step():
	steps = [(True, 'annual'), (True, 'monthly'), (True, '16-day'), (False, 'monthly'), (None, '16-day')]
	out = _node({'years': [], 'pixels': [], 'check': steps, 'anomalies': [], 'anomalyCheck': [], 'stats': []})
	for (on, step), got in zip(steps, out['check']):
		try:
			trends.check_deseasonalize(on, step)
			want = 'ok'
		except ValueError as e:
			want = f'error: {e}'
		assert got == want, (on, step)


def _series(step, start, end, season=None, seed=0):
	"""The rows of a series of STEP with a seasonal cycle, noise, gaps and a dry spell in its last year."""
	rng = np.random.default_rng(seed)
	first, last = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
	if step == 'daily':
		days = [first + dt.timedelta(d) for d in range(0, (last - first).days + 1, 2)]
	elif step == 'annual':
		days = [dt.date(y, 1, 1) for y in range(first.year, last.year + 1)]
	elif step == 'monthly':
		days = [dt.date(y, m, 1) for y in range(first.year, last.year + 1) for m in range(1, 13)]
	else:
		days = [w[1] + dt.timedelta(16 * k) for w in composite.windows([start, end], season)
		        for k in range(23) if w[1] + dt.timedelta(16 * k) < w[2]]
	rows = []
	for d in days:
		v = 0.4 + 0.2 * math.sin(2 * math.pi * d.timetuple().tm_yday / 365) + rng.normal(0, 0.03)
		if d.year == last.year and d.month in (6, 7, 8, 9):
			v -= 0.15
		rows.append({'date': d.isoformat(), 'value': None if rng.random() < 0.08 else float(v)})
	return rows


CASES = [
	('monthly', '2015-01-01', '2022-12-31', None, ['2015-01-01', '2020-12-31'], 1.5, 3),
	('monthly', '2015-01-01', '2022-12-31', None, None, 1.0, 3),
	('16-day', '2015-01-01', '2021-12-31', ['03-01', '10-31'], ['2015-01-01', '2019-12-31'], 1.5, 3),
	('annual', '2000-01-01', '2022-12-31', None, ['2000-01-01', '2015-12-31'], 1.5, 5),
	('daily', '2018-01-01', '2021-12-31', None, ['2018-01-01', '2020-12-31'], 2.0, 3),
]


def test_the_anomalies_and_their_episodes_as_the_package():
	data = [{'rows': _series(step, a, b, season, seed), 'step': step, 'period': [a, b], 'season': season,
	         'reference': ref or [a, b], 'threshold': th, 'min_years': my}
	        for seed, (step, a, b, season, ref, th, my) in enumerate(CASES)]
	out = _node({'years': [], 'pixels': [], 'check': [], 'anomalies': data, 'anomalyCheck': [], 'stats': []})
	for c, got in zip(data, out['anomalies']):
		wins = composite.windows(c['period'], c['season']) if c['step'] == '16-day' else []
		ref = tuple(dt.date.fromisoformat(x) for x in c['reference'])
		want = anomalies.of_series(c['rows'], c['step'], ref, c['threshold'], c['min_years'], wins, c['season'])
		_close(want, got, c['step'])
	assert any(r['episodes'] for r in out['anomalies'])
	# the warnings of their references (anomalies.warnings_of), with the summaries of the package
	cases = [[{'x': a['summary']}, c['step'], c['threshold'], c['reference']] for c, a in zip(data, out['anomalies'])]
	warned = _node({'years': [], 'pixels': [], 'check': [], 'anomalies': [], 'anomalyCheck': [], 'stats': [],
	                'anomalyWarnings': cases})['anomalyWarnings']
	for (summary, step, th, ref), got in zip(cases, warned):
		dates = tuple(dt.date.fromisoformat(x) for x in ref)
		assert got == anomalies.warnings_of(summary, step, th, dates), step
	assert any(warned)


def test_the_reference_and_the_threshold_refused_as_the_package():
	cases = [['monthly', '2015-01-01', '2022-12-31', None, None, None],
	         ['weekly', '2015-01-01', '2022-12-31', None, None, None],
	         ['monthly', '2015-01-01', '2022-12-31', ['2014-01-01', '2020-12-31'], None, None],
	         ['monthly', '2015-01-01', '2022-12-31', ['2020-01-01', '2019-12-31'], None, None],
	         ['monthly', '2015-01-01', '2022-12-31', ['2015-01-01', '2016-12-31'], None, None],
	         ['monthly', '2015-01-01', '2022-12-31', None, 0, None],
	         ['monthly', '2015-01-01', '2022-12-31', None, 2, 1],
	         ['monthly', '2015-01-01', '2022-12-31', ['2015-01-01', '2020-12-31'], 2.5, 4],
	         ['annual', '2015-01-01', '2022-12-31', ['x', 'y'], None, None],
	         ['annual', '2015-01-01', '2022-12-31', [2015, 2020], None, None],
	         ['annual', '2015-01-01', '2022-12-31', ['2015', '2020-06-30'], None, None],
	         ['annual', '2015-01-01', '2022-12-31', ['2015', '20'], None, None],
	         ['annual', '2015-01-01', '2022-12-31', '2015', None, None]]
	out = _node({'years': [], 'pixels': [], 'check': [], 'anomalies': [], 'anomalyCheck': cases, 'stats': []})
	for c, got in zip(cases, out['anomalyCheck']):
		args = [x for x in c]
		kw = {}
		if args[4] is not None:
			kw['threshold'] = args[4]
		if args[5] is not None:
			kw['min_years'] = args[5]
		try:
			step, ref, th, my = anomalies.check(args[0], args[1], args[2], args[3], **kw)
			want = [step, [ref[0].isoformat(), ref[1].isoformat()], th, my]
		except ValueError as e:
			want = f'error: {e}'
		if isinstance(want, str):  # the same words (the values as JavaScript writes them: weekly, 0)
			assert got == want.replace("'weekly'", 'weekly').replace('not 0.0', 'not 0'), (c, got, want)
		else:
			assert got == want, (c, got)


def test_the_statistics_of_the_whole_region():
	features = [{'properties': {'name': 'a', 'mean': 0.5, 'stdDev': 0.1, 'min': 0.1, 'p5': 0.2, 'p50': 0.5,
	                            'p95': 0.8, 'max': 0.9, 'count': 120}},
	            {'properties': {'name': 'b', 'mean': 0, 'stdDev': 0.1, 'count': 3}},
	            {'properties': {'name': 7}}]
	out = _node({'years': [], 'pixels': [], 'check': [], 'anomalies': [], 'anomalyCheck': [], 'stats': features})
	a, b, c = out['stats']
	assert a == {'region': 'a', 'mean': 0.5, 'std': 0.1, 'cv': pytest.approx(composite.cv_number(0.5, 0.1)), 'min': 0.1,
	             'p5': 0.2, 'p50': 0.5, 'p95': 0.8, 'max': 0.9, 'n_pixels': 120}
	assert b['cv'] is None and composite.cv_number(0, 0.1) is None  # a mean of 0: no coefficient of variation
	assert c['region'] == '7' and c['n_pixels'] is None and c['mean'] is None


# the panel of the app (gee/ui.js in Node, with the ui and ee of tests/test_themes.py): the series answered by ANSWER
PANEL_STEPS = r"""
function rowWith(label) {  // the widgets after the label LABEL in its row
	return find(controls, 'Panel', function (w) {
		return w.children[0] && w.children[0].kind === 'Label' && w.children[0].opts.value === label;
	})[0].children;
}
var info = {info: {area: 8e7, centroid: [-3.56, 36.9], total: 8e7, boundsArea: 9e7}, n: 1};
var rows = {features: input.rows.map(function (r) { return {properties: r}; })};
var out = {};
answer = info;
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
textbox(function (w) { return w.opts.value === '2025-01-01'; }).opts.onChange('2015-01-01');
textbox(function (w) { return w.opts.value === '2025-12-31'; }).opts.onChange('2022-12-31');
// the standardized anomalies of the monthly series, against 2015-2020, |z| >= 1.5
var ref = rowWith('Reference period');
ref[1].opts.onChange('2015-01-01');
ref[2].opts.onChange('2020-12-31');
answer = rows;
button('Compute the anomalies').opts.onClick();
out.anomalies = last();
out.tables = find(results, 'Chart', function (c) { return c.opts.type === 'Table'; }).map(function (c) {
	return c.opts.table;
});
out.bars = find(results, 'Chart', function (c) { return c.opts.type === 'ComboChart'; }).map(function (c) {
	return c.opts.table.rows.map(function (r) { return r.c[1].v; });
});
out.parameters = parametersReport('anomalies');
// the map of the strongest episode: its button sets Compare with in z and the dates of the episode
var episodeSelect = find(results, 'Select', function () { return true; });
out.episodeItems = episodeSelect.length ? episodeSelect[episodeSelect.length - 1].opts.items.length : 0;
var mapButton = find(results, 'Button', function (b) { return b.opts.label === 'Map of the episode'; });
out.episodeButton = mapButton.length;
// the trends of the years from their months: the box only with the annual step
out.boxBefore = Boolean(check('Each year from its months (annual step)'));
rowWith('Parts of the year')[1].opts.onChange('annual');
check('Each year from its months (annual step)').opts.onChange(true);
answer = rows;
button('Trend table').opts.onClick();
out.trends = find(results, 'Chart', function (c) { return c.opts.type === 'Table'; })[0].opts.table;
out.trendTitle = texts(results).filter(function (x) { return x.indexOf('from the months') >= 0; })[0] || texts(results).join(' | ');
// the statistics of the whole region
answer = {features: [{properties: {name: 'Map view', mean: 0.5, stdDev: 0.1, min: 0.1, p5: 0.2, p50: 0.5, p95: 0.8,
	max: 0.9, count: 120}}]};
button('Statistics of the region').opts.onClick();
out.stats = find(results, 'Chart', function (c) { return c.opts.type === 'Table'; })[0].opts.table;
// (last: it changes the dates of the panel)
try { mapButton[0].opts.onClick(); } catch (e) { out.episodeError = String(e); }
out.episodeOther = textbox(function (w) { return /^\d{4}-01-01$/.test(w.opts.value) && w.opts.value !== '2015-01-01'; });
out.episodeOther = out.episodeOther ? out.episodeOther.opts.value : null;
out.episodeZ = find(controls, 'Checkbox', function (c) {
	return String(c.opts.label).indexOf('In standardized anomalies (z)') === 0;
}).map(function (c) { return c.opts.value; });
button('Español').opts.onClick();
out.spanish = ['Calcular las anomalías', 'Estadísticas de la región'].map(function (b) { return Boolean(button(b)); });
process.stdout.write(JSON.stringify(out));
"""


def test_the_panel_computes_the_anomalies_the_years_from_their_months_and_the_region():
	from test_themes import PANEL, _build
	from monitoreo import catalog
	monthly = _series('monthly', '2015-01-01', '2022-12-31', seed=7)
	rows = [dict(r, region='Map view', n_pixels=4, n_images=1) for r in monthly]
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': {},
	        'rows': rows}
	script = PANEL[:PANEL.index('var out = {};')] + PANEL_STEPS.replace("parametersReport('anomalies')", 'null')
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(data), capture_output=True, text=True,
	                     timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	# March 2017 is left out: Sentinel-2 begins on the 28th (coverage.thin)
	monthly = [dict(r, value=None) if r['date'] == '2017-03-01' else r for r in monthly]
	want = anomalies.of_series(monthly, 'monthly', (dt.date(2015, 1, 1), dt.date(2020, 12, 31)), 1.5)
	bars, = out['bars']  # the z of each step of the chart: those of the package
	assert len(bars) == len(want['rows']) and all((a is None and r['z'] is None) or a == pytest.approx(r['z'], rel=1e-9)
	                                              for a, r in zip(bars, want['rows']))
	episodes = out['tables'][0]
	assert episodes[0] == ['Region', 'Sign', 'Start', 'End', 'Steps', 'Peak', 'Intensity', 'Mean z']
	assert [r[1:5] for r in episodes[1:]] == [[e['sign'], e['start'], e['end'], e['steps']] for e in want['episodes']]
	assert want['episodes'] and any(t.startswith('Map view: ') for t in out['anomalies']['texts'])
	strongest = max(want['episodes'], key=lambda e: abs(e['peak']))
	maps = [e for e in want['episodes'] if anomalies.episode_map(e, 'monthly', ['2015-01-01', '2020-12-31'])]
	assert out['episodeButton'] == 1 and out['episodeItems'] == len(maps), out
	assert 'episodeError' not in out, out.get('episodeError')
	assert out['episodeZ'] == [True] and out['episodeOther'] == strongest['start'][:4] + '-01-01', out
	# the trend of the years from their months, as trend_table with deseasonalize
	assert out['boxBefore'] is False and 'from the months' in out['trendTitle']
	parts = [{'region': 'Map view', 'part': int(r['date'][5:7]), 'year': int(r['date'][:4]), 'value': r['value']}
	         for r in monthly if r['value'] is not None]
	trend, = trends.trend_rows(trends.deseasonalized_years(parts), 'annual', 2015)
	table = out['trends']
	row = dict(zip(table[0], table[1]))
	slope, = [v for k, v in row.items() if k.startswith('Sen (') and 'median' not in k]
	assert row['Sen (median)'] == slope and row['p (median)'] == row['p']  # both metrics have the same values here
	assert table[1][1] == trend['n'] and float(slope) == pytest.approx(trend['slope'], rel=5e-3)  # 3 digits
	assert float(row['p (MK-AR1)']) == pytest.approx(trend['p_ar1'], abs=6e-4) and float(row['φ']) == pytest.approx(trend['phi'], abs=6e-3)
	assert out['stats'][0][:4] == ['Region', 'mean', 'std', 'cv'] and out['stats'][1][0] == 'Map view'
	assert out['spanish'] == [True, True]


def test_the_map_of_each_episode_as_the_package():
	"""The arguments of the map of an episode on each pixel (anomalies.episode_map): the same in the app."""
	from monitoreo import anomalies
	ref = ['2010-01-01', '2014-12-31']
	cases = [[{'start': a, 'end': b}, step, ref, season] for a, b, step, season in (
		('2020-05-01', '2020-07-01', 'monthly', None), ('2020-02-01', '2020-02-01', 'monthly', None),
		('2021-11-01', '2022-01-01', 'monthly', None), ('2020-12-18', '2020-12-18', '16-day', None),
		('2020-06-25', '2020-07-11', '16-day', None), ('2020-07-03', '2020-07-05', 'daily', None),
		('2018-01-01', '2019-01-01', 'annual', ['06-01', '09-30']), ('2018-01-01', '2018-01-01', 'annual', None),
		('2019-01-01', '2019-12-01', 'monthly', None), ('2020-01-01', '2020-12-01', 'monthly', None),
		('2017-11-01', '2017-11-01', 'annual', ['11-01', '03-31']), ('2020-09-21', '2020-09-21', '16-day', ['06-01', '09-30']),
		('2020-09-01', '2020-09-01', 'monthly', ['06-01', '09-15']), ('2020-02-01', '2020-02-01', 'monthly', ['02-29', '03-31']))]
	cases.append([{'start': '2020-05-01', 'end': '2020-05-01'}, 'monthly', ['2018-01-01', '2019-12-31'], None])
	cases += [[{'start': a, 'end': b}, 'annual', r, s] for a, b, r, s in (  # seasons across the new year
		('2022-10-01', '2023-10-01', ['2000-10-01', '2020-05-31'], ['10-01', '05-31']),
		('2022-10-01', '2022-10-01', ['2000-10-01', '2020-09-30'], ['10-01', '05-31']),
		('2022-10-01', '2022-10-01', ['2000-10-01', '2020-12-31'], ['10-01', '05-31']),
		('2001-01-01', '2001-01-01', ['2000-11-15', '2020-12-31'], ['10-01', '05-31']),
		('2021-11-01', '2021-11-01', ['2005-11-01', '2014-12-31'], ['11-01', '02-29']),
		('2021-10-01', '2021-10-01', ['2010-10-01', '2012-09-30'], ['10-01', '05-31']))]
	out = _node({'years': [], 'pixels': [], 'check': [], 'anomalies': [], 'anomalyCheck': [], 'stats': [],
	             'episodeMaps': cases})
	assert out['episodeMaps'] == [anomalies.episode_map(*c) for c in cases]
	assert sum(m is None for m in out['episodeMaps']) == 3


def test_the_p_value_of_student_as_the_package():
	"""The p-value of the z map (Student's t, trends.student_p): the same in the app."""
	from monitoreo import trends
	cases = [[t, df] for df in (1, 2, 3, 4, 9, 10, 29, 30) for t in (0, 0.5, 1.96, 2.7764, 12.706)]
	got = _node({'years': [], 'pixels': [], 'check': [], 'anomalies': [], 'anomalyCheck': [], 'stats': [],
	             'p': cases})['studentP']
	assert got == pytest.approx([trends.student_p(t, df) for t, df in cases], abs=1e-12)
