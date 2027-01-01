"""The warning of the steps seen in part names the pixel filter of the lowest one, and the charts draw those steps hollow (issue
555, the daily check of 31 December 2026), without Earth Engine: the summers of the LST of Landsat over the lava of La Palma of
2021, whose dark rock the water filter takes for water."""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import anomalies, charts, control, coverage, services, timeseries, trends, variable, warnings_es

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
node = pytest.mark.skipif(not shutil.which('node'), reason='without Node')
COVER = {2018: 1, 2019: 1, 2020: 1, 2021: .97, 2022: .38, 2023: .45, 2024: .54, 2025: .58, 2026: .5003}
STEPS = [(f'{y}-06-01', f'{y}-09-01') for y in COVER]
ROWS = [{'region': 'Lava', 'date': f'{y}-06-01', 'value': 46., 'coverage': c, 'n_pixels': 1000, 'n_images': 9} for y, c in COVER.items()]
WATER = {'now': .38, 'none': 1, 'clouds': .39, 'water': .99, 'snow': .38, 'aerosols': .38}
CLOUDS = {'now': .38, 'none': .9, 'clouds': .88, 'water': .39, 'snow': .38, 'aerosols': .38}
SEVERAL = {'now': .38, 'none': .9, 'clouds': .41, 'water': .41, 'snow': .38, 'aerosols': .38}
NONE = {'now': .38, 'none': .4, 'clouds': .4, 'water': .38, 'snow': .38, 'aerosols': .38}
OTHER = dict(WATER, now=.8)  # the coverage of the step does not come from the filters


def _spec(**more):
	return services.make_spec('LST', 'Landsat', '2018-01-01', '2026-12-31', metric='mean', season=['06-01', '08-31'], **more)


def _seen(monkeypatch, lost, rows=ROWS, steps=STEPS, step='annual', spec=None, **more):
	"""(rows, the warnings, what is asked of Earth Engine) of coverage.seen_in_part, with LOST as the answer."""
	asked = []

	def losses(s, regions, st, scale=None):
		asked.append(st)
		if isinstance(lost, Exception):
			raise lost
		return {rows[0]['region']: lost}
	monkeypatch.setattr(timeseries, 'filter_losses', losses)
	monkeypatch.setattr(coverage, '_add_satellites', lambda *args: None)  # of the images, in Earth Engine
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		out, _ = coverage.seen_in_part(spec or _spec(), rows, steps, step, region='fc', scale=30, today=dt.date(2026, 12, 31), **more)
	return out, notes.warnings, asked


def test_the_warning_names_the_water_filter_and_how_to_turn_it_off(monkeypatch):
	for left_out in (False, True):
		out, (text,), asked = _seen(monkeypatch, WATER, left_out=left_out)
		assert asked == [[('2022-06-01', '2022-09-01')]]  # the lowest step alone: one request
		assert '5 of the 9 steps of LST (Landsat) have data on less than 80% of the region' in text
		assert ' In 2022, the lowest one: the water filter removes 61% of Lava, the most of its filters: without it, 99% has data.' in text
		assert '--no-water' in text and '--water permanent' in text
		assert [r['value'] is None for r in out] == [left_out and y in range(2022, 2027) for y in COVER]


def test_a_single_step_is_not_the_lowest_one(monkeypatch):
	rows = [r for r in ROWS if r['date'][:4] in ('2018', '2019', '2022')]
	_, (text,), _ = _seen(monkeypatch, WATER, rows, [s for s in STEPS if s[0][:4] in ('2018', '2019', '2022')])
	assert ' In 2022: the water filter' in text


def test_nothing_is_added_without_an_answer_or_a_cause(monkeypatch):
	for lost in (ValueError('too many pixels'), OTHER, {}):
		_, (text,), asked = _seen(monkeypatch, lost)
		assert len(asked) == 1 and ' In 2022' not in text and '5 of the 9 steps' in text
	_, texts, asked = _seen(monkeypatch, WATER, [dict(r, coverage=1) for r in ROWS])
	assert not asked and not texts  # nothing is seen in part: no request
	# the water of each image: a pixel without data is a result, not a gap that a filter explains
	_, texts, asked = _seen(monkeypatch, WATER, spec=CHLA)
	assert not asked and not any(' In 2022' in w for w in texts)
	off = _spec(quality={f: False for f in ('clouds', 'water', 'snow', 'aerosols')})
	assert not _seen(monkeypatch, WATER, spec=off)[2]


SPECS = [('annual', STEPS, ROWS)]
SPECS.append(('monthly', [('2022-07-01', '2022-08-01'), ('2022-08-01', '2022-09-01')],
              [dict(ROWS[0], date='2022-07-01'), dict(ROWS[0], date='2022-08-01', coverage=.38)]))
SPECS.append(('16-day', [('2022-07-01', '2022-07-17'), ('2022-07-17', '2022-08-02')],
              [dict(ROWS[0], date='2022-07-01'), dict(ROWS[0], date='2022-07-17', coverage=.38)]))
WINTER = _spec(quality={'water': 'permanent'})
WINTER['season'] = ['12-01', '02-28']
CHLA = services.make_spec('Chl-a', 'Sentinel-2', '2018-01-01', '2026-12-31', metric='mean', season=['06-01', '08-31'])
CASES = [(name, _spec(), SPECS[i]) for i in range(3) for name in ('WATER', 'CLOUDS', 'SEVERAL', 'NONE')] + [
	('WATER', WINTER, ('annual', [(f'{y}-12-01', f'{y + 1}-03-01') for y in range(2018, 2021)],
	                   [dict(ROWS[0], date=f'{y}-12-01', coverage=c) for y, c in ((2018, 1), (2019, .38), (2020, .6))]))]


def test_every_text_has_its_spanish(monkeypatch):
	for name, spec, (step, steps, rows) in CASES:
		for left_out in (False, True):
			for region in ('Lava', 'a, (b) 5%. In 2020: x'):
				_, texts, _ = _seen(monkeypatch, globals()[name], [dict(r, region=region) for r in rows], steps, step, spec, left_out=left_out)
				es = warnings_es.spanish(texts[-1])
				assert es != texts[-1] and region in es and ' En 20' in es, texts[-1]
				assert not re.search(r'\b(filters?|without|the|lowest|steps)\b', es), es
	es = warnings_es.spanish(_seen(monkeypatch, WATER)[1][0])
	assert 'En 2022, el más bajo: el filtro de agua quita el 61 % de Lava' in es and '--water permanent' in es


APP = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8')), answer = null;
function nothing() {
	return new Proxy(function () {}, {get: function (t, k) {
		return k === 'evaluate' ? function (done) { answer.asked += 1; done(answer.fc, answer.error); } : nothing();
	}, apply: nothing});
}
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(path.join(input.gee, f), 'utf8'), {filename: f}); });
var mo = MonitorEO;
console.log(JSON.stringify(input.cases.map(function (c) {
	answer = {asked: 0, fc: c.lost && {features: [{properties: Object.assign({name: c.rows[0].region}, c.lost)}]}, error: c.lost ? null : 'too big'};
	var s = mo.spec({ref: c.ref, period: c.period, metric: 'median', season: c.season, quality: c.quality}), out;
	mo.resetNotes();
	mo.withLowest(s, 'mean', c.rows, c.steps, {left: c.left}, ee.FeatureCollection([]), 30, 'EPSG:32628', 1e6, function () {
		out = mo.seenInPart(mo.withMetric(s, 'mean'), c.rows, c.steps, c.step, null, 'mean', c.left_out, '2026-12-31');
	});
	return {warnings: mo.notes().warnings, asked: answer.asked, rows: out.rows, hollow: out.rows.map(mo.hollow)};
})));
"""


@node
def test_the_apps_say_the_same(monkeypatch):
	"""The Earth Engine app and the field app share the core (gee/core.js)."""
	given, want = [], []
	for name, spec, (step, steps, rows) in CASES + [('OTHER', _spec(), SPECS[0]), ('WATER', CHLA, SPECS[0]), (None, _spec(), SPECS[0])]:
		for left_out in (False, True):
			lost = globals()[name] if name else None
			out, texts, asked = _seen(monkeypatch, lost or ValueError('too big'), rows, steps, step, spec, left_out=left_out)
			dates = coverage.sees_days(spec, steps)  # another request, for the days of each year or season (tests/test_days_in_part.py)
			if dates and not lost:  # it fails too, and says so (as timeseries.days_seen)
				with warnings.catch_warnings(), coverage.collect() as unseen:
					warnings.simplefilter('ignore')
					coverage.days_not_seen_warning(spec)
				texts = unseen.warnings + texts
			want.append({'warnings': texts, 'asked': len(asked) + dates, 'rows': out, 'hollow': [timeseries.hollow(r) for r in out]})
			given.append({'ref': variable.entry_of(spec)['ref'], 'period': ['2018-01-01', '2026-12-31'], 'season': spec['season'],
			              'quality': spec['quality'], 'lost': lost, 'rows': rows, 'steps': steps, 'step': step, 'left': [],
			              'left_out': left_out})
	# a step that loses its value for another reason (its total is incomplete) is not the lowest one
	given.append(dict(given[1], left=['2022-06-01'], lost=dict(WATER, now=.45)))
	run = subprocess.run(['node', '-e', APP], input=json.dumps({'gee': os.path.join(ROOT, 'gee'), 'cases': given}), capture_output=True,
	                     text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	assert got[:-1] == want and got[-1]['asked'] == 2


def test_the_callers_of_the_apps_ask_for_the_filter():
	"""Every series whose steps in part get a warning goes through withLowest: fetchSeries and mo.series with their part."""
	def text(*path):
		with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
			return f.read()
	ui = text('gee', 'ui.js')
	assert ui.count('{left: []})') == 2 and ui.count('{left: firstDays(left)') == 2  # the series and the profile; anomalies, recovery
	assert 'reference ? null : {left: Object.keys(left)}' in ui and 'mo.withLowest(spec, state.stepMetric' in ui  # trends; compare
	assert not re.search(r'^\t+seenRows\(', ui, re.M)  # its rows, those of the hollow points, are always taken
	assert 'mo.withLowest(s, metric, mo.areaSeries(' in ui  # the area by class of each step
	app = text('campo', 'app', 'src', 'main', 'assets', 'www', 'app.js')
	assert '{left: []})' in app and '{left: Object.keys(partial.value)})' in app and 'mo.statsLosses(s, rows, fc' in app


# the hollow points ---------------------------------------------------------------------------------------------------

def test_the_points_that_the_warning_names_are_hollow(monkeypatch):
	out, _, _ = _seen(monkeypatch, WATER, left_out=False)
	assert [r['date'][:4] for r in out if timeseries.hollow(r)] == ['2022', '2023', '2024', '2025', '2026']
	assert [r['date'][:4] for r in ROWS if timeseries.hollow(r)] == ['2022', '2023']  # what the 50 % alone said
	assert not any(timeseries.partial(r) for r in out)  # not the diamonds of a step cut by the period
	# without the warning (min_coverage 0), only those under half of the region
	out, _, _ = _seen(monkeypatch, WATER, min_coverage=0, left_out=False)
	assert [r['date'][:4] for r in out if timeseries.hollow(r)] == ['2022', '2023']


def test_the_mark_goes_with_the_row(monkeypatch):
	out, _, _ = _seen(monkeypatch, WATER, left_out=False)
	both = [dict(r, region=name) for name in control.NAMES for r in (out if name == control.NAMES[0] else ROWS)]
	assert sum(1 for r in control.difference_rows(both) if r.get('low_coverage')) == 5
	rows = anomalies.of_series(out, 'annual', (dt.date(2018, 1, 1), dt.date(2021, 12, 31)))['rows']
	assert sum(1 for r in rows if r.get('low_coverage')) == 5 and 'low_coverage' not in rows[0]


def test_the_chart_draws_them_with_their_note(monkeypatch):
	import matplotlib
	matplotlib.use('Agg')
	import matplotlib.pyplot as plt
	out, _, _ = _seen(monkeypatch, WATER, left_out=False)
	fig, ax = plt.subplots()
	charts._hollow(ax, out, lambda r: int(r['date'][:4]), 'red', 4)
	assert sum(len(line.get_xdata()) for line in ax.lines) == 5
	plt.close(fig)


FIELD = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8')), asked = 0;
var fc = {features: [{properties: Object.assign({name: 'the circle around the point'}, input.lost)}]};
function nothing() {
	return new Proxy(function () {}, {get: function (t, k) {
		return k === 'evaluate' ? function (done) { asked += 1; done(fc, null); } : nothing();
	}, apply: nothing});
}
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(path.join(input.lib, f), 'utf8'), {filename: f}); });
var mo = MonitorEO, s = mo.spec({ref: input.ref, period: ['2022-06-01', '2022-08-31'], metric: 'mean'});
eval(input.functions + '; global.partWarnings = partWarnings;');
Promise.all([[38, 100], [90, 100], [0, 100]].map(function (n) {
	return partWarnings(s, {count: n[0], total_count: n[1]}, ee.FeatureCollection([]), 30, 'EPSG:32628');
})).then(function (out) { console.log(JSON.stringify({out: out, asked: asked})); });
"""


@node
def test_the_value_of_the_field_app_has_its_warning():
	from test_campo import WWW, app_function, read
	app = read(WWW, 'app.js')
	run = subprocess.run(['node', '-e', FIELD], input=json.dumps({
		'lib': os.path.join(WWW, 'lib'), 'lost': WATER, 'ref': variable.entry_of(_spec())['ref'],
		'functions': app_function(app, 'noted') + app_function(app, 'partWarnings')}), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	(text,), whole, none = got['out']
	assert 'data only on 38% of the circle around the point' in text and 'The water filter removes 61%' in text
	assert whole == none == [] and got['asked'] == 1  # another request only with a value of a part of the circle
	assert "'the circle around the point'" in app_function(app, 'circleOf')
