"""The charts over dates of the Earth Engine app (gee/ui.js, in Node) with a single date with a value: Google Charts, in
the version of Earth Engine, takes the axis from the dates with values and draws nothing when it has no width, so the app
gives the axis itself. The options are texts: they reach the chart as JSON, where a Date or a number is an error."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(not shutil.which('node'), reason='no Node')

UI = Path(__file__).resolve().parents[1] / 'gee' / 'ui.js'
FUNCTIONS = ('dateCell', 'dateAxis', 'regionsOf', 'seriesChart', 'countChart')


def _function(source, name):
	start = source.index('\tfunction ' + name + '(')
	return source[start:source.index('\n\t}\n', start) + 4]


def _chart(call, rows, days=False):
	source = UI.read_text(encoding='utf-8')
	script = '\n'.join(_function(source, n) for n in FUNCTIONS) + """
var mo = {isDays: function () { return %s; }}, state = {};
function t(x) { return x; }
function axisTitle() { return ''; }
var ui = {Chart: function (table, type, options) { return {type: type, options: options, rows: table.rows.length}; }};
var rows = %s;
console.log(JSON.stringify(%s));""" % (json.dumps(days), json.dumps(rows), call)
	return json.loads(subprocess.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)


def _rows(values):
	return [{'region': 'A', 'date': d, 'value': v, 'observations': v, 'coverage': None if v is None else 0.9}
		for d, v in values]


SERIES = "seriesChart(rows, {}, 'x', 'mean', 'mean')"
ONE = {'viewWindow': {'min': 'Date(2026, 6, 16, 12)', 'max': 'Date(2026, 7, 17, 12)'},
	'ticks': [{'v': 'Date(2026, 7, 1, 12)', 'f': '2026-08-01'}]}


@pytest.mark.parametrize('call, days, kind', [(SERIES, False, 'LineChart'), (SERIES, True, 'ColumnChart'),
	("countChart(rows, 'x')", False, 'ComboChart')])
def test_one_date_has_an_axis_around_it(call, days, kind):
	chart = _chart(call, _rows([('2026-08-01', 17.7)]), days)
	assert chart['type'] == kind and chart['options']['hAxis'] == ONE


def test_one_value_among_gaps_has_the_axis_of_the_period():
	chart = _chart(SERIES, _rows([('2026-01-01', None), ('2026-08-01', 17.7), ('2026-12-01', None)]))
	assert chart['options']['hAxis'] == {'viewWindow': {'min': 'Date(2026, 0, 1, 12)', 'max': 'Date(2026, 11, 1, 12)'}}
	assert chart['options']['pointSize'] == 6


def test_across_the_year():
	axis = _chart(SERIES, _rows([('2026-01-01', 0)]))['options']['hAxis']
	assert axis['viewWindow'] == {'min': 'Date(2025, 11, 16, 12)', 'max': 'Date(2026, 0, 17, 12)'}


@pytest.mark.parametrize('values', [[('2026-07-01', 18), ('2026-08-01', 17.7)], [('2026-08-01', None)]])
def test_the_others_keep_the_axis_of_the_chart(values):
	options = _chart(SERIES, _rows(values))['options']
	assert options['hAxis'] == {} and options['pointSize'] == 3
