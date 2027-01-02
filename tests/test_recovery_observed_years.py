"""The recovery with the years that have data (issue 602), without Earth Engine: the trends before and after the event do
not count the years filled by interpolation, a reference of fewer than 3 years with data (or of a MAD of 0) leaves
impact_mad, RRT and the share recovered empty and says why, the warning counts those years, and the charts draw the gaps
as dashed lines that never cross the event. The same in the core of the Earth Engine app (Node)."""

import datetime as dt
import json
import os
import shutil
import subprocess

import numpy as np
import pytest

from monitoreo import charts, recovery, services, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')
FIRE = dt.date(2012, 8, 4)
SUMMER = ['06-01', '09-15']


def _annual(values, event=FIRE, years=8, **more):
	"""The recovery of an annual series {year: value}, its years from the first to the last."""
	rows = [{'date': f'{y}-06-01', 'value': values.get(y)} for y in range(min(values), max(values) + 1)]
	return recovery.of_series(rows, 'annual', event, years, season=SUMMER, **more)


def _monthly(first, years, f):
	return [{'date': dt.date(first + i // 12, i % 12 + 1, 1).isoformat(), 'value': f(i)} for i in range(12 * years)]


AFTER = {y: 0.3 + 0.02 * (y - 2013) + 0.005 * (y % 2) for y in range(2013, 2026)}
SEEN3 = {2000: 0.700, 2002: 0.702, 2007: 0.696, **AFTER}  # flat before the event, seen in three years
ONE = {2004: 0.7, **AFTER}  # one of the 8 reference years


# the trends ------------------------------------------------------------------------------------------------------------

def test_a_flat_series_seen_in_three_years_has_no_trend():
	"""The case of the check of 2 January 2027: the 5 years filled between 2000, 2002 and 2007 gave p = 0.006."""
	filled = np.interp(range(2000, 2012), [2000, 2002, 2007], [0.700, 0.702, 0.696])
	dates = [dt.date(y, 7, 1) for y in range(2000, 2012)]
	assert recovery.yearly_trends(dates, filled, FIRE)['before']['p_value'] < 0.05  # what the lines between years give
	t = _annual(SEEN3)['trends']
	assert t['before'] is None and t['years_before'] == [2000, 2007]
	assert t['after']['n'] == 13 and t['after']['significant']


def test_the_trends_count_the_years_with_data():
	seen = {2000: 0.70, 2002: 0.72, 2005: 0.69, 2008: 0.71, 2010: 0.70, **AFTER}
	before = _annual(seen)['trends']['before']
	assert before['n'] == 5 and not before['significant']
	slopes = [(seen[b] - seen[a]) / (b - a) for a in seen for b in seen if a < b < 2012]
	assert before['sen_per_year'] == pytest.approx(np.median(slopes), abs=1e-5)


def test_the_months_without_data_do_not_move_the_mean_of_their_year():
	"""Without its winters, a year would have the mean of its summers."""
	def f(i):
		return 0.5 + 0.2 * np.cos(2 * np.pi * i / 12)
	rows = _monthly(2000, 12, f)
	whole = recovery.of_series(rows, 'monthly', dt.date(2009, 1, 15))
	for r in rows:
		if r['date'][:4] in ('2004', '2007') and r['date'][5:7] in ('12', '01', '02'):
			r['value'] = None
		if r['date'][:4] == '2002' and r['date'][5:7] not in ('06', '07'):  # two months: not a year with data
			r['value'] = None
	m = recovery.of_series(rows, 'monthly', dt.date(2009, 1, 15))
	assert whole['trends']['before']['n'] == 9 and m['trends']['before']['n'] == 8
	assert abs(m['trends']['before']['sen_per_year']) < 1e-3


def test_the_rounding_of_a_flat_series_is_not_a_trend():
	"""A constant without some of its months: the seasonal component leaves and comes back with differences of 1e-17."""
	rng = np.random.default_rng(3)
	for _ in range(25):
		rows = [dict(r, value=None) if rng.random() < 0.25 else r for r in _monthly(2000, 14, lambda i: 0.3)]
		t = recovery.of_series(rows, 'monthly', dt.date(2011, 7, 15))['trends']['before']
		assert (t['tau'], t['p_value'], t['sen_per_year']) == (0, 1, 0)


def test_a_winter_that_holds_the_event_is_not_before_it():
	values = {2007: 0.7, 2008: 0.71, 2010: 0.69, 2011: 0.3, **{y: 0.4 for y in range(2012, 2020)}}
	rows = [{'date': f'{y}-11-01', 'value': values.get(y)} for y in range(2007, 2020)]
	t = recovery.of_series(rows, 'annual', dt.date(2012, 1, 20), 4, season=['11-01', '03-31'])['trends']
	assert t['before'] is None and t['years_before'] == [2007, 2010] and t['years_after'] == [2013, 2019]


def test_the_fit_of_the_control_does_not_take_the_months_seen_for_a_trend():
	def rows(level):
		return [{'date': dt.date(y, m, 1).isoformat(), 'value': level + (0.2 if m == 7 else 0.1 if m == 4 else 0) * level}
		        for y in range(2000, 2012) for m in ((1, 2, 4) if y < 2005 else (4, 7, 8))]
	got = recovery.pre_fit(rows(1), rows(0.5), 'monthly', FIRE)['trend']
	assert got['n'] == 12 and got['p_value'] > 0.9
	one = [r for r in rows(1) if r['date'][5:7] == '04' or r['date'] < '2003']
	assert recovery.pre_fit(one, rows(0.5), 'monthly', FIRE)['trend'] is None  # a month is not a year with data


def test_a_null_event_without_a_reference_is_not_one_that_did_not_recover():
	values = {y: 0.6 + 0.01 * (y * 7 % 5) for y in range(1990, 2012) if y not in (1996, 1997, 2003, 2004, 2009)}
	rows = [{'date': f'{y}-06-01', 'value': v} for y, v in {**values, **AFTER}.items()]
	got = recovery.placebo(rows, 'annual', FIRE, {'RRT_years': 2.9, 'impact_mad': -9.0}, 3, season=SUMMER)
	times, nulls = got['metrics']['RRT_years'], got['metrics']['impact_mad']['null']
	able = [v for v, w in zip(nulls, got['years_after']) if w >= 2.9]
	assert None in able and times['compared'] == sum(v is not None for v in able)


# the reference ---------------------------------------------------------------------------------------------------------

def test_a_reference_of_one_year_cannot_tell_a_recovery():
	m = _annual(ONE)
	assert m['reference_reason'] == 'only 1 of the 8 reference years has data (fewer than 3)'
	assert (m['reference']['years'], m['reference']['years_asked']) == (1, 8)
	assert [m[k] for k in ('impact_mad', 'RRT_years', 'tREF', 'recovered_pct')] == [None] * 4
	assert m['impact'] < 0 and m['impact_pct'] < -50 and m['DIT_years'] is not None  # against the year there is
	assert any('only 1 value in the 8 years before the event' in n for n in m['notes'])
	assert not any('not back in the reference interval' in n for n in m['notes'])  # not known is not «not recovered»
	row = services._recovery_row('affected', 'a', m)
	assert row['n_reference'] == 1 and row['RRT_years'] is None and row['impact_pct'] == m['impact_pct']


@pytest.mark.parametrize('years,asked,reason', [
	([2004, 2009], 8, 'only 2 of the 8 reference years have data (fewer than 3)'),
	([2009, 2010, 2011], 3, None), ([2010, 2011], 2, 'the reference is of 2 years (fewer than 3)'),
	([2011], 1, 'the reference is one year (fewer than 3)'),
	([2000], 8, 'none of the 8 reference years has data (fewer than 3)')])
def test_the_reason_of_a_short_reference(years, asked, reason):
	m = _annual({**{y: 0.7 + 0.01 * (i % 3) for i, y in enumerate(years)}, 2012: None, **AFTER}, years=asked)
	assert m.get('reference_reason') == reason
	assert (m.get('impact_mad') is None) == (reason is not None)


def test_a_reference_of_equal_values_has_a_mad_of_0():
	m = _annual({**{y: 0.1 + 0.2 for y in range(2004, 2012)}, **AFTER})
	assert m['reference_reason'] == 'the MAD of the reference is 0' and m['reference']['years'] == 8
	assert [m.get(k) for k in ('impact_mad', 'RRT_years', 'recovered_pct')] == [None] * 3


def test_the_ret_of_a_difference_needs_the_mad():
	values = {2004: 0.01, **{y: -0.4 for y in range(2013, 2026)}}
	assert _annual(values, relative=False)['RET_years'] is None
	assert _annual({**values, 2004: 0.7, **{y: 0.3 for y in range(2013, 2026)}})['RET_years'] is not None  # relative


# the warning -----------------------------------------------------------------------------------------------------------

def _parts(years, region='fire'):
	return [{'step': f'{y}-06-01', 'region': region, 'coverage': 0.4, 'left_out': True} for y in years]


def test_the_warning_counts_the_years_and_says_the_way_out():
	text = services._missing_reference({'affected': _annual(ONE)}, 8, _parts(range(2005, 2012)), ['fire', None])
	assert text.startswith('only 1 of the 8 reference years has data (7 left out for their coverage): lower the minimum coverage '
	                       '(min_coverage) or use another sensor')
	es = warnings_es.spanish(text)
	assert es.startswith('solo 1 de los 8 años de la referencia tiene datos (7 fuera por su cobertura): baja la cobertura mínima')
	text = services._missing_reference({'affected': _annual(ONE)}, 8, _parts([2005, 2006]), ['fire', None])
	assert '(2 left out for their coverage, 5 without enough images)' in text
	text = services._missing_reference({'affected': _annual(ONE)}, 8, [], ['fire', None])
	assert 'give more reference_years or use another sensor' in text and 'da más reference_years' in warnings_es.spanish(text)


def test_the_warning_is_of_the_years_that_are_left():
	full = {y: 0.7 + 0.01 * (y % 3) for y in range(2004, 2012)}
	assert services._missing_reference({'affected': _annual({**full, **AFTER})}, 8, [], ['fire', None]) is None
	some = {y: v for y, v in full.items() if y > 2007}
	text = services._missing_reference({'affected': _annual({2000: 0.7, **some, **AFTER})}, 8, [], ['fire', None])
	assert text.startswith('only 4 of the 8 reference years have data') and 'is unsure' in text
	assert 'inseguro' in warnings_es.spanish(text)
	pair = {'affected': _annual({**full, **AFTER}), 'control': _annual(ONE), 'difference': _annual(ONE, relative=False)}
	text = services._missing_reference(pair, 8, _parts(range(2005, 2012), 'ring'), ['fire', 'ring'])
	assert 'in both the affected area and its control (7 left out' in text
	assert 'en la zona afectada y en su control a la vez' in warnings_es.spanish(text)
	text = services._missing_reference({'affected': _annual({**{y: 0.3 for y in range(2004, 2012)}, **AFTER})}, 8, [], ['f', None])
	assert text.startswith('the MAD of the reference of the affected area is 0') and 'es 0' in warnings_es.spanish(text)


def test_the_mad_of_0_of_a_few_years_is_said():
	m = _annual({2000: 0.6, **{y: 0.7 for y in (2009, 2010, 2011)}, 2012: None, **AFTER})
	text = services._missing_reference({'affected': m}, 8, [], ['fire', None])
	assert text.startswith('only 3 of the 8') and 'The MAD of those years is 0' in text and 'is unsure' not in text
	assert 'La MAD de esos años es 0' in warnings_es.spanish(text)


def test_a_year_is_lost_for_its_coverage_only_if_the_steps_left_out_would_do():
	rows = [r if r['date'][:4] in ('2004', '2005') or r['date'] > '2012-08' else dict(r, value=None)
	        for r in _monthly(2003, 15, lambda i: 0.5 + 0.1 * np.cos(i / 1.9) + 0.01 * (i % 5))]
	ms = {'affected': recovery.of_series(rows, 'monthly', FIRE, 8)}
	one = [{'step': f'{y}-03-01', 'region': 'fire', 'coverage': 0.4, 'left_out': True} for y in range(2007, 2012)]
	text = services._missing_reference(ms, 8, one, ['fire', None])
	assert 'left out for' not in text and 'without enough images' in text
	three = [dict(p, step=p['step'].replace('-03-', f'-0{m}-')) for p in one for m in (3, 4, 5)]
	assert '(5 left out for their coverage' in services._missing_reference(ms, 8, three, ['fire', None])


def test_a_series_too_short_for_stl_still_counts_its_reference():
	m = recovery.of_series(_monthly(2011, 2, lambda i: 0.5), 'monthly', dt.date(2012, 1, 1), 1)
	assert services._recovery_row('affected', 'a', m)['n_reference'] == 1 and m.get('impact') is None


# the map ---------------------------------------------------------------------------------------------------------------

def test_the_pixels_count_their_reference_years():
	years = list(range(2000, 2012))
	full = np.array([.60, .62, .61, .63, .60, .30, .40, .50, .58, .61, .62, .61])
	stack = np.repeat(full[:, None, None], 3, axis=1)
	stack[1:4, 1] = np.nan  # two of the 5 years of the reference
	stack[:5, 2] = 0.6  # a MAD of 0
	got = recovery.pixel_metrics(stack, years, dt.date(2005, 1, 1), 5, 0.05)
	assert list(got['n_reference'][:, 0]) == [5, 2, 5]
	assert np.isfinite(got['RRT_years'][0, 0]) and np.isnan(got['RRT_years'][1:, 0]).all()
	assert np.isnan(got['recovered_pct'][1:, 0]).all() and np.isfinite(got['impact_pct'][:, 0]).all()


# the charts ------------------------------------------------------------------------------------------------------------

def _dashed(ax):
	return [line for line in ax.lines if line.is_dashed() and len(line.get_xdata()) > 2]


@pytest.fixture
def figures(monkeypatch):
	got = []
	png = charts._png
	monkeypatch.setattr(charts, '_png', lambda fig, path=None: got.append(fig) or png(fig, path))
	return got


def test_the_charts_draw_the_gaps_dashed_and_none_across_the_event(figures):
	values = {y: v for y, v in {**SEEN3, 2011: 0.7}.items() if y not in (2013, 2014, 2018)}
	m = _annual(values)
	charts.recovery_png(m, None, FIRE, annual=True)
	ax = figures[-1].axes[0]
	gaps = [(line.get_xdata()[0].year, line.get_xdata()[-1].year) for line in _dashed(ax)]
	assert gaps == [(2000, 2002), (2002, 2007), (2007, 2011), (2017, 2019)]  # not 2011 to 2015
	whole = ax.lines[0]
	assert np.isnan(whole.get_ydata()[[1, 3, 12, 13]]).all() and np.isfinite(whole.get_ydata()).sum() == len(values)
	assert all(line.get_marker() in (None, 'None', '') for line in _dashed(ax))
	assert charts.FILLED_LABEL in [t.get_text() for t in figures[-1].legends[0].get_texts()]
	charts.recovery_pairs_png([('a - b', m)], FIRE, step='annual')
	assert len(_dashed(figures[-1].axes[0])) == 4
	charts.recovery_png(_annual({**{y: 0.7 + 0.01 * (y % 3) for y in range(2004, 2013)}, **AFTER}), None, FIRE, annual=True)
	assert charts.FILLED_LABEL not in [t.get_text() for t in figures[-1].legends[0].get_texts()]


SUMMERS = {2004: 0.316, 2005: 0.314, 2006: 0.33, 2007: 0.296, 2012: 0.012, **AFTER}  # 2012 is burnt already, on 1 July


def _spans(ax):
	return [(line.get_xdata()[0].year, line.get_xdata()[-1].year) for line in _dashed(ax)]


def _joined(line):
	"""The pairs of dates that LINE joins."""
	x, y = line.get_xdata(), line.get_ydata()
	return {(str(x[i]), str(x[i + 1])) for i in range(len(x) - 1) if np.isfinite(y[i]) and np.isfinite(y[i + 1])}


def test_no_line_falls_before_the_event_to_the_step_that_holds_it(figures):
	"""Garajonay: 2007 and 2012 have data, and the dashed line between them read as five years of decline before the fire."""
	m = _annual(SUMMERS)
	assert m['_series']['after'] == 8
	charts.recovery_png(m, m, FIRE, annual=True, control=m)
	assert not any(_dashed(ax) for ax in figures[-1].axes)
	charts.recovery_pairs_png([('a - b', m)], FIRE, step='annual')
	assert not _dashed(figures[-1].axes[0])
	whole = {y: 0.3 + 0.01 * (y % 3) for y in range(2004, 2012)}
	charts.recovery_png(_annual({**SUMMERS, **whole}), None, FIRE, annual=True)
	line = _joined(figures[-1].axes[0].lines[0])
	assert ('2011-07-01', '2012-07-01') not in line and ('2012-07-01', '2013-07-01') in line and ('2010-07-01', '2011-07-01') in line
	# a fire after that summer: 2012 is before it, and its lines stay
	late = dt.date(2012, 11, 4)
	charts.recovery_png(_annual(SUMMERS, late), None, late, annual=True)
	assert _spans(figures[-1].axes[0]) == [(2007, 2012)]
	charts.recovery_png(_annual({**SUMMERS, **whole}, late), None, late, annual=True)
	assert ('2011-07-01', '2012-07-01') in _joined(figures[-1].axes[0].lines[0])
	# a fire before 1 July: the line to that summer crosses the event, where it falls
	early = dt.date(2012, 6, 10)
	charts.recovery_png(_annual({**SUMMERS, **whole}, early), None, early, annual=True)
	assert ('2011-07-01', '2012-07-01') in _joined(figures[-1].axes[0].lines[0])


def test_the_month_that_holds_the_event_too(figures):
	gone = ('2012-05', '2012-06', '2012-07')
	rows = _monthly(2004, 14, lambda i: 0.5 + 0.1 * np.cos(i / 1.9) - 0.3 * (i >= 103))
	m = recovery.of_series(rows, 'monthly', FIRE, 5)
	assert m['_series']['dates'][m['_series']['after']] == dt.date(2012, 8, 1)
	charts.recovery_png(m, None, FIRE)
	for line in figures[-1].axes[0].lines[:3]:  # the series, without its seasonality and its trend
		assert ('2012-07-01', '2012-08-01') not in _joined(line) and ('2012-08-01', '2012-09-01') in _joined(line)
	m = recovery.of_series([dict(r, value=None) if r['date'][:7] in gone else r for r in rows], 'monthly', FIRE, 5)
	charts.recovery_png(m, None, FIRE)
	assert not _dashed(figures[-1].axes[0])


@node
@pytest.mark.parametrize('event, full', [('2012-08-04', False), ('2012-08-04', True), ('2012-11-04', False), ('2012-11-04', True),
                                         ('2012-06-10', True)])
def test_the_chart_of_the_earth_engine_app_draws_the_same_lines(figures, event, full):
	values = {**SUMMERS, **({y: 0.3 + 0.01 * (y % 3) for y in range(2004, 2012)} if full else {2014: None})}
	day = dt.date.fromisoformat(event)
	m = _annual(values, day)
	charts.recovery_png(m, None, day, annual=True)
	ax = figures[-1].axes[0]
	source = open(os.path.join(GEE, 'ui.js'), encoding='utf-8').read()
	names = ['dateCell', 'dateAxis', 'stepText', 'stepCell', 'recoveryChart']
	parts = []
	for name in names:
		start = source.index(f'\tfunction {name}(')
		first = source[start:source.index('\n', start)]
		parts.append(first if first.endswith('}') else source[start:source.index('\n\t}\n', start) + 4])
	script = '\n'.join(parts) + """
var MOST_SEASONS = 12, state = {}, mo = {};
function t(x) { return x; }
function axisTitle() { return ''; }
var ui = {Chart: function (table) { return table; }};
console.log(JSON.stringify(recoveryChart(%s, null, 'area', {}, 'x', true, null, '%s')));""" % (json.dumps({
		'_series': {'dates': [str(d) for d in m['_series']['dates']], 'values': list(m['_series']['values']),
		            'observed': [bool(x) for x in m['_series']['observed']], 'after': m['_series']['after']},
		'reference': {'interval': [0.29, 0.33]}, 'direction': 'decrease'}), event)
	run = subprocess.run(['node', '-e', script], capture_output=True, text=True)
	assert run.returncode == 0, run.stderr
	table = json.loads(run.stdout)
	cols = list(zip(*[[c['v'] for c in r['c']] for r in table['rows']]))
	def joined(col):
		years = [int(x[5:9]) for x in cols[0]]
		return {(a, b) for a, b, p, q in zip(years, years[1:], col, col[1:]) if p is not None and q is not None}
	assert joined(cols[1]) == {(int(a[:4]), int(b[:4])) for a, b in _joined(ax.lines[0])}
	assert all(None not in c for c in cols[2:4])  # the reference does not break
	dashed = set().union(*[joined(c) for c, k in zip(cols, table['cols']) if k['label'] == 'recFilled'])
	assert dashed == {(y, y + 1) for a, b in _spans(ax) for y in range(a, b)}


# the Earth Engine app --------------------------------------------------------------------------------------------------

SCRIPT = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
process.stdout.write(JSON.stringify(input.map(function (c) {
	var ms = {};
	Object.keys(c.rows).forEach(function (k) {
		ms[k] = MonitorEO.ofSeries(c.rows[k], c.step, c.event, c.years, 0.05, k !== 'difference', c.season);
	});
	return {after: ms.affected._series.after, metrics: ['affected'].map(function (k) { return MonitorEO.recoveryClean(ms[k]); })[0],
		fit: MonitorEO.preFit(c.rows.affected, c.rows.affected.map(function (r, i) {
			return {date: r.date, value: r.value === null ? null : r.value * (i % 3)}; }), c.step, c.event, c.season),
		text: MonitorEO.missingReference(ms, c.years, c.parts, ['fire', 'ring'])};
})));
"""


@node
def test_the_earth_engine_app_gives_the_same():
	def rows(values):
		return [{'date': f'{y}-06-01', 'value': values.get(y)} for y in range(min(values), max(values) + 1)]
	full = {y: 0.7 + 0.01 * (y % 3) for y in range(2004, 2012)}
	some = {2000: 0.7, **{y: v for y, v in full.items() if y > 2007}}
	flat = {y: 0.1 + 0.2 for y in range(2004, 2012)}
	gaps = [dict(r, value=None) if r['date'][5:7] in ('12', '01') or r['date'][:4] == '2009' else r for r in
	        _monthly(2004, 14, lambda i: 0.5 + 0.1 * np.cos(i / 1.9) + 0.01 * (i % 5) - 0.2 * (i > 103))]
	cases = [({'affected': rows(x)}, 'annual', p) for x, p in (
		({**SEEN3}, []), (ONE, _parts(range(2005, 2012))), (ONE, _parts([2005, 2006])), (ONE, []), ({**full, **AFTER}, []),
		({**some, **AFTER}, _parts([2004])), ({**flat, **AFTER}, []))]
	cases.append(({'affected': rows({**full, **AFTER}), 'difference': rows(ONE)}, 'annual', _parts(range(2005, 2012), 'ring')))
	cases.append(({'affected': gaps}, 'monthly', []))
	cases.append(({'affected': [dict(r, value=None) if i % 7 in (1, 3) else r for i, r in enumerate(_monthly(2000, 18, lambda i: 0.3))]},
	              'monthly', []))
	cases.append(({'affected': rows({2000: 0.6, **{y: 0.7 for y in (2009, 2010, 2011)}, **AFTER})}, 'annual', []))
	run = subprocess.run(['node', '-e', SCRIPT, GEE], capture_output=True, text=True, input=json.dumps([
		{'rows': r, 'step': s, 'event': str(FIRE), 'years': 8, 'season': SUMMER if s == 'annual' else None, 'parts': p}
		for r, s, p in cases]))
	assert run.returncode == 0, run.stderr
	for (r, step, parts), got in zip(cases, json.loads(run.stdout)):
		ms = {k: recovery.of_series(x, step, FIRE, 8, relative=k != 'difference', season=SUMMER if step == 'annual' else None)
		      for k, x in r.items()}
		assert got['after'] == ms['affected']['_series']['after']
		assert got['text'] == services._missing_reference(ms, 8, parts, ['fire', 'ring'])
		other = [dict(x, value=None if x['value'] is None else x['value'] * (i % 3)) for i, x in enumerate(r['affected'])]
		fit = recovery.pre_fit(r['affected'], other, step, FIRE, SUMMER if step == 'annual' else None)['trend']
		assert got['fit']['trend'] == fit or got['fit']['trend'] == pytest.approx(fit, rel=1e-3)
		want = json.loads(json.dumps({k: v for k, v in ms['affected'].items() if not k.startswith('_')}))
		for k in ('reference_reason', 'impact_mad', 'RRT_years', 'recovered_pct', 'notes', 'reference'):
			assert got['metrics'].get(k) == (pytest.approx(want[k]) if isinstance(want.get(k), (float, int)) else want.get(k)) \
				or k == 'reference', k
		assert got['metrics']['reference']['years'] == want['reference']['years']
		for k in ('before', 'after'):
			a, b = got['metrics']['trends'][k], want['trends'][k]
			assert a == b or a == pytest.approx(b, rel=1e-3), k
