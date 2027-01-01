"""The steps with only a part of their days (coverage.partial_sums: the year that is not over, the one that the period
cuts) in the charts of a series: a hollow diamond and its note, in every tool, without Earth Engine."""
import csv
import datetime as dt
import json
import shutil
import types
import warnings
from pathlib import Path

import pytest

from monitoreo import catalog, charts, coverage, readme, services, timeseries
from test_aerosols import _core

TODAY = dt.date(2026, 12, 28)
node = pytest.mark.skipif(not shutil.which('node'), reason='needs node')


def _named(spec, step, metric, today=TODAY):
	named = []
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		coverage.partial_sums(spec, timeseries.bins(spec, step), metric, today=today, step=step, named=named)
	return [a for a, _ in named]


SPECS = [(('ET', 'Modis', '2018-01-01', '2026-12-27'), 'annual', 'sum'),
         (('ET', 'Modis', '2018-01-01', '2026-12-27'), 'annual', 'mean'),
         (('ET', 'Modis', '2018-06-01', '2020-12-31'), 'annual', 'sum'),
         (('ET', 'Modis', '2020-01-01', '2020-12-31'), 'annual', 'sum'),
         (('PRECIP', 'TerraClimate', '2020-01-01', '2026-12-27'), 'annual', 'sum')]


def test_partial_sums_says_the_steps_that_it_names():
	assert _named(services.make_spec(*SPECS[0][0], metric='sum'), 'annual', 'sum') == ['2026-01-01']  # not over yet
	assert _named(services.make_spec(*SPECS[1][0], metric='mean'), 'annual', 'mean') == []  # the mean is not a total
	assert _named(services.make_spec(*SPECS[2][0], metric='sum'), 'annual', 'sum') == ['2018-06-01']  # cut by the period
	assert _named(services.make_spec(*SPECS[3][0], metric='sum'), 'annual', 'sum') == []


ROWS = [{'region': 'A', 'date': f'{y}-01-01', 'value': v, 'n_pixels': 9, 'n_images': 46, 'coverage': 0.9}
        for y, v in ((2024, 500.0), (2025, 480.0), (2026, 210.0))]


@pytest.fixture
def figures(monkeypatch):
	pytest.importorskip('matplotlib')
	out = []
	real = charts._png
	monkeypatch.setattr(charts, '_png', lambda fig, path=None: out.append(fig) or real(fig, path))
	return out


def _diamonds(ax):
	return [list(line.get_ydata()) for line in ax.lines if line.get_marker() == 'D']


def _legend(ax):
	return [t.get_text() for t in ax.get_legend().get_texts()] if ax.get_legend() else []


def test_the_series_marks_its_incomplete_year(monkeypatch, tmp_path, figures):
	class Day(dt.date):  # 27 December: the sum of the year misses a part of its days; its mean has more than 80 % of them
		@classmethod
		def today(cls):
			return cls(2026, 12, 27)
	monkeypatch.setattr(coverage, 'dt', types.SimpleNamespace(date=Day, timedelta=dt.timedelta, datetime=dt.datetime, timezone=dt.timezone))
	monkeypatch.setattr(services.areas, 'region', lambda r: None)
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		rows = [dict(r, date=f'{2024 + i}-01-01') for i, r in enumerate(ROWS)]
		monkeypatch.setattr(timeseries, 'series', lambda *a, **kw: ([dict(r) for r in rows], 500))
		args = dict(region={}, variable='ET', sensor='Modis', start='2024-01-01', end='2026-12-27',
		            step='annual', csv=str(tmp_path / 'a.csv'), chart=str(tmp_path / 'a.png'))
		res = services.time_series(metric='sum', **args)
		mean = services.time_series(metric='mean', **dict(args, csv=str(tmp_path / 'b.csv')))
	assert [bool(r.get('partial')) for r in res['rows']] == [False, False, True]
	assert not any(r.get('partial') for r in mean['rows'])
	assert _diamonds(figures[0].axes[0])[0] == [210.0] and charts.PARTIAL_LABEL in _legend(figures[0].axes[0])
	assert not _diamonds(figures[1].axes[0]) and not _legend(figures[1].axes[0])
	with open(res['csv'], encoding='utf-8') as f:  # the viewer and R read it from the file
		assert [r['partial'] for r in csv.DictReader(f)] == ['', '', '1']
	with open(mean['csv'], encoding='utf-8') as f:
		assert 'partial' not in next(csv.reader(f))
	assert 'part of their days' in readme.COLUMNS['partial']


def test_the_charts_by_day_of_the_year_and_with_bars(figures):
	rows = [dict(r, partial=1) if r['date'] == '2026-01-01' else dict(r) for r in ROWS]
	charts.doy_png(timeseries.with_doy([dict(r) for r in rows]))
	assert _diamonds(figures[0].axes[0])[0] == [210.0] and charts.PARTIAL_LABEL in _legend(figures[0].axes[0])
	charts.time_series_png(rows, bars=True)  # the snow cover days: a hollow bar
	ax = figures[1].axes[0]
	assert [p.get_facecolor()[:3] == (1, 1, 1) for p in ax.patches] == [False, False, True]
	assert charts.PARTIAL_LABEL in _legend(ax)
	thin = [dict(r, coverage=0.2) for r in rows]  # both reasons: each with its own mark
	charts.time_series_png(thin)
	assert {charts.PARTIAL_LABEL, charts.HOLLOW_LABEL} <= set(_legend(figures[2].axes[0]))


@node
def test_the_app_marks_the_same_steps():
	specs = []
	for args, step, metric in SPECS:
		s = services.make_spec(*args, metric=metric)
		specs.append({'ref': catalog.find(*args[:2])['ref'], 'period': args[2:], 'step': step, 'metric': metric,
		              'expect': _named(s, step, metric)})
	got = _core("""input.specs.map(function (x) {
		var s = {ref: x.ref, period: x.period, metric: x.metric, season: null, quality: {}}, named = [];
		mo.partialSums(s, mo.seriesBins(s, x.step), x.metric, false, input.today, x.step, named);
		return named.map(function (st) { return st[0]; });
	})""", {'specs': specs, 'today': TODAY.isoformat()})
	assert got == [x['expect'] for x in specs]
	rows = _core("""mo.markPartial({}, input.rows, [], [['2026-01-01', '2027-01-01']], false).map(function (r) { return mo.partial(r); })""",
	             {'rows': ROWS})
	assert rows == [False, False, True]


@node
def test_the_earth_engine_app_draws_them():
	from test_single_date_chart import SERIES, _chart
	rows = [dict(r) for r in ROWS]
	assert len(_chart(SERIES + '.table', rows)['cols']) == 2
	rows[2]['partial'] = 1
	style = [r['c'][2]['v'] for r in _chart(SERIES + '.table', rows)['rows']]
	assert style[:2] == [None, None] and style[2].startswith('point {shape-type: diamond;') and '#ffffff' in style[2]
	bars = [r['c'][2]['v'] for r in _chart(SERIES + '.table', rows, True)['rows']]  # the snow cover days
	assert bars[:2] == [None, None] and bars[2].startswith('fill-color: #ffffff')


VIEWER = """
MO.chart.render(el('div'), {id: 'r', chart: %s, csv: 'a.csv', step: 'annual', bars: %s, ylabel: 'ET'}, '').then(function () {
	console.log(JSON.stringify({spec: spec, notes: notes.map(function (n) { return [n.text, Boolean(n.hidden)]; })}));
});
"""


def _view(tmp_path, chart='series', bars=False, cut=True):
	import subprocess
	from test_snow_days_bars import VIEWER as PAGE
	path = tmp_path / 'a.csv'
	rows = [dict(r, partial=1) if cut and r['date'] == '2026-01-01' else r for r in ROWS]
	timeseries.write_csv(rows, str(path), {}, timeseries.COLUMNS + ['coverage', 'partial'])
	page = PAGE[:PAGE.index('MO.chart.render')].replace(
		'function el(tag, attrs) {\n	return {', "var notes = [];\nfunction el(tag, attrs, text) {\n	var node = {").replace(
		'replaceChildren: function () {}};', "replaceChildren: function () {}, text: text};\n"
		"	if (attrs && attrs.class === 'hint') notes.push(node);\n	return node;", 1)
	script = page + VIEWER % (json.dumps(chart), json.dumps(bars))
	assets = Path(charts.__file__).parent / 'viewer' / 'assets' / 'charts.js'
	run = subprocess.run(['node', '-e', script, str(assets)], input=path.read_text(encoding='utf-8'), capture_output=True,
	                     text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout.strip().splitlines()[-1])
	return out['spec'], [text for text, hidden in out['notes'] if not hidden]


@node
def test_the_results_viewer_draws_them(tmp_path):
	for chart in ('series', 'doy'):
		spec, notes = _view(tmp_path, chart)
		shapes = [x for x in spec['layer'] if 'shape' in x['encoding']]
		assert [r['date'] for r in shapes[0]['data']['values']] == ['2026-01-01']
		assert shapes[0]['encoding']['shape']['condition']['value'] == 'diamond'
		assert len(notes) == 1 and notes[0].startswith('Hollow diamonds')
	spec, notes = _view(tmp_path, bars=True)
	assert spec['encoding']['fill']['condition']['test'] == 'datum.partial' and len(notes) == 1
	spec, notes = _view(tmp_path, cut=False)
	assert not [x for x in spec['layer'] if 'shape' in x['encoding']] and not notes


def test_the_field_app_keeps_and_draws_them():
	from test_campo import WWW, app_function, read
	app = read(WWW, 'app.js')
	assert 'mo.markPartial(c.spec, rows, steps, incomplete, false)' in app_function(app, 'computeSeries')
	chart = app_function(app, 'chartFor')
	assert "mo.partial(x) ? 'rectRot' : 'circle'" in chart and 'rows.some(mo.partial)' in app_function(app, 'hollowText')
	assert "['partial', 'low_coverage'].filter" in app_function(app, 'csvOf')
	assert 'x.low_coverage ? {low_coverage: 1}' in app_function(app, 'computeSeries')


def test_the_hollow_marks_keep_the_colours_of_the_regions():
	"""Each set of hollow marks drawn without its colour took the next one of the cycle, so the second region changed."""
	import matplotlib.pyplot as plt
	fig, ax = plt.subplots()
	line, = ax.plot([0, 1], [1, 2])
	charts._hollow(ax, [{'date': '2026-01-01', 'value': 1, 'partial': 1}], lambda r: 0, line.get_color(), 4)
	second, = ax.plot([0, 1], [2, 3])
	assert second.get_color() == plt.rcParams['axes.prop_cycle'].by_key()['color'][1]
	plt.close(fig)
