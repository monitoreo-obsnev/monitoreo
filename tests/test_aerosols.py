"""The aerosols of MODIS (ARSL, MCD19A2) and what came with them, without Earth Engine: the months with two productions of
a granule, the tiles of the poles, the warning of the dust taken for cloud, and the hollow points of the steps with few
data, in the package and in the core of the Earth Engine app (gee/core.js, in Node)."""

import datetime as dt
import json
import os
import shutil
import subprocess

import pytest

from monitoreo import anomalies, catalog, charts, control, coverage, publish, recipe, sensors, services, timeseries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEE = os.path.join(ROOT, 'gee')
ARSL = {'index': 'ARSL', 'sensor': 'Modis', 'collection': None}
BY_ID = {'collection': sensors.AEROSOLS_COL, 'band': 'Optical_Depth_055'}
node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')
PERIODS = [('2001-01-01', '2003-01-01'), ('2003-04-10', '2003-06-01'), ('2022-03-15', '2022-03-16'),
           ('2022-06-30', '2022-07-02'), ('2021-12-31', '2022-07-01'), ('2000-02-24', '2026-12-23'),
           ('2003-12-31', '2004-03-01'), ('2023-09-01', '2023-09-02'), ('2023-08-31', '2023-09-01')]


def _core(code, data):
	"""What CODE (JavaScript, with mo, the core of the app, and input) prints as JSON."""
	script = """
	var fs = require('fs'), vm = require('vm'), path = require('path');
	global.ee = {};
	['catalog.js', 'core.js'].forEach(function (f) {
		vm.runInThisContext(fs.readFileSync(path.join(%r, f), 'utf8'), {filename: f});
	});
	var mo = global.MonitorEO, input = JSON.parse(fs.readFileSync(0, 'utf8'));
	console.log(JSON.stringify(%s));""" % (GEE, code)
	run = subprocess.run(['node', '-e', script], input=json.dumps(data), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout)


@pytest.mark.parametrize('start, end', PERIODS)
def test_the_spans_cover_the_period_once_and_in_order(start, end):
	spans = sensors.duplicated_spans(start, end)
	assert spans[0][0] == start and spans[-1][1] == end
	assert all(a < b for a, b, _ in spans) and all(x[1] == y[0] for x, y in zip(spans, spans[1:]))
	months = {(dt.date(y, m, 1)).isoformat()[:7] for first, last in sensors.DUPLICATED for y in range(2000, 2027)
	          for m in range(1, 13) if first <= f'{y}-{m:02d}' <= last}
	day = dt.date.fromisoformat(start)
	while day.isoformat() < end:  # each day in one span: that of its month
		found = [twice for a, b, twice in spans if a <= day.isoformat() < b]
		assert found == [day.isoformat()[:7] in months], day
		day += dt.timedelta(days=1)


def test_the_months_seen_with_two_productions():
	twice = lambda d: sensors.duplicated_spans(d, (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat())[0][2]
	for month in ('2003-05', '2003-12', '2008-01', '2008-04', '2022-01', '2022-06', '2023-08'):  # those of h17v05
		assert twice(f'{month}-15'), month
	for month in ('2003-03', '2004-01', '2008-05', '2021-12', '2022-07', '2023-07', '2023-09'):
		assert not twice(f'{month}-15'), month


@node
def test_the_app_has_the_same_spans():
	assert _core('input.map(function (p) { return mo.duplicatedSpans(p[0], p[1]); })', PERIODS) == \
		[[list(s) for s in sensors.duplicated_spans(*p)] for p in PERIODS]


def _rows(steps):
	return [{'region': g, 'date': d, 'value': v, 'n_pixels': p, 'n_images': n, 'coverage': c} for g, d, v, p, n, c in steps]


DUST = [_rows([('A', '2022-03-14', 0.1, 9, 3, 0.9), ('A', '2022-03-15', None, 0, 3, 0), ('A', '2022-03-16', 0.4, 2, 4, 0.2)]),
        _rows([('A', '2022-03-14', 0.1, 9, 3, 0.9), ('A', '2022-03-15', None, 0, 0, None)]),  # no images: not this
        _rows([(g, f'2022-03-{d}', None, 0, 3, 0) for g in 'AB' for d in range(10, 20)]),
        _rows([('A', '2022-03-14', 0.1, 9, 3, 0.5)]), [],
        _rows([('A', f'2021-{m:02d}-01', 0.1, 9, 90, 0.08 + m / 300) for m in range(1, 13)]),  # a coast: the sea
        _rows([('A', '2022-03-17', 0.35, 9, 3, 0.03)])]


def test_the_warning_of_the_dust():
	text = timeseries.dust_warning(DUST[0], ARSL)
	assert text.startswith('2 of the 3 steps with images') and '(2022-03-15, 2022-03-16)' in text
	assert 'NASA/GSFC/MERRA/aer/2, band DUEXTTAU' in text and timeseries.dust_warning(DUST[0], BY_ID) == text
	assert timeseries.dust_warning(DUST[1], ARSL) is None and timeseries.dust_warning(DUST[3], ARSL) is None
	assert timeseries.dust_warning(DUST[2], ARSL).startswith('10 of the 10 steps')  # each date once
	assert timeseries.dust_warning(DUST[5], ARSL) is None  # every step alike: the sea, not the dust
	assert timeseries.dust_warning(DUST[6], ARSL).startswith('1 of the 1 steps')
	assert timeseries.dust_warning(DUST[0], dict(BY_ID, band='Column_WV')) is None  # the water vapour
	assert timeseries.dust_warning(DUST[0], {'index': 'NDVI', 'sensor': 'Modis'}) is None  # only of the aerosols


@node
def test_the_app_gives_the_same_warning_and_hollow_points():
	entry, ndvi = catalog.find('ARSL', 'Modis'), catalog.find('NDVI', 'Modis')
	got = _core("""{aerosols: input.rows.map(function (r) { return mo.dustWarning(r, mo.byRef(input.ref)); }),
		other: mo.dustWarning(input.rows[0], mo.byRef(input.ndvi)),
		vapour: ['Column_WV', 'Optical_Depth_047'].map(function (b) {
			return Boolean(mo.dustWarning(input.rows[0], {custom: true, col: input.col, band: b})); }),
		hollow: input.rows.map(function (r) { return r.map(mo.hollow); }),
		signs: [input.ref, input.ndvi].map(function (r) { return mo.signs(mo.byRef(r)); })}""",
	            {'rows': DUST, 'col': sensors.AEROSOLS_COL, 'ref': entry['ref'], 'ndvi': ndvi['ref']})
	assert got['aerosols'] == [timeseries.dust_warning(r, ARSL) for r in DUST] and got['other'] is None
	assert got['vapour'] == [False, True]
	assert got['hollow'] == [[timeseries.hollow(x) for x in r] for r in DUST]
	spec = lambda v: services.make_spec(v, 'Modis', '2020-01-01', '2020-12-31')
	from monitoreo import trends
	assert got['signs'] == [list(trends.signs(services.diverging(spec(v)))) for v in ('ARSL', 'NDVI')]


def test_a_point_is_hollow_under_half_of_the_region():
	assert timeseries.hollow({'value': 1, 'coverage': 0.49}) and not timeseries.hollow({'value': 1, 'coverage': 0.5})
	assert not timeseries.hollow({'value': None, 'coverage': 0.1}) and not timeseries.hollow({'value': 1})
	assert not timeseries.hollow({'value': 1, 'coverage': None})


def test_the_difference_with_the_control_has_the_coverage_of_the_area_with_fewer_data():
	a, c = control.NAMES[:2]
	row, = control.difference_rows([{'region': a, 'date': 'd', 'value': 3, 'coverage': 0.9},
	                                {'region': c, 'date': 'd', 'value': 1, 'coverage': 0.4}])
	assert row['coverage'] == 0.4 and timeseries.hollow(row)


def _series(monkeypatch, rows):
	monkeypatch.setattr(timeseries, 'series', lambda *a, **kw: (rows, 1000))
	monkeypatch.setattr(services.areas, 'region', lambda r: None)


def test_the_series_draws_hollow_the_steps_with_few_data(monkeypatch, tmp_path):
	pytest.importorskip('matplotlib')
	from matplotlib.figure import Figure
	figures = []
	monkeypatch.setattr(charts, '_png', lambda fig, path: figures.append(fig))
	assert isinstance(Figure(), Figure)
	rows = _rows([('A', '2022-01-01', 0.1, 9, 3, 0.9), ('A', '2022-02-01', 0.2, 2, 3, 0.2), ('A', '2022-03-01', None, 0, 3, 0)])
	for r, covered in ((rows, True), ([dict(x, coverage=0.9) for x in rows], False)):
		charts.time_series_png(r, str(tmp_path / 'a.png'), 'title', 'ARSL')
		ax, = figures[-1].axes
		legend = [t.get_text() for t in (ax.get_legend().get_texts() if ax.get_legend() else [])]
		assert (charts.HOLLOW_LABEL in legend) is covered and ax.get_ylabel() == 'ARSL'
	z = [dict(r, z=1.0 if r['value'] else None) for r in rows]
	charts.anomalies_png(z, 1.5, None, 't', colours=['111111', '222222'])
	bars = figures[-1].axes[0].patches
	assert [b.get_facecolor()[:3] == (1, 1, 1) for b in bars] == [False, True]
	assert all(b.get_edgecolor()[:3] == pytest.approx((0x22 / 255,) * 3) for b in bars)


def test_the_answer_and_the_csv_have_the_coverage(monkeypatch, tmp_path):
	rows = DUST[0]
	_series(monkeypatch, rows)
	path = str(tmp_path / 's.csv')
	out = services.time_series({'wdpa_id': 1}, 'ARSL', 'Modis', '2022-03-14', '2022-03-16', step='daily', csv=path)
	assert out['ylabel'] == 'ARSL' and [r['coverage'] for r in out['rows']] == [0.9, 0, 0.2]
	with open(path, encoding='utf-8') as f:
		head, *lines = f.read().splitlines()
	assert head.split(',')[:6] == timeseries.COLUMNS + ['coverage'] and lines[2].split(',')[5] == '0.2'


def test_the_anomalies_have_the_colours_of_their_variable(monkeypatch):
	rows = [{'region': 'A', 'date': f'{y}-01-01', 'value': 0.1 + (y % 3) / 10, 'n_pixels': 1, 'n_images': 1,
	         'coverage': 0.3} for y in range(2001, 2013)]
	_series(monkeypatch, rows)
	got = {v: services.anomalies({'wdpa_id': 1}, v, 'Modis', '2001-01-01', '2012-12-31', step='annual')
	       for v in ('ARSL', 'NDVI', 'LST')}
	assert len({tuple(r['colours']) for r in got.values()}) == 3
	assert got['NDVI']['colours'] == ['8c510a', '01665e'] and all(r['coverage'] == 0.3 for r in got['ARSL']['rows'])
	assert anomalies.of_series(rows, 'annual', *anomalies.check('annual', '2001-01-01', '2012-12-31')[1:])['rows'][0][
		'coverage'] == 0.3


def test_the_dates_of_a_yaml_file_may_have_no_quotes(tmp_path):
	"""The example of the docstring of monitoreo.publish writes them so."""
	assert 'start: 2001-01-01, end: 2024-12-31' in publish.__doc__
	example = publish.__doc__[publish.__doc__.index('    id: 2026-10-sierra-nevada'):]
	lines = example.splitlines()
	end = next(i for i, line in enumerate(lines) if line and not line.startswith('    '))
	path = tmp_path / 'report.yaml'
	path.write_text('\n'.join(line[4:] for line in lines[:end]), encoding='utf-8')
	(spec, folder), = publish.read_specs(str(path))
	assert json.loads(json.dumps(spec)) == spec and spec['published'] == '2026-10-29'
	args = next(r['args'] for r in spec['results'] if 'args' in r)
	assert (args['start'], args['end']) == ('2001-01-01', '2024-12-31') and folder == str(tmp_path)
	assert recipe.dates_as_text({'a': [dt.date(2020, 1, 2), 3, None, {'b': 'x'}]}) == {'a': ['2020-01-02', 3, None, {'b': 'x'}]}


def test_the_names_of_the_catalog_have_no_outer_spaces_nor_final_stop():
	for e in catalog.variables():
		for field in ('vname', 'name', 'index', 'sensor'):
			text = e.get(field)
			assert not isinstance(text, str) or (text == text.strip() and not text.endswith('.')), (e['ref'], field, text)


def test_the_dust_warning_has_its_category():
	with coverage.collect() as notes, pytest.warns(coverage.DustWarning):
		coverage._warn(timeseries.dust_warning(DUST[0], ARSL), coverage.DustWarning)
	assert len(notes.warnings) == 1
