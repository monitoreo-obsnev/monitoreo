"""The names of the seasons that cross the new year (daily check of 2026-12-31): the snow from October 2022 to June 2023 is
«2022-23» in the charts, tables, warnings and key lines of every tool, not «2022» nor «2022-10-01», and the CSV keep the
date. With them, the other findings of that check: the answers of the MCP tools with their result as text in
monitoreo.publish, the coverage that contradicted its threshold by rounding, and the n_pixels that is not an area. Offline.
"""

import csv
import json
import os
import re
import shutil
import subprocess

import pytest

from monitoreo import animation, assistant, charts, composite, coverage, publish, readme, report, report_es, services, steps, warnings_es

from test_annual_charts import _viewer, figures  # noqa: F401 (the fixture)

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
SNOW = ['10-01', '06-30']
CALL = {'region': {'bbox': [0.9, 42.5, 1.1, 42.6]}, 'variable': 'SCF', 'sensor': 'Modis', 'step': 'annual', 'season': SNOW,
        'scale': 500}
VALUES = {2000: 50.0, 2001: 41.0, 2002: 56.0, 2003: 61.0, 2004: 44.0, 2005: 47.0, 2006: 30.0, 2007: 45.0, 2008: 63.0, 2009: 58.0,
          2010: 49.0, 2011: 20.0}
node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')


@pytest.fixture
def snow(monkeypatch):
	"""The services without Earth Engine: VALUES, a value per season."""
	def series(spec, regions, step='monthly', metric='mean', stat='mean', scale=None, progress=None, steps=None, **kw):
		starts = [str(s[0])[:10] for s in steps] if steps else [f'{y}-10-01' for y in VALUES]
		return [{'region': 'park', 'date': d, 'value': VALUES[int(d[:4])], 'n_pixels': 756, 'n_images': 273, 'coverage': 1.0}
		        for d in starts], scale or 500.0
	monkeypatch.setattr(services.areas, 'region', lambda region: 'regions')
	monkeypatch.setattr(services.timeseries, 'series', series)


def _ticks(ax):
	ax.figure.canvas.draw()
	return [t.get_text() for t in ax.get_xticklabels() if t.get_text()]


# the names ----------------------------------------------------------------------------------------------------------

NAMES = [('2022-10-01', 'annual', SNOW, '2022-23'), ('1999-10-01', 'annual', SNOW, '1999-00'), ('2009-10-01', 'annual', SNOW, '2009-10'),
         ('2000-01-01', 'annual', SNOW, '1999-00'),  # a season that the period cuts: the name of the whole one
         ('2022-10-01', 'annual', None, '2022'), ('2022-06-01', 'annual', ['06-01', '09-30'], '2022'),
         ('2022-10-01', 'monthly', SNOW, '2022-10'), ('2022-10-16', '16-day', SNOW, '2022-10-16')]
PERIODS = [(['2000-10-01', '2025-06-30'], SNOW, '2000-01 to 2024-25'), (['2022-10-01', '2023-06-30'], SNOW, '2022-23'),
           (['2001-01-01', '2020-12-31'], None, '2001-2020'), (['2023-01-01', '2023-12-31'], None, '2023')]
SHARES = [(0.64, 0.8, '64%'), (0.797, 0.8, '79.7%'), (0.7996, 0.8, '79.9%'), (0.794, 0.8, '79%'), (0.0, 0.8, '0%'), (0.949, 0.95, '94.9%')]


def test_the_names_of_the_steps():
	assert [composite.step_name(*x[:3]) for x in NAMES] == [x[3] for x in NAMES]
	assert [composite.years_name(*x[:2]) for x in PERIODS] == [x[2] for x in PERIODS]
	assert [coverage.step_label(d, None, step, season) for d, step, season, _ in NAMES] == [x[3] for x in NAMES]
	assert animation.label('annual', '2021-10-01', '2022-06-01', SNOW) == '2021-22'


@node
def test_the_apps_have_the_same_names():
	from test_animation import APP
	script = APP[:APP.index('process.stdout.write')] + """
process.stdout.write(JSON.stringify({names: input.names.map(function (x) { return mo.stepName(x[0], x[1], x[2]); }),
	periods: input.periods.map(function (x) { return mo.yearsName(x[0], x[1]); }),
	shares: input.shares.map(function (x) { return mo.shareText(x[0], x[1]); }),
	frame: mo.frameLabel('annual', '2021-10-01', '2022-06-01', 'es', ['10-01', '05-31'])}));"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps({'names': NAMES, 'periods': PERIODS, 'shares': SHARES}),
	                     capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr[-2000:]
	out = json.loads(run.stdout)
	assert out == {'names': [x[3] for x in NAMES], 'periods': [x[2] for x in PERIODS], 'shares': [x[2] for x in SHARES],
	               'frame': '2021-22'}


# the charts and the CSV ---------------------------------------------------------------------------------------------

def test_the_series_of_a_snow_season(snow, figures, tmp_path):  # noqa: F811
	path = str(tmp_path / 's.csv')
	res = services.time_series(**CALL, start='2000-10-01', end='2012-06-30', csv=path, chart=str(tmp_path / 's.png'))
	assert _ticks(figures[-1].axes[0]) == [composite.year_name(y, SNOW) for y in VALUES]
	with open(path, encoding='utf-8') as f:
		assert [r['date'] for r in csv.DictReader(f)] == [f'{y}-10-01' for y in VALUES]  # the date, for any program
	columns, rows = report.item_table('time_series', res, dict(CALL))
	assert columns[0] == 'Season' and rows[0][0] == '2000-01'
	assert report_es.table((columns, rows))[0][0] == 'Temporada'
	assert '«' not in open(res['readme'], encoding='utf-8').read()
	inside = services.time_series(**{**CALL, 'season': ['06-01', '09-30']}, start='2000-01-01', end='2011-12-31')
	assert report.item_table('time_series', inside, {})[1][0][0].startswith('2000-')
	assert report.item_table('time_series', inside, {})[0][0] == 'Date'


def test_the_anomalies_of_a_snow_season(snow, figures, tmp_path):  # noqa: F811
	res = services.anomalies(**CALL, start='2000-10-01', end='2012-06-30', chart=str(tmp_path / 'a.png'))
	assert '2011-12' in _ticks(figures[-1].axes[-1]) or '2010-11' in _ticks(figures[-1].axes[-1])
	caption, columns, rows = report.episodes_table(res, dict(CALL))
	assert rows[0][columns.index('Start')] == rows[0][columns.index('End')] == '2011-12'
	assert res['episodes'][-1]['start'] == '2011-10-01'  # the result keeps the date
	told = assistant.told_values('anomalies', res, 6000)
	assert '["2011-12",20' in told and '"start":"2011-12"' in told
	shown = assistant.episode_steps(res, dict(CALL))
	assert any(s['label'].startswith('Episode 2011-12 (z ') for s in shown)


def test_the_trends_of_snow_seasons(snow, figures, tmp_path):  # noqa: F811
	res = services.trend_table(**CALL, start='2000-10-01', end='2012-06-30', chart=str(tmp_path / 't.png'))
	assert all(re.fullmatch(r'\d{4}-\d\d', x) for x in _ticks(figures[-1].axes[0]))
	assert res['rows'][0]['first_year'] == 2000
	item = {'tool': 'trend_table', 'args': dict(CALL), 'result': res}
	assert '(2000-01 to 2011-12, 12 seasons)' in assistant.key_figures(item)
	assert '(2000-01 a 2011-12, 12 temporadas)' in assistant.key_figures(item, 'es')


def test_the_comparison_of_snow_seasons(snow, figures, tmp_path):  # noqa: F811
	args = dict(CALL, start='2000-10-01', end='2010-06-30', other_start='2010-10-01', other_end='2012-06-30')
	res = services.compare_series(**args, chart=str(tmp_path / 'c.png'))
	assert list(res['names']) == ['2000-01 to 2009-10', '2010-11 to 2011-12']
	assert all(re.fullmatch(r'\d{4}-\d\d', x) for x in _ticks(figures[-1].axes[0]))
	text = assistant.key_figures({'tool': 'compare_series', 'args': args, 'result': res}, 'es')
	assert '(2000-01 a 2009-10, 10 temporadas' in text and '2010-11 49,0, 2011-12 20,0' in text


def test_the_charts_without_such_a_season_are_as_before(figures):  # noqa: F811
	rows = [{'region': 'a', 'date': f'{y}-01-01', 'value': v} for y, v in VALUES.items()]
	charts.time_series_png(rows, bars=True)
	assert _ticks(figures[-1].axes[0]) == [str(y) for y in VALUES]


def test_the_list_of_maps_of_a_series():
	args = dict(CALL, start='2020-10-01', end='2023-06-30')
	found = steps.map_steps('time_series', args)
	labels = [s['label'] for s in (found['steps'] if isinstance(found, dict) else found)]
	assert {'2020-21', '2021-22', '2022-23'} <= set(labels)


# the viewer of results and the app of Earth Engine --------------------------------------------------------------------

RESULT = {'id': 'r1', 'title': 't', 'step': 'annual', 'unit': '%', 'call': {'tool': 'time_series', 'args': CALL}}
SERIES = 'region,date,value,n_images,n_pixels\n' + ''.join(f'park,{y}-10-01,{v},200,756\n' for y, v in VALUES.items())


@node
@pytest.mark.parametrize('bars', [False, True])
def test_the_viewer_names_the_seasons(bars):
	out = _viewer({**RESULT, 'chart': 'series', 'bars': bars}, SERIES)
	spec = json.dumps(out['specs'][0])
	assert '"2011-12"' in spec and 'Season' in spec
	assert out['tables'][0][:2] == ['Region', 'Season']
	if not bars:
		axis = out['specs'][0]['layer'][0]['encoding']['x']['axis']
		assert len(axis['values']) == len(VALUES) and 'utcyear(datum.value)' in axis['labelExpr']


@node
def test_the_viewer_names_the_seasons_of_the_others():
	anomalies = 'region,date,value,z\n' + ''.join(f'park,{y}-10-01,{v},{(v - 47) / 11}\n' for y, v in VALUES.items())
	out = _viewer({**RESULT, 'chart': 'anomalies', 'threshold': 1.5}, anomalies)
	x = out['specs'][0]['layer'][0]['encoding']['x']
	assert x['scale']['domain'][0] == '2000-01' and x['scale']['domain'][-1] == '2011-12'
	plain = _viewer({**RESULT, 'chart': 'anomalies', 'threshold': 1.5, 'call': {'args': {**CALL, 'season': None}}}, anomalies)
	assert plain['specs'][0]['layer'][0]['encoding']['x']['scale']['domain'][0] == '2000'


@node
def test_the_axis_of_the_app_names_the_seasons():
	from pathlib import Path
	from test_single_date_chart import _function
	source = Path(GEE, 'ui.js').read_text(encoding='utf-8')
	dates = [f'{y}-10-01' for y in range(2000, 2025)]
	script = '\n'.join(_function(source, n) for n in ('dateCell', 'dateAxis', 'stepText', 'stepCell')) + """
var fs = require('fs'), vm = require('vm'), path = require('path');
global.ee = new Proxy({}, {get: function () { return function () { return {}; }; }});
['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(path.join(process.argv[1], f), 'utf8')); });
var mo = global.MonitorEO, MOST_SEASONS = 12, dates = %s;
function axis(season, annual) { return dateAxis(dates, dates.map(function () { return {c: [{}, {v: 1}]}; }), season, annual); }
process.stdout.write(JSON.stringify([axis(['10-01', '06-30']), axis(null), stepCell(dates[0], ['10-01', '06-30']), stepCell(dates[0], null), axis(null, true)]));
""" % json.dumps(dates)
	run = subprocess.run(['node', '-e', script, GEE], capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr[-2000:]
	named, plain, cell, bare, years = json.loads(run.stdout)
	assert [t['f'] for t in named['ticks']] == [composite.year_name(y, SNOW) for y in range(2000, 2025, 3)]
	assert [t['f'] for t in years['ticks']] == [str(y) for y in range(2000, 2025, 3)]
	assert [t['v'] for t in years['ticks']] == [t['v'] for t in named['ticks']]  # under its point
	assert plain == {} and cell == {'v': 'Date(2000, 9, 1, 12)', 'f': '2000-01'} and bare == {'v': 'Date(2000, 9, 1, 12)'}


# the coverage that is its threshold when rounded --------------------------------------------------------------------

def test_the_share_does_not_contradict_the_threshold():
	assert [coverage.share_text(*x[:2]) for x in SHARES] == [x[2] for x in SHARES]


def test_the_warning_of_the_coverage_in_spanish():
	text = ('1 of the 9 steps of NDVI of Sentinel-2 has data on less than 80% of the region (of what its best step sees): 2022-23 '
	        '(79.7%). Its value is that of the pixels seen, which may be the driest or the greenest ones, so it is left out '
	        '(min_coverage: another fraction, of all the pixels, or 0 to keep them all).')
	out = warnings_es.spanish(text)
	assert 'menos del 80 % de la región' in out and '2022-23 (79,7 %)' in out


def test_the_warning_is_that_of_the_package(monkeypatch):
	spec = services.make_spec('SCF', 'Modis', '2015-10-01', '2020-06-30', season=SNOW)
	bounds = [(f'{y}-10-01', f'{y + 1}-07-01') for y in range(2015, 2020)]
	rows = [{'region': 'park', 'date': a, 'value': 0.4, 'coverage': 0.797 if a.startswith('2017') else 1.0, 'n_images': 9} for a, _ in bounds]
	with pytest.warns(coverage.PartialCoverageWarning) as got:
		kept, partial = coverage.seen_in_part(spec, rows, bounds, 'annual', 0.8, 'mean')
	assert [p['label'] for p in partial] == ['2017-18']
	text = str(got[0].message)
	assert 'less than 80% of the region: 2017-18 (79.7%)' in text
	assert '2017-18 (79,7 %)' in warnings_es.spanish(text)


# the answers of the MCP tools ---------------------------------------------------------------------------------------

CALLED = {'call': {'tool': 'time_series', 'args': CALL}}


@pytest.mark.parametrize('text', [[{'csv': 'a.csv'}], ['{"csv": "a.csv"}'], '{"csv": "a.csv"}', [{'type': 'text', 'text': '{"csv": "a.csv"}'}]])
def test_an_answer_with_its_result_as_text(text):
	assert publish._answer_result({**CALLED, 'text': text}) == {'csv': 'a.csv'}


def test_an_answer_without_a_result_says_what_it_must_have():
	with pytest.raises(ValueError, match='answer of time_series has no result in its text, which must hold the JSON object'):
		publish._answer_result({**CALLED, 'text': ['The series is ready']})


# the pixels of the edge ---------------------------------------------------------------------------------------------

def test_the_readme_says_that_n_pixels_is_not_an_area(snow, tmp_path):
	assert 'count as whole ones' in readme.COLUMNS['n_pixels'] and 'area_by_class' in readme.COLUMNS['n_pixels']
	res = services.time_series(**CALL, start='2000-10-01', end='2012-06-30', csv=str(tmp_path / 's.csv'))
	with open(res['readme'], encoding='utf-8') as f:
		text = ' '.join(f.read().split())
	assert 'count as whole ones' in text and '2022-10-01 is the season 2022-23 of the charts' in text
