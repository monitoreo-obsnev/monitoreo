"""The charts over dates of the Earth Engine app (gee/ui.js, in Node) with a single date with a value: Google Charts, in
the version of Earth Engine, takes the axis from the dates with values and draws nothing when it has no width, so the app
gives the axis itself: its ends as texts and its label in milliseconds, as Earth Engine takes them."""

import datetime
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(not shutil.which('node'), reason='no Node')

UI = Path(__file__).resolve().parents[1] / 'gee' / 'ui.js'
FUNCTIONS = ('dateCell', 'dateAxis', 'stepText', 'stepCell', 'regionsOf', 'seriesColour', 'coloured', 'isMarked', 'hollowStyle', 'seriesChart', 'countChart')


def _function(source, name):
	start = source.index('\tfunction ' + name + '(')
	return source[start:source.index('\n\t}\n', start) + 4]


def _chart(call, rows, days=False):
	source = UI.read_text(encoding='utf-8')
	script = '\n'.join(_function(source, n) for n in FUNCTIONS) + """
var mo = {isDays: function () { return %s; }, hollow: function (r) { return r.value !== null && r.coverage < 0.5; },
	partial: function (r) { return r.value !== null && Boolean(r.partial); }},
	state = {}, SERIES_COLOURS = ['#3366cc', '#dc3912'];
function t(x) { return x; }
function axisTitle() { return ''; }
var ui = {Chart: function (table, type, options) { return {type: type, options: options, rows: table.rows.length, table: table}; }};
var rows = %s;
console.log(JSON.stringify(%s));""" % (json.dumps(days), json.dumps(rows), call)
	return json.loads(subprocess.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)


def _rows(values):
	return [{'region': 'A', 'date': d, 'value': v, 'observations': v, 'coverage': None if v is None else 0.9}
		for d, v in values]


SERIES = "seriesChart(rows, {}, 'x', 'mean', 'mean')"
ONE = {'viewWindow': {'min': 'Date(2026, 6, 16, 12)', 'max': 'Date(2026, 7, 17, 12)'},
	'ticks': [{'v': 1785585600000, 'f': '2026-08-01'}]}


@pytest.mark.parametrize('call, days, kind', [(SERIES, False, 'LineChart'), (SERIES, True, 'ColumnChart'),
	("countChart(rows, 'x')", False, 'ComboChart')])
def test_one_date_has_an_axis_around_it(call, days, kind):
	chart = _chart(call, _rows([('2026-08-01', 17.7)]), days)
	assert chart['type'] == kind and chart['options']['hAxis'] == ONE


def test_one_value_among_gaps_has_the_axis_of_the_period():
	chart = _chart(SERIES, _rows([('2026-01-01', None), ('2026-08-01', 17.7), ('2026-12-01', None)]))
	assert chart['options']['hAxis'] == {
		'viewWindow': {'min': 'Date(2025, 10, 1, 12)', 'max': 'Date(2027, 0, 31, 12)'},
		'ticks': [{'v': 1785585600000, 'f': '2026-08-01'}]}
	assert chart['options']['pointSize'] == 6


@pytest.mark.parametrize('days', [False, True])
def test_a_value_at_the_end_of_the_period_is_not_cut(days):
	"""Half a step beyond the first date: a bar centred on the edge of the axis loses its half."""
	axis = _chart(SERIES, _rows([('2026-01-01', 5), ('2026-02-01', None)]), days)['options']['hAxis']
	assert axis == {'viewWindow': {'min': 'Date(2025, 11, 16, 12)', 'max': 'Date(2026, 1, 17, 12)'},
		'ticks': [{'v': 1767268800000, 'f': '2026-01-01'}]}


def test_the_steps_with_data_on_less_than_half_of_the_region_are_hollow():
	"""A column of style after that of the region, only when some step has a low coverage; not for the bars of days."""
	rows = _rows([('2026-01-01', 1), ('2026-02-01', 2), ('2026-03-01', None)])
	call = "[seriesChart(rows, {}, 'x', 'mean', 'mean')].map(function (c) { return {type: c.table, colors: c.options.colors}; })[0]"
	assert _chart(call, rows)['type']['cols'] == [{'id': 'date', 'label': 'date', 'type': 'date'},
	                                              {'id': 'r0', 'label': 'A', 'type': 'number'}]
	rows[1]['coverage'] = 0.3
	chart = _chart(call, rows)
	assert chart['type']['cols'][-1] == {'id': 'h0', 'type': 'string', 'role': 'style'} and chart['colors'][0] == '#3366cc'
	assert [r['c'][2]['v'] for r in chart['type']['rows']] == [
		None, 'point {fill-color: #ffffff; stroke-color: #3366cc; stroke-width: 1.5}', None]
	assert len(_chart(call, rows, True)['type']['cols']) == 2


def test_the_daily_steps():
	axis = _chart(SERIES, _rows([('2026-02-28', None), ('2026-03-01', 5)]))['options']['hAxis']
	assert axis['viewWindow'] == {'min': 'Date(2026, 1, 27, 12)', 'max': 'Date(2026, 2, 2, 12)'}


def test_the_recovery_takes_the_same_axis():
	source = _function(UI.read_text(encoding='utf-8'), 'recoveryChart')
	assert 'dateAxis(s.dates, data, season, annual)' in source and 'hAxis: hAxis' in source


@pytest.mark.parametrize('call, days', [(SERIES, False), (SERIES, True), ("countChart(rows, 'x')", False)])
def test_the_label_is_in_milliseconds(call, days):
	"""Earth Engine makes a Date of each tick: of a text 'Date(...)', an invalid one, and the chart says «a.getTime is
	not a function» (v0.3.144). Drawn in the Code Editor: milliseconds work."""
	tick, = _chart(call, _rows([('2026-08-01', 17.7)]), days)['options']['hAxis']['ticks']
	noon = datetime.datetime(2026, 8, 1, 12, tzinfo=datetime.timezone.utc)
	assert tick == {'v': noon.timestamp() * 1000, 'f': '2026-08-01'}


def test_across_the_year():
	axis = _chart(SERIES, _rows([('2026-01-01', 0)]))['options']['hAxis']
	assert axis['viewWindow'] == {'min': 'Date(2025, 11, 16, 12)', 'max': 'Date(2026, 0, 17, 12)'}


@pytest.mark.parametrize('values', [[('2026-07-01', 18), ('2026-08-01', 17.7)], [('2026-08-01', None)]])
def test_the_others_keep_the_axis_of_the_chart(values):
	options = _chart(SERIES, _rows(values))['options']
	assert options['hAxis'] == {} and options['pointSize'] == 3
