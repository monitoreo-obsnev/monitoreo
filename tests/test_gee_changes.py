"""The change map of LandTrendr (monitoreo.breaks) in the Earth Engine app (gee/core.js and gee/ui.js), without Earth
Engine: its options are checked and its summary made as in the package, and its panel in both languages. The values in
Earth Engine: tests/test_gee.py (cases changes_)."""

import json
import os
import re
import shutil
import subprocess

import numpy as np
import pytest

from monitoreo import breaks, catalog, services, trends

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')

CORE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
var found = mo.changeSummary([{properties: {groups: input.groups}}]);
process.stdout.write(JSON.stringify({checks: input.checks.map(function (c) {
	try { return mo.checkChanges(c, 2000, 2020); } catch (e) { return e.message; }
}), short: (function () { try { mo.checkChanges({}, 2020, 2023); } catch (e) { return e.message; } })(),
	found: found, main: mo.mainYears(found, 'abrupt_ha', 2), params: mo.LANDTRENDR, bands: mo.CHANGE_BANDS,
	sorts: mo.CHANGE_SORTS, directions: mo.CHANGE_DIRECTIONS, abrupt: mo.ABRUPT_YEARS, pixels: mo.CHANGE_PIXELS, years: mo.YEARS,
	warnings: ['en', 'es'].map(function (l) {
		return mo.changeWarnings({sort: 'newest', max_duration: null, min_magnitude: null}, 10, found, l);
	}), quiet: mo.changeWarnings({sort: 'greatest', max_duration: null, min_magnitude: null}, 30, null, 'en')}));
"""


def _node(script, data):
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(data), capture_output=True, text=True,
	                     timeout=120)
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout.strip().splitlines()[-1])


# the classes of mo.changeCodes: no change that passes (0), no vertex (1), or the year, its gap and whether it is abrupt
GROUPS = [{'class': 0, 'sum': 100.0}, {'class': 1, 'sum': 80.0}, {'class': 1994000, 'sum': 27.0},
          {'class': 2011021, 'sum': 9.0}, {'class': 2011020, 'sum': 9.0}, {'class': 2016001, 'sum': 18.0}]


@node
def test_the_app_checks_and_sums_the_changes_as_the_package():
	checks = [{}, {'direction': 'Increase', 'sort': 'Newest', 'min_magnitude': '0,05', 'max_duration': '3',
	               'change_years': ['2005', '2010'], 'max_segments': 8, 'recovery_threshold': 1, 'pval_threshold': '0.1'},
	          {'direction': 'down'}, {'sort': 'slowest'}, {'min_magnitude': 'x'}, {'min_magnitude': -1}, {'max_segments': 11},
	          {'recovery_threshold': 0}, {'pval_threshold': 2}, {'max_duration': 0}, {'max_duration': 2.5},
	          {'change_years': [2010]}, {'change_years': [2010, 2005]}, {'change_years': [1980, 1990]},
	          {'change_years': [2020, 2030]}, {'change_years': [2021, 2030]}, {'change_years': [1990, 2000]}]
	out = _node(CORE, {'checks': checks, 'groups': GROUPS})

	def python(c, first=2000, last=2020):
		c = {k: v.replace(',', '.') if isinstance(v, str) else v for k, v in c.items()}
		try:
			names = ('direction', 'min_magnitude', 'max_segments', 'recovery_threshold', 'pval_threshold', 'sort',
			         'max_duration', 'change_years')
			return dict(zip(names, breaks.check(
				c.get('direction'), c.get('min_magnitude'), c.get('max_segments'), last - first + 1,
				c.get('recovery_threshold'), c.get('pval_threshold')) + breaks.check_filters(
				c.get('sort'), c.get('max_duration'), c.get('change_years'), first, last)))
		except ValueError as e:
			return str(e)
	for c, got in zip(checks, out['checks']):
		assert got == python(c), c
	assert out['short'] == python({}, 2020, 2023)
	assert out['params'] == breaks.PARAMS and out['bands'] == breaks.BANDS and out['sorts'] == list(breaks.SORTS)
	assert out['directions'] == list(breaks.DIRECTIONS) and out['abrupt'] == breaks.ABRUPT_YEARS
	assert out['pixels'] == services.BREAKS_MAP_PIXELS and out['years'] == trends.YEARS
	# the summary, against that of the package of pixels of 9 ha with the same changes
	pixels = {'year': [1994] * 3 + [2011, 2011, 2016, 2016], 'year_latest': [1994] * 3 + [2013, 2013, 2016, 2016],
	          'duration_years': [12] * 3 + [5, 6, 1, 3], 'magnitude': [-1] * 7}
	want = breaks.summary({k: np.array(v, dtype=float) for k, v in pixels.items()}, {'modelled': 28, 'no_vertex': 9}, 9.0)
	rows = [dict({k: r[k] for k in ('years', 'ha', 'abrupt_ha', 'gradual_ha')}, from_first_ha=0) for r in want['starts']]
	assert out['found']['starts'] == rows and out['found']['ha'] == want['ha']
	assert out['found']['modelled_ha'] == 243 and out['found']['no_vertex_share'] == 80 / 243
	assert (out['found']['first'], out['found']['last'], out['found']['in_a_gap_ha']) == (1994, 2016, 18)
	assert [r['years'] for r in out['main']] == ['2016', '2011-2013']
	for texts, words in zip(out['warnings'], ((r'10 years.+fewer than 15', 'noise', '33 % .+no vertex', '29 % .+2011-2013'),
	                                          (r'10 años.+menos de 15', 'ruido', '33 % .+vértice', '29 % .+2011-2013'))):
		assert len(texts) == 4 and all(re.search(w, t) for w, t in zip(words, texts)), texts
	assert out['quiet'] == []


@node
def test_the_years_without_a_smallest_change_give_a_warning():
	script = CORE.replace('quiet: mo.changeWarnings({sort: \'greatest\', max_duration: null,',
	                      'quiet: mo.changeWarnings({sort: \'greatest\', change_years: [2005, 2010], max_duration: null,')
	assert 'noise' in _node(script, {'checks': [], 'groups': GROUPS})['quiet'][0]


STEPS = r"""
function rowWith(label) {
	return find(controls, 'Panel', function (w) {
		return w.children[0] && w.children[0].kind === 'Label' && w.children[0].opts.value === label;
	})[0];
}
var out = {};
answer = {info: {area: 8e7, centroid: [-3.56, 36.9], total: 8e7, boundsArea: 9e7}, n: 1};
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
out.early = (button('Change map').opts.onClick(), last());
textbox(function (w) { return w.opts.value === '2025-01-01'; }).opts.onChange('2017-04-01');
textbox(function (w) { return w.opts.value === '2025-12-31'; }).opts.onChange('2025-12-31');
rowWith('Started between the years').children[1].opts.onChange('2020');
out.half = (button('Change map').opts.onClick(), last());
rowWith('Started between the years').children[1].opts.onChange('');
answer = {features: [{properties: {groups: input.groups}}]};
out.result = (button('Change map').opts.onClick(), last());
out.legend = texts(legend);
out.table = find(results, 'Chart', function (c) { return c.opts.type === 'Table'; })[0].opts.table;
answer = {features: [{properties: {groups: input.groups.slice(0, 2)}}]};
out.nothing = (button('Change map').opts.onClick(), last());
button('Español').opts.onClick();
answer = {features: [{properties: {groups: input.groups}}]};
out.spanish = (button('Mapa de cambios').opts.onClick(), last());
process.stdout.write(JSON.stringify(out));
"""


FIRST = r"""
process.stdout.write(JSON.stringify(input.cases.map(function (groups) {
	var f = mo.changeSummary([{properties: {groups: groups}}]);
	return {found: f, open: mo.openStart(f), texts: f.starts.map(mo.changeYearsText), warnings: ['en', 'es'].map(function (l) {
		return mo.changeWarnings({sort: 'greatest', direction: 'increase'}, 42, f, l, 2026);
	}), chosen: mo.changeWarnings({sort: 'greatest', direction: 'increase', min_magnitude: 0.1, change_years: [1985, 1995]}, 42, f,
		'en', 2026), limits: [mo.FROM_FIRST_SHARE, mo.FROM_FIRST_LEFT]};
})));
"""


@node
def test_the_changes_from_the_first_year_as_the_package():
	"""Those whose start was not seen (2 more in the last digit of their class): the same hectares, «≤ 1986», warning and
	years to give as monitoreo.breaks."""
	# (year, years of its gap, abrupt, from the first year with a value, pixels)
	cases = [[(1986, 0, 1, 1, 72), (1993, 0, 1, 0, 20), (2001, 0, 0, 0, 8)], [(1986, 0, 0, 1, 20), (1993, 0, 1, 0, 80)],
	         [(1985, 0, 1, 1, 25), (1986, 0, 0, 1, 27), (2001, 0, 1, 0, 48)], [(1986, 2, 1, 1, 30), (2001, 0, 1, 0, 70)],
	         [(1986, 0, 1, 1, 5)], [(1986, 0, 1, 1, 10), (1986, 0, 0, 0, 1)], [(1993, 0, 1, 0, 5)],
	         [(1986, 0, 1, 1, 96), (1986, 0, 0, 0, 4)], [(1986, 0, 1, 1, 30), (1986, 2, 1, 1, 30)],
	         [(1986, 0, 1, 1, 40), (2001, 0, 1, 0, 25), (2014, 0, 1, 1, 30), (2020, 0, 1, 0, 5)],
	         [(1986, 0, 1, 1, 9), (1993, 0, 1, 0, 31)]]
	groups = [[{'class': y * 1000 + gap * 10 + abrupt + 2 * first, 'sum': float(n)} for y, gap, abrupt, first, n in c]
	          for c in cases]
	for c, got in zip(cases, _node(CORE[:CORE.index('var found = ')] + FIRST, {'cases': groups})):
		def column(value):
			return np.concatenate([np.full(r[4], float(value(r))) for r in c])
		lasts = column(lambda r: 1 if r[2] else 9)
		want = breaks.summary({'year': column(lambda r: r[0]), 'year_latest': column(lambda r: r[0] + r[1]),
		                       'duration_years': lasts, 'magnitude': column(lambda r: .2)},
		                      {'modelled': 100, 'no_vertex': 0}, 1.0, lasts, column(lambda r: r[3]))
		assert got['limits'] == [breaks.FROM_FIRST_SHARE, breaks.FROM_FIRST_LEFT]
		assert got['found']['from_first_ha'] == want['from_first'] and got['found']['abrupt_ha'] == want['abrupt'], c
		assert got['open'] == breaks.open_start(want) and got['texts'] == [breaks.years_text(r) for r in want['starts']], c
		said = [[t for t in texts if 'not seen on' in t or 'No se vio' in t] for texts in got['warnings']]
		text, year = breaks.first_text(want, 'increase', 2026), breaks.first_seen(want)
		assert [len(t) for t in said] == [1 if text else 0] * 2, (c, said)
		if text:
			end = ', if there are images'
			assert said[0][0].split(end)[0].lower() == text.split(end)[0].lower()
			assert all((f' {year} ' in t[0]) == bool(year) and 'undefined' not in t[0] for t in said), said
			assert (' and 1995 in' in got['chosen'][0]) == bool(year and year <= 1995), got['chosen']
		gaps = [t for t in got['warnings'][0] if 'is not known' in t]
		assert all(('or before' in t) == any(r[1] and r[3] for r in c) for t in gaps) and bool(gaps) == any(r[1] for r in c)


@node
def test_the_panel_marks_the_changes_whose_start_was_not_seen():
	from test_themes import PANEL, _build
	build = _build()
	data = {'community': build.community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': {},
	        'groups': [{'class': 2018003, 'sum': 60.0}, {'class': 2021001, 'sum': 40.0}]}
	out = _node(PANEL[:PANEL.index('var out = {};')] + STEPS, data)
	assert out['table'][0][-1] == 'Start not seen (ha)' and [r[-1] for r in out['table'][1:]] == ['60', '0']
	texts = '\n'.join(out['result']['texts'])
	assert texts.count('≤ 2018') >= 2 and '; ≤ 2018: that year or before' in '\n'.join(out['legend']), out['legend']
	assert 'most from ≤ 2018 (60 ha)' in texts and 'Start not seen: 60 ha (60 %)' in texts, texts
	assert 'write 2019 and 2025 in "Started between the years"' in texts, texts
	assert any('No se vio el inicio' in t for t in out['spanish']['texts'])


@node
def test_the_panel_has_the_change_map_in_both_languages():
	from test_themes import PANEL, _build
	build = _build()
	data = {'community': build.community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': {}, 'groups': GROUPS}
	out = _node(PANEL[:PANEL.index('var out = {};')] + STEPS, data)
	assert out['early']['texts'][0].startswith('LandTrendr needs at least 6 years')
	assert out['half']['texts'][0].startswith('Started between the years: write the first and the last one')
	texts = '\n'.join(out['result']['texts'])
	for text in ('With a change: 63 ha, 26 % of the area with a model. Without a vertex (a straight line, no change): 80 ha.',
	             'Abrupt (3 years at most): 27 ha, most from 2016 (18 ha), 2011-2013 (9 ha).',
	             'Gradual (more than 3 years): 36 ha, most from 1994 (27 ha), 2011-2013 (9 ha).',
	             '10.1016/j.rse.2010.07.008', '10.3390/rs10050691', 'LandTrendr on 8 years'):
		assert text in texts, (text, texts)
	assert out['table'][0] == ['First year of the change', 'ha', 'Abrupt, 3 years at most (ha)',
	                           'Gradual, more than 3 years (ha)']
	assert [r[0] for r in out['table'][1:]] == ['1994', '2011-2013', '2016']
	assert 'Start not seen' not in texts
	assert any('No pixel has such a change' in t for t in out['nothing']['texts'])
	assert any('Bruscos (3 años como mucho): 27 ha' in t for t in out['spanish']['texts'])
	assert any(t.startswith('⚠') and 'vértice' in t for t in out['spanish']['texts']), out['spanish']['texts']
