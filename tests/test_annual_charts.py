"""The charts and tables of the results with an annual step, and the room they take, without Earth Engine:

- the comparison of two periods with a single part of the year draws the value of each year and the mean of each period
  (charts.comparison_png, the results viewer and the Earth Engine app), not two lone points, and its table and CSV have
  the standard deviation between the years of each period;
- the chart of the recovery has its legend under the charts and, with an annual step, one line of the affected area;
- in the results viewer (src/monitoreo/viewer/assets/charts.js in Node), the bars of the annual anomalies are 80 % of
  the band of their year, the charts one over another leave room for their y axis, and the table of the recovery shows
  its main columns, with the others behind a button."""

import csv
import datetime as dt
import json
import os
import shutil
import statistics
import subprocess

import pytest
from matplotlib.figure import Figure

from monitoreo import catalog, charts, mcp_server, publish, recovery, services, trends

node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')
GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
CHARTS_JS = os.path.join(os.path.dirname(publish.__file__), 'viewer', 'assets', 'charts.js')
VALUES = {2017: 0.42, 2018: 0.47, 2019: 0.44, 2020: 0.45, 2021: 0.36, 2022: 0.36, 2023: 0.38, 2024: 0.40, 2025: None}
CALL = {'region': {'bbox': [-3.62, 36.86, -3.50, 36.93]}, 'variable': 'NDVI', 'sensor': 'Sentinel-2',
        'start': '2017-01-01', 'end': '2020-12-31', 'other_start': '2021-01-01', 'other_end': '2025-12-31',
        'step': 'annual', 'season': ['06-01', '09-15'], 'scale': 60}


def _rows(region='park', shift=0.0, coverage=1.0):
	return [{'region': region, 'part': 0, 'year': y, 'value': None if v is None else v + shift, 'coverage': coverage,
	         'period': 'reference' if y < 2021 else 'other'} for y, v in VALUES.items()]


def _profile(rows):
	return trends.profile([r for r in rows if r['period'] == 'reference'], [r for r in rows if r['period'] == 'other'])


@pytest.fixture
def compared(monkeypatch):
	"""services.compare_series without Earth Engine: VALUES in the region park (those of the step annual), and the same
	values in every part of the others."""

	def series(spec, regions, step='monthly', metric='mean', stat='mean', scale=None, progress=None, steps=None, **kw):
		return [{'region': 'park', 'date': s[0], 'value': VALUES[int(str(s[0])[:4])], 'n_pixels': 5, 'n_images': 9,
		         'coverage': 1.0} for s in steps], scale or 60.0

	monkeypatch.setattr(services.areas, 'region', lambda region: 'regions')
	monkeypatch.setattr(services.timeseries, 'series', series)


@pytest.fixture
def figures(monkeypatch):
	"""The figures drawn by monitoreo.charts."""
	made, png = [], charts._png
	monkeypatch.setattr(charts, '_png', lambda fig, path=None, *a, **k: made.append(fig) or png(fig, path, *a, **k))
	return made


# the standard deviation between the years --------------------------------------------------------------------------

def test_the_profile_has_the_standard_deviation_between_years():
	row, = _profile(_rows())
	assert row['std_reference'] == pytest.approx(statistics.stdev([0.42, 0.47, 0.44, 0.45]))
	assert row['std_other'] == pytest.approx(statistics.stdev([0.36, 0.36, 0.38, 0.40]))  # 2025 has no value
	assert (row['n_reference'], row['n_other']) == (4, 4)
	one, = _profile([r for r in _rows() if r['year'] < 2022])
	assert one['n_other'] == 1 and one['std_other'] is None  # one year has no standard deviation, not 0
	none, = _profile([r for r in _rows() if r['year'] < 2021])
	assert none['other'] is None and none['std_other'] is None


def test_the_table_and_the_csv_of_a_comparison_have_it(compared, tmp_path):
	path = str(tmp_path / 'c.csv')
	res = services.compare_series(csv=path, **CALL)
	with open(path, encoding='utf-8') as f:
		row, = csv.DictReader(f)
	assert list(row)[:len(services.COMPARISON_COLUMNS)] == services.COMPARISON_COLUMNS
	assert float(row['std_reference']) == pytest.approx(statistics.stdev([0.42, 0.47, 0.44, 0.45]), rel=1e-4)
	assert res['profile'][0]['std_other'] == pytest.approx(statistics.stdev([0.36, 0.36, 0.38, 0.40]))
	with open(res['readme'], encoding='utf-8') as f:
		text = f.read()
	assert 'std_reference' in text and 'std_other' in text  # its README says what they are


# the comparison of a single part, as PNG ---------------------------------------------------------------------------

def _drawn(ax):
	return [(list(line.get_xdata()), list(line.get_ydata()), line) for line in ax.lines]


def test_the_png_of_an_annual_comparison_has_the_years_and_the_means(compared, figures, tmp_path):
	services.compare_series(chart=str(tmp_path / 'c.png'), **CALL)
	ax, = figures[-1].axes
	lines = _drawn(ax)
	points = {tuple(x): y for x, y, line in lines if line.get_linestyle() == 'None'}
	assert points == {(2017, 2018, 2019, 2020): [0.42, 0.47, 0.44, 0.45], (2021, 2022, 2023, 2024): [0.36, 0.36, 0.38, 0.40]}
	means = [y for _, y, line in lines if line.get_linestyle() != 'None']
	assert means == [[pytest.approx(0.445)] * 2, [pytest.approx(0.375)] * 2]
	colours = [line.get_color() for _, _, line in lines]
	assert len(set(colours)) == 2  # a colour per period, that of its mean too


def test_the_png_of_several_regions_has_a_panel_each(figures):
	rows = [r for i in range(26) for r in _rows(f'park {i}', i / 100)]
	charts.comparison_png(_profile(rows), {0: 'year'}, title='NDVI', rows=rows)
	fig = figures[-1]
	shown = [ax for ax in fig.axes if ax.get_visible()]
	assert len(shown) == charts.COMPARISON_PANELS and '2 more in the table' in fig._suptitle.get_text()
	assert len({ax.get_ylim() for ax in shown}) == 1  # the same axis: the regions compare
	charts.comparison_png(_profile(rows[:9]), {0: 'year'})  # without the years: the means, as before
	assert len(figures[-1].axes[0].lines) == 2


def test_the_png_of_a_monthly_comparison_is_as_before(figures):
	rows = [dict(r, part=m) for m in range(1, 13) for r in _rows()]
	charts.comparison_png(_profile(rows), {m: str(m) for m in range(1, 13)}, rows=rows)
	assert [len(line.get_xdata()) for line in figures[-1].axes[0].lines] == [12, 12]


# the recovery, as PNG ----------------------------------------------------------------------------------------------

def _recovery(step):
	def of(values):
		if step == 'annual':
			return [{'date': f'{2010 + i}-01-01', 'value': v} for i, v in enumerate(values)]
		return [{'date': dt.date(2010 + i, m, 1).isoformat(), 'value': v + 0.05 * (m in (5, 6, 7))}
		        for i, v in enumerate(values) for m in range(1, 13)]
	burnt = of([0.60, 0.62, 0.61, 0.60, 0.63, 0.30, 0.40, 0.50, 0.58, 0.61, 0.62])
	control = of([0.61, 0.60, 0.62, 0.61, 0.62, 0.61, 0.60, 0.62, 0.61, 0.60, 0.62])
	event = dt.date(2014, 12, 31)
	return (recovery.of_series(burnt, step, event, 4), recovery.of_series(control, step, event, 4),
	        recovery.of_series(recovery.difference(burnt, control, step), step, event, 4, relative=False), event)


def _labels(fig):
	return [t.get_text() for t in fig.legends[0].get_texts()]


@pytest.mark.parametrize('step', ['annual', 'monthly'])
def test_the_legend_of_the_recovery_is_under_the_charts(figures, step):
	a, c, d, event = _recovery(step)
	charts.recovery_png(a, d, event, names=('burnt area of a long name', 'control'), control=c, title='NDVI',
	                    source='COPERNICUS/S2_SR_HARMONIZED', annual=step == 'annual')
	fig = figures[-1]
	assert not [ax for ax in fig.axes if ax.get_legend()] and len(fig.legends) == 1
	from matplotlib.backends.backend_agg import FigureCanvasAgg
	canvas = FigureCanvasAgg(fig)
	canvas.draw()
	box = fig.legends[0].get_window_extent(canvas.get_renderer())
	for ax in fig.axes:
		assert box.y1 <= ax.get_tightbbox(canvas.get_renderer()).y0 + 1
	assert box.x0 >= 0 and box.x1 <= fig.bbox.width and 'event' in _labels(fig)


def test_an_annual_recovery_has_one_line_of_the_affected_area(figures):
	for step, n in (('annual', 1), ('monthly', 3)):
		a, c, d, event = _recovery(step)
		charts.recovery_png(a, d, event, names=('burnt', 'control'), control=c, annual=step == 'annual')
		dates = len(a['_series']['dates'])
		upper = [line for line in figures[-1].axes[0].lines if len(line.get_xdata()) == dates + 1]  # the break at the event
		assert len(upper) == n + 1, step  # and that of the control
		text = ' '.join(_labels(figures[-1]))
		assert ('STL' in text) == ('without seasonality' in text) == (step == 'monthly')
		if step == 'annual':  # the line drawn is the value of each year; tINF and tREF are read on the running median
			assert [y for y in upper[0].get_ydata() if y == y] == list(a['_series']['values']) and 'tINF (of the median of 3 years)' in text


# the MCP server and the results viewer -----------------------------------------------------------------------------

def _published(tmp_path, args, name='r', tool='compare_series', alone=False):
	res = getattr(services, tool)(csv=str(tmp_path / f'{name}.csv'), **args)
	item = {'file': res['csv']} if alone else {'tool': tool, 'args': args, 'result': res}
	folder = tmp_path / name
	folder.mkdir()
	spec = {'title': 'x', 'summary': 'y', 'region': {'name': 'z'}, 'results': [item]}
	rep = publish.build(spec, name, str(tmp_path), [], None, str(folder))
	assert publish.check_report(rep, str(folder)) == []
	result = rep['results'][0]
	with open(folder / result['csv'], encoding='utf-8') as f:
		return result, f.read()


def test_the_report_has_the_years_of_an_annual_comparison(compared, tmp_path):
	result, _ = _published(tmp_path, CALL)
	assert [(y['period'], y['year'], y['value']) for y in result['yearly']] == [
		('reference' if y < 2021 else 'other', y, v) for y, v in VALUES.items() if v is not None]
	assert 'yearly' not in _published(tmp_path, dict(CALL, step='monthly', season=None), 'm')[0]
	assert mcp_server.services.trends.yearly_values(_rows()) == [
		{k: r[k] for k in ('region', 'period', 'year', 'value', 'coverage')} for r in _rows() if r['value'] is not None]


VIEWER = r"""
global.MO = Object.assign(MO, {signed: String});
var button;
(async function () {
	var container = el('div');
	var drawn = await MO.chart.render(container, input.result, '');
	var out = {specs: specs, patched: null, tables: []};
	var table = drawn.table ? drawn.table() : container;
	function heads() { return all(table).filter(function (n) { return n.tag === 'th'; }).map(function (n) { return n.children.join(''); }); }
	out.tables.push(heads());
	button = all(table).filter(function (n) { return n.tag === 'button' && /more-columns/.test(n.attrs.class); })[0];
	if (button) for (var i = 0; i < 2; i++) { button.attrs.onclick(); out.tables.push(heads()); out.button = button.textContent; }
	if (patch) out.patched = patch({signals: [{name: 'width', init: 'isFinite(containerSize()[0]) ? containerSize()[0] : 200',
		on: [{update: 'isFinite(containerSize()[0]) ? containerSize()[0] : 200', events: 'window:resize'}]},
		{name: 'other', value: 1}]});
	process.stdout.write(JSON.stringify(out));
})().catch(function (e) { console.error(e.stack || e); process.exit(1); });
"""


def _viewer(result, text):
	"""What the viewer of results does with RESULT (of report.json) and its CSV TEXT: the specs given to vegaEmbed, the
	columns of its table (and after each click of its button), and the change of the compiled spec."""
	from test_doy_profile_viewer import VIEWER as BASE
	script = BASE[:BASE.index('(async function () {')]
	script = script.replace('return node;\n}', """node.setAttribute = function (k, v) { node.attrs[k] = v; };
	node.getAttribute = function (k) { return node.attrs[k]; };
	node.focus = function () {};
	return node;
}
var patch = null;""", 1)
	fake = "{ specs.push(JSON.parse(JSON.stringify(spec))); return {}; }"
	assert fake in script
	# a chart of 1000 px in a card of 900, with its y axis: the plots give up the room of the axis
	script = script.replace('async function (box, spec) ' + fake, """async function (box, spec, options) {
	specs.push(JSON.parse(JSON.stringify(spec)));
	patch = options.patch || null;
	box.querySelector = function () { return {getBoundingClientRect: function () { return {width: 1000}; },
		parentElement: {clientWidth: 900}}; };
	var view = {room: 60, signal: function (k, v) { if (v === undefined) return view.room; view.room = v; specs.room = v; return view; },
		runAsync: async function () { specs[specs.length - 1].room = view.room; }};
	return {view: view};
}""")
	run = subprocess.run(['node', '-e', script + VIEWER, CHARTS_JS], capture_output=True, text=True, timeout=60,
	                     input=json.dumps({'result': result, 'csv': text}))
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout)


@node
def test_the_viewer_draws_the_years_and_the_means(compared, tmp_path):
	out = _viewer(*_published(tmp_path, CALL))
	spec, = out['specs']
	assert 'vconcat' not in spec and spec['width'] == 'container'  # a single chart, that Vega-Lite fits in its card
	means, years = spec['layer'][:2]
	assert [round(m['mean'], 4) for m in means['data']['values']] == [0.445, 0.375]
	assert [(y['year'], y['value']) for y in years['data']['values']] == [(y, v) for y, v in VALUES.items() if v is not None]
	assert means['mark']['type'] == 'rule' and years['mark']['type'] == 'point'
	assert [(m['from'], m['to']) for m in means['data']['values']] == [(2016.6, 2020.4), (2020.6, 2024.4)]
	assert 'SD between years (ref.)' in out['tables'][0]


@node
def test_the_viewer_without_the_call_draws_the_means_and_their_deviation(compared, tmp_path):
	result, text = _published(tmp_path, CALL, 'a', alone=True)
	result = {k: v for k, v in result.items() if k != 'yearly'}
	spec, = _viewer(result, text)['specs']
	sd, mean = spec['layer']
	assert sd['mark']['type'] == 'rule' and mean['mark']['type'] == 'point'
	low = sd['data']['values'][0] if 'data' in sd else spec['data']['values'][0]
	assert low['low'] == pytest.approx(0.445 - statistics.stdev([0.42, 0.47, 0.44, 0.45]), abs=1e-3)
	assert 'standard deviation between years' in ' '.join(spec['title']['text'])


@node
def test_the_charts_one_over_another_leave_room_for_their_axis(compared, tmp_path):
	"""Vega-Lite gives the plots of a vconcat the whole width of the card, and their y axis ran past its right edge."""
	out = _viewer(*_published(tmp_path, dict(CALL, step='monthly', season=None), 'm'))
	assert len(out['specs'][0]['vconcat']) == 2 and out['specs'][0]['room'] == 160  # 60 + 1000 - 900
	width, other = out['patched']['signals'][1:]
	assert out['patched']['signals'][0] == {'name': 'axisRoom', 'value': 60} and other == {'name': 'other', 'value': 1}
	assert width['init'].count('(containerSize()[0] - axisRoom)') == 2
	assert [o['events'] for o in width['on']] == ['window:resize', {'signal': 'axisRoom'}]  # and with the window


@node
def test_the_bars_of_the_annual_anomalies_are_80_percent_of_their_year(tmp_path):
	head = 'region,date,value,mean,std,n,z,p_value,in_reference\n'
	text = head + ''.join(f'park,{y}-06-01,0.4,0.4,0.02,4,{z},0.2,1\n' for y, z in ((2017, -1), (2018, 1.3), (2020, -3.7)))
	result = {'id': 'a', 'chart': 'anomalies', 'csv': 'a.csv', 'step': 'annual', 'threshold': 1.5, 'title': 'x'}
	spec = json.loads(json.dumps(_viewer(result, text)['specs'][0]))
	bars = [x for x in spec['layer'] if (x['mark'] if isinstance(x['mark'], str) else x['mark']['type']) == 'bar'][0]
	x = bars.get('encoding', {}).get('x') or spec['encoding']['x']
	assert x['field'] == 'year' and x['type'] == 'ordinal'  # years on the axis, not months
	assert x['scale']['domain'] == ['2017', '2018', '2019', '2020'] and x['scale']['paddingInner'] == 0.2  # 2019: a gap
	monthly = _viewer(dict(result, step='monthly'), text)['specs'][0]
	bars = [b for b in monthly['layer'] if (b['mark'] if isinstance(b['mark'], str) else b['mark']['type']) == 'bar'][0]
	assert (bars.get('encoding', {}).get('x') or monthly['encoding']['x'])['type'] == 'temporal'


@node
def test_the_table_of_the_recovery_shows_its_main_columns(tmp_path):
	columns = services.RECOVERY_COLUMNS
	text = ','.join(columns) + '\n' + ','.join('affected' if c == 'series' else 'park' if c == 'region' else '1'
	                                           for c in columns) + '\n'
	out = _viewer({'id': 'a', 'chart': 'table', 'csv': 'a.csv', 'title': 'x'}, text)
	main, every, again = out['tables']
	assert len(columns) > 25 and len(main) == 10 and len(every) == len(columns) and again == main
	assert out['button'] == 'Show all the columns'
	assert main[:2] == ['Series', 'Region'] and any('DIT' in h for h in main) and any('RET' in h for h in main)
	other = _viewer({'id': 'a', 'chart': 'table', 'csv': 'a.csv', 'title': 'x'}, 'region,mean,ha\npark,1,2\n')
	assert len(other['tables']) == 1  # any other table, whole and without the button


# the Earth Engine app ----------------------------------------------------------------------------------------------

STEPS = r"""
var out = {}, csv = [], answers = [];
var realEe = global.ee;
global.ee = new Proxy({}, {get: function (t, p) {
	if (p !== 'Feature') return realEe[p];
	return function (g, props) {
		if (props && (props.std_reference !== undefined || props.n_other !== undefined)) csv.push(props);
		return realEe.Feature(g, props);
	};
}});
function serve(lists) {
	answers = lists.map(function (rows) { return rows.map(function (r) { return {properties: r}; }); });
	answer = {get features() { return answers.shift(); }};
}
function drawn() {
	return find(results, 'Chart', function (c) { return c.opts.type === 'LineChart'; }).map(function (c) {
		return {cols: c.opts.table.cols.map(function (x) { return x.label; }), series: c.opts.options.series,
			title: c.opts.options.title,
			rows: c.opts.table.rows.map(function (r) { return r.c.map(function (x) { return x.v; }); })};
	});
}
answer = {info: {area: 8e7, centroid: [-3.56, 36.9], total: 8e7, boundsArea: 9e7}, n: 1};
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
textbox(function (w) { return w.opts.value === '2025-01-01'; }).opts.onChange('2018-01-01');
textbox(function (w) { return w.opts.value === '2025-12-31'; }).opts.onChange('2021-12-31');
selectWith('daily').opts.onChange('annual');
check('Compare with another period').opts.onChange(true);
textbox(function (w) { return w.opts.value === '2020-01-01'; }).opts.onChange('2022-01-01');
textbox(function (w) { return w.opts.value === '2020-12-31'; }).opts.onChange('2024-12-31');
serve(input.compared);
button('Compute the time series').opts.onClick();
out.compared = drawn();
out.said = texts(results);
find(results, 'Button', function (w) { return w.opts.label === 'Download CSV'; })[0].opts.onClick();
out.csv = csv;
// the recovery, with the step annual and then with the monthly one, whatever that of the time series
check('Compare with another period').opts.onChange(false);
textbox(function (w) { return w.opts.value === '2021-12-31'; }).opts.onChange('2024-12-31');
var row = find(controls, 'Panel', function (w) {
	return w.children[0] && w.children[0].kind === 'Label' && w.children[0].opts.value === 'Date of the event (YYYY-MM-DD)';
})[0];
row.children[1].opts.onChange('2022-01-01');
out.recovery = {};
[['annual', input.years], ['monthly', input.months]].forEach(function (c) {
	find(controls, 'Select', function (w) {
		return w.opts.items.length === 3 && w.opts.items.some(function (i) { return i.value === '16-day'; }) &&
			w.opts.items.every(function (i) { return i.value !== 'daily'; });
	}).forEach(function (w) { w.opts.onChange(c[0]); });
	serve([c[1]]);
	button('Compute the recovery').opts.onClick();
	out.recovery[c[0]] = drawn()[0] || texts(results);
});
process.stdout.write(JSON.stringify(out));
"""


@node
def test_the_app_computes_the_deviation_as_the_package():
	from test_gee_recovery import CORE
	script = CORE[:CORE.index('function nan(xs)')] + \
		'process.stdout.write(JSON.stringify(mo.profile(input.reference, input.other)));'
	rows = _rows() + [r for r in _rows('b', 0.1) if r['year'] < 2022]
	data = {k: [r for r in rows if r['period'] == k] for k in ('reference', 'other')}
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	expected = _profile(rows)
	assert [sorted(r) for r in got] == [sorted(r) for r in expected]
	for a, b in zip(got, expected):
		for k, v in b.items():
			assert a[k] == (pytest.approx(v, rel=1e-12) if isinstance(v, float) else v), k


@node
def test_the_app_draws_the_years_of_an_annual_comparison():
	from test_themes import PANEL, _build
	first, second = ([{'region': 'Map view', 'date': f'{y}-01-01', 'value': v, 'n_pixels': 4, 'n_images': 30}
	                  for y, v in years] for years in (((2018, 0.42), (2019, 0.47), (2020, 0.44), (2021, 0.45)),
	                                                   ((2022, 0.36), (2023, 0.38), (2024, 0.40))))
	years = [dict(r, region='affected') for r in first + second]
	months = [dict(r, date=f'{r["date"][:5]}{m:02d}-01', value=r['value'] + 0.05 * (m in (5, 6))) for r in years
	          for m in range(1, 13)]
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': {},
	        'compared': [first, second],
	        'years': years, 'months': months}
	script = PANEL[:PANEL.index('var out = {};')] + STEPS
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr[-2000:]
	out = json.loads(run.stdout)
	chart, = out['compared']
	assert chart['cols'] == ['Year', '2018-2021', '2022-2024', '2018-2021, mean', '2022-2024, mean']
	assert [r[:3] for r in chart['rows']] == [[str(r['date'][:4]), r['value'], None] for r in first] + \
		[[str(r['date'][:4]), None, r['value']] for r in second]
	assert [r[3:] for r in chart['rows']] == [[pytest.approx(0.445), None]] * 4 + [[None, pytest.approx(0.38)]] * 3
	assert [chart['series'][k]['lineWidth'] > 0 for k in '0123'] == [False, False, True, True]  # points, then lines
	row, = out['csv']
	assert row['std_reference'] == pytest.approx(statistics.stdev([0.42, 0.47, 0.44, 0.45]))
	assert row['std_other'] == pytest.approx(statistics.stdev([0.36, 0.38, 0.40]))
	# one line of the affected area with the step annual, three with the monthly one
	assert out['recovery']['annual']['cols'] == ['Date', 'affected', 'reference (median − MAD)', 'reference (median + MAD)']
	assert [r[1] for r in out['recovery']['annual']['rows']] == [r['value'] for r in years]
	assert out['recovery']['monthly']['cols'][1:4] == ['affected', 'affected, without seasonality',
	                                                   'affected, trend (STL)']


# what the independent review of the change found -------------------------------------------------------------------

def _answer(monkeypatch, tmp_path, regions):
	"""The answer of compare_series of the MCP server over REGIONS regions, without Earth Engine, and its log."""
	def series(spec, _, step='monthly', metric='mean', stat='mean', scale=None, progress=None, steps=None, **kw):
		return [{'region': f'park {i:02d}', 'date': s[0], 'value': VALUES[int(str(s[0])[:4])], 'n_pixels': 5, 'n_images': 9,
		         'coverage': 1.0} for i in range(regions) for s in steps], scale or 60.0
	monkeypatch.setattr(services.timeseries, 'series', series)
	monkeypatch.setattr(mcp_server, 'OUTPUT', str(tmp_path / 'mcp'))
	monkeypatch.setattr(mcp_server, '_ready', lambda: None)
	return json.loads(mcp_server.compare_series(**CALL)[0])


def test_the_mcp_server_gives_whole_regions_and_keeps_the_years_in_its_log(compared, monkeypatch, tmp_path):
	few = _answer(monkeypatch, tmp_path, 1)
	assert len(few['rows']) == 8 and 'note' not in few
	# the report of its file, whose years are only in the log
	spec = {'title': 'x', 'summary': 'y', 'region': {'name': 'z'}, 'results': [{'file': few['csv']}]}
	folder = tmp_path / 'report'
	folder.mkdir()
	rep = publish.build(spec, 'report', str(tmp_path), [str(tmp_path / 'mcp')],
	                    publish.calls_log(str(tmp_path / 'mcp')), str(folder))
	assert len(rep['results'][0]['yearly']) == 8
	many = _answer(monkeypatch, tmp_path, 60)  # 480 values
	found = {}
	for r in many['rows']:
		found[r['region']] = found.get(r['region'], 0) + 1
	assert set(found.values()) == {8} and len(found) == mcp_server.MAX_ROWS_SHOWN // 8
	assert f'the first {len(found)} of 60 regions' in many['note'] and len(many['comparison']) == 60


@node
def test_the_viewer_never_draws_a_part_of_the_years(compared, tmp_path):
	result, text = _published(tmp_path, CALL)
	spec, = _viewer(dict(result, yearly=[y for y in result['yearly'] if y['year'] != 2024]), text)['specs']
	assert 'standard deviation' in ' '.join(spec['title']['text'])  # the means and their deviation instead


def test_the_features_of_the_same_name_are_not_years_of_each_other(monkeypatch, compared):
	def series(spec, regions, *a, steps=None, scale=None, **kw):
		return [{'region': 'plot', 'date': s[0], 'value': v, 'n_pixels': 5, 'n_images': 9, 'coverage': 1.0}
		        for v in (0.2, 0.6) for s in steps], 60.0
	monkeypatch.setattr(services.timeseries, 'series', series)
	profile = services.compare_series(**CALL)['profile']
	assert [(r['region'], r['reference'], r['n_reference']) for r in profile] == [
		('plot', pytest.approx(0.2), 4), ('plot (2)', pytest.approx(0.6), 4)]
	assert all(r['std_reference'] == pytest.approx(0) for r in profile)


def test_the_long_names_fit_in_the_charts(figures):
	from matplotlib.backends.backend_agg import FigureCanvasAgg
	a, c, d, event = _recovery('annual')
	names = ('Zona quemada del incendio de Lanjarón, ladera sur, pinar de repoblación, parcela ' + x * 12 for x in 'ab')
	charts.recovery_png(a, d, event, names=tuple(names), control=c, annual=True)
	fig = figures[-1]
	box = fig.legends[0].get_window_extent(FigureCanvasAgg(fig).get_renderer())
	assert box.x0 >= 0 and box.x1 <= fig.bbox.width
	rows = [r for i in range(10) for r in _rows('Rodal de encinar del Parque Nacional de Sierra Nevada, vertiente sur, ' * 2 + str(i))]
	charts.comparison_png(_profile(rows), {0: 'year'}, rows=rows)
	fig = figures[-1]
	renderer = FigureCanvasAgg(fig).get_renderer()
	fig.canvas.draw()
	top = [ax._left_title.get_window_extent(renderer) for ax in fig.axes[:3]]
	assert top[0].x1 < top[1].x0 and top[1].x1 < top[2].x0
	assert fig.axes[0].get_title(loc='left').endswith('0')  # what tells them apart


def test_the_year_in_both_periods_has_its_two_points_in_sight(figures):
	rows = [r for r in _rows() if r['value'] is not None] + [dict(_rows()[3], period='other')]
	charts.comparison_png(_profile(rows), {0: 'year'}, rows=rows)
	xs = [list(line.get_xdata()) for line in figures[-1].axes[0].lines if line.get_linestyle() == 'None']
	assert xs[0][-1] == pytest.approx(2019.88) and pytest.approx(2020.12) in xs[1] and xs[0][0] == 2017
