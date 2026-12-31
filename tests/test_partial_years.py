"""The steps that see only part of their region, or nothing of it, and Landsat 7 only where it is needed (issue 485, the daily
check of 30 December 2026), without Earth Engine: the LSWI of the woods of the Sierra de Baza in July and August, whose 2008
has one image of Landsat 5 over half of them and whose 2011 has none."""
import datetime as dt
import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import cli, coverage, services, timeseries, variable as variables, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
SEASON = ['07-01', '08-31']
PERIOD = ('2005-01-01', '2016-12-31')
# the values of Earth Engine (30 December 2026); 2008 sees 49 % of the woods; 2011 and 2012, nothing
BAZA = {2005: (.0640, 1), 2006: (.0633, 1), 2007: (.0721, 1), 2008: (.0806, .49), 2009: (.0721, 1), 2010: (.0819, 1),
        2011: (None, 0), 2012: (None, 0), 2013: (.0783, 1), 2014: (.0621, 1), 2015: (.0592, 1), 2016: (.0499, 1)}
ROWS = [{'region': 'Baza', 'date': f'{y}-07-01', 'value': v, 'coverage': c, 'n_pixels': 100, 'n_images': 0 if not c else
         1 if y == 2008 else 6} for y, (v, c) in BAZA.items()]


def _step(y):
	return f'{y}-07-01', f'{y}-09-01'


STEPS = [_step(y) for y in BAZA]


def _spec(index='LSWI', sensor='Landsat', metric='median', period=PERIOD, season=SEASON, **more):
	return services.make_spec(index, sensor, *period, metric=metric, season=season, **more)


def _seen(rows=ROWS, spec=None, steps=STEPS, step='annual', **more):
	"""(the rows, partial_steps, the text of the warnings) of coverage.seen_in_part."""
	with warnings.catch_warnings(record=True) as found:
		warnings.simplefilter('always')
		out, part = coverage.seen_in_part(spec or _spec(), rows, steps, step, today=dt.date(2026, 12, 30), **more)
	return out, part, ' '.join(str(w.message) for w in found)


def _values(rows):
	return {r['date'][:4]: r['value'] for r in rows}


# the steps in part ----------------------------------------------------------------------------------------------------

def test_a_year_that_sees_half_of_the_region_is_left_out():
	rows, part, text = _seen()
	assert _values(rows)['2008'] is None and _values(rows)['2007'] == .0721
	assert ROWS[3]['value'] == .0806  # the rows given are not changed
	assert [(p['label'], p['coverage'], p['n_images'], p['left_out']) for p in part] == [
		('2008', .49, 1, True), ('2011', 0, 0, True), ('2012', 0, 0, True)]
	assert '1 of the 12 steps of LSWI (Landsat) has data on less than 80% of the region (of what its best step sees): 2008 (49%)' in text
	assert 'so it is left out (min_coverage: another fraction, of all the pixels, or 0 to keep them all)' in text


def test_the_other_coverages():
	rows, part, text = _seen(min_coverage=0)
	assert rows is ROWS and part == [] and text == ''
	rows, part, _ = _seen(min_coverage=0.4)
	assert _values(rows)['2008'] == .0806 and [p['label'] for p in part] == ['2011', '2012']
	rows, part, text = _seen(left_out=False)  # the time series: only the warning
	assert part[0]['left_out'] is False and 'do not compare it with the others' in text
	# only the point of the year named is hollow, whatever its coverage; the rows given stay as they were
	assert [r['date'][:4] for r in rows if r.get('low_coverage')] == ['2008'] and not any('low_coverage' in r for r in ROWS)
	assert _values(rows) == _values(ROWS) and [r['date'][:4] for r in rows if timeseries.hollow(r)] == ['2008']
	with pytest.raises(ValueError, match='from 0 to 1'):
		_seen(min_coverage=50)


def test_the_coverage_is_compared_with_the_best_step():
	"""A box half in the sea: no step sees more than half of it, and that is no reason to leave them all out."""
	half = [dict(r, coverage=r['coverage'] / 2) for r in ROWS]
	rows, part, text = _seen(half)
	assert [y for y, v in _values(rows).items() if v is None] == ['2008', '2011', '2012'] and part[0]['coverage'] == .245
	assert 'No step of LSWI (Landsat) has data on more than 50% of Baza' in text
	rows, _, _ = _seen(half, min_coverage=.8)  # a number is a fraction of all the pixels
	assert not any(_values(rows).values())
	# each region with its own best step
	rows, part, _ = _seen(ROWS + [dict(r, region='sea', coverage=.3, value=.1, n_images=6) for r in ROWS])
	assert {p['region'] for p in part} == {'Baza'} and all(r['value'] == .1 for r in rows if r['region'] == 'sea')


@pytest.mark.parametrize('index, sensor, metric, stat', [('SMOD', 'Modis', 'melt', 'mean'), ('BURNDATE', 'Modis', 'min', 'mean'),
                                                         ('LSWI', 'Landsat', 'median', 'count')])
def test_a_mask_that_is_a_result_is_not_a_gap(index, sensor, metric, stat):
	"""No melt-out day where no snow fell, no burn date where nothing burned: the step stays, with the warning."""
	rows, part, text = _seen(spec=_spec(index, sensor, metric, season=None if index == 'BURNDATE' else SEASON), stat=stat,
	                         rows=[dict(r, n_images=6) for r in ROWS])
	assert _values(rows)['2008'] == .0806 and part and 'not left out, because here a pixel without data may be a result' in text


def test_the_count_of_images_and_the_fixed_layers_have_no_steps_in_part():
	assert _seen(spec=_spec(metric='count')) == (ROWS, [], '')


# the steps without images ---------------------------------------------------------------------------------------------

def test_the_years_without_images_are_named():
	"""2011, inside the dates of Landsat 5, has no image over Baza; 2012 falls between Landsat 5 and 8: both are named."""
	images = {r['date']: r['n_images'] for r in ROWS}
	found = coverage.thin(_spec(), STEPS, images)
	assert [a[:4] for a, _ in found] == ['2011', '2012'] and found[_step(2011)] == coverage.NO_IMAGES
	with pytest.warns(coverage.GapWarning) as got:
		coverage.thin_warning(_spec(), found, True)
	text = ' '.join(str(w.message) for w in got)
	assert 'has no images over the region in 1 step, which has no value: 2011-07-01 to 2011-08-31' in text
	assert '2012-07-01 to 2012-08-31' in text and '(quality landsat7: "fill")' in text
	# with the images of Landsat 7 already there, no advice to add them
	assert 'fill' not in ' '.join(coverage.thin_warning(_spec(quality={'landsat7': True}), {_step(2011): coverage.NO_IMAGES}, True) or '')


def test_a_step_after_today_is_no_gap():
	step = ('2027-07-01', '2027-09-01')
	assert coverage.thin(_spec(period=('2005-01-01', '2027-12-31')), [step], {'2027-07-01': 0}, dt.date(2026, 12, 30)) == {}


# the analyses ---------------------------------------------------------------------------------------------------------

class _Regions:
	def serialize(self):
		return '"regions"'

	def map(self, f):
		return self


@pytest.fixture
def fake(monkeypatch):
	"""The services with the rows of Baza instead of Earth Engine, which would be asked for the satellites alone."""
	asked = []

	def series(spec, regions, step, metric, stat, scale, progress=None, steps=None, common=None, **kw):
		asked.append(common)
		return [dict(r) for r in ROWS if steps is None or r['date'] in dict(steps)], 30
	monkeypatch.setattr(timeseries, 'series', series)
	monkeypatch.setattr(services.areas, 'region', lambda r: _Regions())
	monkeypatch.setattr(timeseries, 'auto_scale', lambda *a: 30)
	monkeypatch.setattr(variables, 'satellites', lambda spec, region, steps: [
		{'Landsat 5': 1} if a.startswith('2008') else {} for _, a, _ in steps])
	return asked


ARGS = ({'wdpa_id': 349461}, 'LSWI', 'Landsat', *PERIOD)
SAME = {'metric': 'median', 'season': SEASON}


def _run(service, *args, **more):
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		return service(*ARGS, *args, **dict(SAME, **more))


def test_the_anomalies_have_no_z_for_the_year_in_part(fake):
	res = _run(services.anomalies, step='annual')
	z = {r['date'][:4]: r['z'] for r in res['rows']}
	assert z['2008'] is None and z['2016'] < -1.5 and res['partial_steps'][0]['satellites'] == ['Landsat 5']
	assert any('2008 (49%)' in w for w in res['warnings']) and any('2011-07-01' in w for w in res['warnings'])
	kept = _run(services.anomalies, step='annual', min_coverage=0)
	assert next(r['z'] for r in kept['rows'] if r['date'].startswith('2008')) > 0 and not kept.get('partial_steps')


def test_the_trends_the_comparisons_and_the_series(fake):
	res = _run(services.trend_table)
	assert res['rows'][0]['n'] == 9 and _run(services.trend_table, min_coverage=0)['rows'][0]['n'] == 10
	assert [p['label'] for p in res['partial_steps']] == ['2008', '2011', '2012']
	res = services.compare_series(ARGS[0], 'LSWI', 'Landsat', '2005-01-01', '2010-12-31', '2011-01-01', '2016-12-31', 'annual', **SAME)
	assert (res['profile'][0]['n_reference'], res['profile'][0]['n_other']) == (5, 4)
	assert [p['label'] for p in res['partial_steps']] == ['2008', '2011', '2012']
	res = _run(services.time_series, step='annual')
	assert _values(res['rows'])['2008'] == .0806 and any('do not compare it with the others' in w for w in res['warnings'])


def test_the_command_line_has_the_options(monkeypatch, fake, capsys):
	base = ['LSWI', '--sensor', 'Landsat', '--region', '{"wdpa_id": 349461}', '--start', PERIOD[0], '--end', PERIOD[1],
	        '--metric', 'median', '--season', *SEASON, '--step', 'annual']
	got = {}
	for name in ('anomalies', 'trend_table'):
		service = getattr(services, name)
		monkeypatch.setattr(services, name, lambda *a, service=service, **k: got.update(k) or service(*a, **dict(k, quality=None)))
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'project')
	for cmd in ('anomalies', 'trend'):
		got.clear()
		with warnings.catch_warnings():
			warnings.simplefilter('ignore')
			monkeypatch.setattr('sys.argv', ['monitoreo', cmd, *base, '--min-coverage', '0', '--landsat7-fill', '--common-pixels'])
			try:
				cli.main()
			except SystemExit as e:
				assert not e.code, e
		assert got['min_coverage'] == 0 and got['common_pixels'] is True and got['quality']['landsat7'] == 'fill', cmd


# common pixels --------------------------------------------------------------------------------------------------------

def test_the_common_pixels_need_the_mean_and_a_reference(fake):
	_run(services.anomalies, step='annual', common_pixels=True)
	assert fake[-1]['part_of'] and len(next(iter(fake[-1]['reference'].values()))) == 12
	_run(services.anomalies, step='annual')
	assert fake[-1] is None
	with pytest.raises(ValueError, match='common_pixels compares the mean'):
		_run(services.anomalies, step='annual', stat='median', common_pixels=True)
	with pytest.raises(ValueError, match='needs steps of 16 days, a month or a year'):
		timeseries.check_common(True, 'mean', 'mean', 'daily')
	with pytest.raises(ValueError, match='the reference has no step of the part of the year'):
		timeseries.common_reference({}, [('2020-01-01', '2020-02-01'), ('2020-02-01', '2020-03-01')],
		                            [('2020-01-01', '2020-02-01')], {'2020-01-01': 1, '2020-02-01': 2})


# Landsat 7 only where it is needed ------------------------------------------------------------------------------------

def test_landsat_7_fills_only_the_steps_that_the_others_do_not_see(monkeypatch):
	"""2008 (49 to 100 %) and 2012 (between Landsat 5 and 8) take Landsat 7; 2011 too, with its 18 %, which the analyses then
	leave out; the others do not. Earth Engine is asked for them once."""
	asked = []

	def series(spec, regions, step, metric, stat, steps=None, coverage=False, **kw):
		seven = spec['quality'].get('landsat7')
		asked.append(len(steps))
		full = {'2008': 1, '2011': .18, '2012': 1}
		return [{'region': 'Baza', 'date': a, 'value': 1, 'n_images': 2 if seven else BAZA[int(a[:4])][1] and 1,
		         'coverage': full.get(a[:4], 1) if seven else BAZA[int(a[:4])][1]} for a, _ in steps], 30
	monkeypatch.setattr(timeseries, 'series', series)
	monkeypatch.setattr(variables.ee, 'FeatureCollection', _Regions)
	monkeypatch.setattr(variables, '_filled', {})
	spec = _spec(quality={'landsat7': 'fill'})
	with pytest.warns(coverage.DataDatesWarning, match=r'2008 \(49% to 100%\), 2011 \(0% to 18%\), 2012') as found:
		assert variables.filled(spec, _Regions(), STEPS, 'annual') == [list(_step(y)) for y in (2008, 2011, 2012)]
	assert asked == [12, 3] and len(found) == 1
	assert variables.filled(spec, _Regions(), STEPS, 'annual') and asked == [12, 3]
	assert variables.filled(_spec(quality={'landsat7': 'gap'}), _Regions(), STEPS, 'annual') is None  # "gap", as it was


def test_the_days_of_landsat_7_in_the_collection():
	from monitoreo import sensors
	assert sensors.filled_spans([['2012-07-01', '2012-09-01'], ['2008-01-01', '2008-02-01'], ['2008-02-01', '2008-03-01']],
	                            '2003-05-31') == [('2008-01-01', '2008-03-01'), ('2012-07-01', '2012-09-01')]
	assert sensors.filled_spans([['2003-01-01', '2004-01-01']], '2003-05-31') == [('2003-05-31', '2004-01-01')]
	assert [sensors.landsat7_mode({'landsat7': v}) for v in ('fill', 'FILL ', 'gap', True, False)][:4] == ['fill', 'fill', 'gap', 'all']
	with pytest.raises(ValueError, match='landsat7'):
		_spec(quality={'landsat7': 'fil'})


# the app and the Spanish ----------------------------------------------------------------------------------------------

@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_app_leaves_out_the_same_steps():
	"""mo.seenInPart gives the rows, the steps in part and the warnings of the package."""
	cases, expected = [], []
	half = [dict(r, coverage=r['coverage'] / 2) for r in ROWS]
	both = ROWS + [dict(r, region='b', coverage=min(1, r['coverage'] + .3)) for r in ROWS]
	for rows in (ROWS, half, both):
		for least in (None, 0, .4, .8, 1):
			for left in (True, False):
				for index, sensor, metric in (('LSWI', 'Landsat', 'median'), ('SMOD', 'Modis', 'melt'), ('NDVI', 'Sentinel-2', 'mean')):
					spec = _spec(index, sensor, metric, period=PERIOD if sensor != 'Sentinel-2' else ('2017-01-01', '2025-12-31'))
					with coverage.collect() as notes, warnings.catch_warnings():
						warnings.simplefilter('ignore')
						out, part = coverage.seen_in_part(spec, rows, STEPS, 'annual', least, 'mean', left, today=dt.date(2026, 12, 30))
					expected.append([[r['value'] for r in out], part, list(notes.warnings)])
					cases.append({'ref': variables.entry_of(spec)['ref'], 'metric': metric, 'period': list(spec['period']), 'rows': rows,
					              'least': least, 'left': left})
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, given = JSON.parse(fs.readFileSync(0, "utf8"));'
	        'process.stdout.write(JSON.stringify(given.cases.map(function (c) {'
	        "var s = mo.spec({ref: c.ref, period: c.period, metric: c.metric, season: ['07-01', '08-31']}); mo.resetNotes();"
	        "var x = mo.seenInPart(s, c.rows, given.steps, 'annual', c.least, 'mean', c.left, '2026-12-30');"
	        'return [x.rows.map(function (r) { return r.value; }), x.partial, mo.notes().warnings]; })));')
	run = subprocess.run(['node', '-e', code], input=json.dumps({'cases': cases, 'steps': STEPS}), capture_output=True, text=True,
	                     cwd=GEE, timeout=60)
	assert run.returncode == 0, run.stderr[-2000:]
	for case, js, py in zip(cases, json.loads(run.stdout), expected):
		assert js == py, (case['ref'], case['least'], case['left'])


def test_the_warnings_in_spanish():
	for more in ({}, {'left_out': False}, {'min_coverage': .6}):
		text = _seen(**more)[2]
		es = warnings_es.spanish(text)
		assert es != text and 'steps' not in es


def test_the_warning_says_when_most_steps_are_left_out():
	assert 'more than half' not in _seen()[2]
	text = _seen([dict(r, coverage=r['coverage'] / 2) for r in ROWS], min_coverage=.8)[2]
	assert 'That is more than half of the steps with a value' in text
	assert 'Son más de la mitad de los pasos con valor' in warnings_es.spanish(text)
	assert references_ids(common_pixels=True) - references_ids() == {'jones1994'}


def references_ids(**more):
	from monitoreo import references
	cited = references.cite('anomalies', dict(index='NDVI', sensor='Landsat', start='2000-01-01', end='2020-12-31', **more))
	return {r['id'] for r in cited['references']}


def test_two_features_of_the_same_name_have_their_own_best_step():
	small = [dict(r, coverage=.5 * r['coverage']) for r in ROWS]
	rows, part, text = _seen([r for pair in zip(ROWS, small) for r in pair])
	assert [r['value'] is None for r in rows[::2]] == [r['value'] is None for r in rows[1::2]]
	assert {p['region'] for p in part} == {'Baza', 'Baza (2)'} and 'some of the regions' in text


def test_a_region_without_data_in_a_step_is_named():
	other = [dict(r, region='B', **({'value': None, 'coverage': 0} if r['date'][:4] == '2009' else {})) for r in ROWS]
	_, part, text = _seen(ROWS + other)
	assert 'has no data over some of the regions in 1 step, which has no value: 2009 (B). There are no images' in text
	assert 'no tiene datos en alguna de las regiones en 1 paso' in warnings_es.spanish(
		[t for t in text.split('LSWI (Landsat)') if '2009 (B)' in t] and 'LSWI (Landsat)' + text.split('LSWI (Landsat)')[-1])


def test_the_months_left_without_any_year():
	rows = [{'region': 'a', 'date': f'{y}-{m:02d}-01', 'value': .3, 'coverage': .2 if m < 3 else 1, 'n_images': 3}
	        for y in range(2015, 2020) for m in range(1, 13)]
	spec = _spec('NDVI', 'Sentinel-2', 'mean', ('2015-01-01', '2019-12-31'), None)
	text = _seen(rows, spec, [(r['date'], services.timeseries.bins(spec, 'monthly')[i][1]) for i, r in enumerate(rows)], 'monthly')[2]
	assert 'No year is left of months 01, 02.' in text and 'No queda ningún año de los meses 01, 02.' in warnings_es.spanish(text)


def test_the_water_of_each_image_is_a_result():
	assert coverage.masks_are_data(_spec('Chl-a', 'Sentinel-2', 'mean', ('2018-01-01', '2024-12-31')))
	assert not coverage.masks_are_data(_spec('NDCI', 'Sentinel-2', 'mean', ('2018-01-01', '2024-12-31')))


FIRE = {2012: .60, 2013: .61, 2014: .59, 2015: .60, 2016: .61, 2017: .30, 2018: .45, 2019: .52, 2020: .55}


def _recovery(without=()):
	from monitoreo import recovery
	return recovery.of_series([{'date': f'{y}-07-01', 'value': None if y in without else v} for y, v in FIRE.items()], 'annual',
	                          dt.date(2016, 10, 1), 3, season=['07-01', '08-31'])


def test_the_recovery_does_not_invent_the_first_year_after_the_event():
	"""Without the value of 2017 the impact is not that of the interpolation between 2016 and 2018."""
	assert _recovery()['impact_pct'] == -50
	m = _recovery([2017])
	assert m.get('impact') is None and m['anomalies']['z_min_first_year'] is None
	assert any('no values in the first year after the event' in n for n in m['notes'])
	assert _recovery([2015])['reference']['median'] == pytest.approx(.6)  # of 2014 and 2016, not of a filled 2015
	assert any('only 2 values' in n for n in _recovery([2015])['notes'])


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_recovery_of_the_app_does_not_invent_it_either():
	from monitoreo import recovery
	cases = [[2017], [2015], [2015, 2018], []]
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, given = JSON.parse(fs.readFileSync(0, "utf8"));'
	        'process.stdout.write(JSON.stringify(given.map(function (rows) { return mo.recoveryClean(mo.ofSeries(rows,'
	        "'annual', '2016-10-01', 3, null, true, ['07-01', '08-31'])); })));")
	given = [[{'date': f'{y}-07-01', 'value': None if y in c else v} for y, v in FIRE.items()] for c in cases]
	run = subprocess.run(['node', '-e', code], input=json.dumps(given), capture_output=True, text=True, cwd=GEE, timeout=60)
	assert run.returncode == 0, run.stderr[-2000:]
	for c, js in zip(cases, json.loads(run.stdout)):
		py = json.loads(json.dumps(recovery.clean(_recovery(c)), default=str))
		assert {k: js.get(k) for k in py} == py, c


def test_a_single_step_is_compared_with_the_whole_region(monkeypatch):
	def series(spec, regions, step, metric, stat, steps=None, coverage=False, **kw):
		c = .6 if (spec.get('quality') or {}).get('landsat7') else .5
		return [{'region': 'r', 'date': a, 'value': 1, 'coverage': c, 'n_images': 6} for a, _ in steps], 30
	monkeypatch.setattr(services.timeseries, 'series', series)
	monkeypatch.setattr(variables, '_filled', {})

	class Regions(services.ee.FeatureCollection):
		def __init__(self):
			pass

		def serialize(self):
			return 'r'
	spec = _spec(period=('2008-07-01', '2008-08-31'), season=None, quality={'landsat7': 'fill'})
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		assert variables.filled(spec, Regions()) == [['2008-07-01', '2008-09-01']]


def test_the_mcp_answer_cuts_a_long_list_of_steps():
	mcp_server = pytest.importorskip('monitoreo.mcp_server')
	out = {}
	mcp_server._notes(out, {'partial_steps': [{'step': str(i), 'coverage': i / 100} for i in range(70)]})
	assert len(out['partial_steps']) == mcp_server.PARTIAL_LIMIT and out['partial_steps_total'] == 70
