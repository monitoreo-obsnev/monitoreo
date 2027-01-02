"""The warnings of a result, without Earth Engine: one of each kind for all its zones, with the steps that they share and only
the differences of each one; in order of importance, with how many may change what is concluded; the same in the Earth Engine app
and in Spanish; and, in the assistant, the first ones in sight and the others folded (issue 616)."""

import asyncio
import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import assistant, coverage, services, timeseries, variable, warnings_es

GEE = os.path.join(os.path.dirname(__file__), '..', 'gee')
ZONES = {'Somiedo: 1000 to 1300 m': '1000 to 1300 m', 'Somiedo: 1300 to 1600 m': '1300 to 1600 m', 'Somiedo: ≥ 1600 m': '≥ 1600 m'}
SEASON = ('07-01', '09-15')
YEARS = range(1990, 2022)
STEPS = [(f'{y}-07-01', f'{y}-09-16') for y in YEARS]


def _spec(index='NDVI', sensor='Landsat', metric='mean', **more):
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		return services.make_spec(index, sensor, '1990-01-01', '2021-12-31', metric=metric, season=SEASON, **more)


def _rows(zone, low=(), few=(), steps=STEPS, cover=1):
	"""A series of ZONE that sees 30 % of it in the years LOW and has data only from 1 to 10 July in the years FEW."""
	return [{'region': zone, 'date': a, 'value': .5, 'n_images': 4, 'coverage': cover * (.3 if int(a[:4]) in low else 1),
	         'seen': [a, a[:4] + ('-07-10' if int(a[:4]) in few else '-09-10')]} for a, _ in steps]


def _checked(spec, rows, steps=STEPS, step='annual', left=True, least=None):
	"""The checks of a series (services._seen_in_part)."""
	coverage.aerosols_warning(spec, rows, steps)
	rows, _ = coverage.seen_in_part(spec, rows, steps, step, least, 'mean', left)
	return coverage.days_in_part(spec, rows, steps, step, left)


def _told(by_zone, names=ZONES, spec=None, **more):
	"""The warnings of the series BY_ZONE, {zone: rows}, one zone after another."""
	spec = spec or _spec()  # (with its own warnings, out of these)
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.by_zones(names):
			for rows in by_zone.values():
				_checked(spec, rows, **more)
	return notes.warnings


def test_one_warning_for_all_the_zones():
	"""The years that the three zones share are named once, and the others only in their zones."""
	a, b, c = ZONES
	told = _told({a: _rows(a, (1991, 1995)), b: _rows(b, (1991, 1995, 2001)), c: _rows(c, (1991, 1995, 2001, 2003))})
	assert len(told) == 1
	assert '2 of the 32 steps of NDVI (Landsat) have data on less than 80% of every zone' in told[0]
	assert 'Also in some zones: ' in told[0] and 'Somiedo' not in told[0]
	others = re.search(r'Also in some zones: (.*?)\. T', told[0]).group(1)
	assert others == '2001, 2003 in ≥ 1600 m; 2001 in 1300 to 1600 m'
	assert told[0].count('min_coverage') == 1  # the advice, once
	es = warnings_es.spanish(told[0])
	assert 'cada una de las zonas' in es and 'También en algunas zonas' in es and ' in ' not in es


def test_the_zones_that_share_no_step():
	a, b, c = ZONES
	told = _told({a: _rows(a, (1991,)), b: _rows(b, (1995,)), c: _rows(c)})
	assert len(told) == 1 and '2 of the 32 steps' in told[0] and 'some of the zones' in told[0] and 'By zones: ' in told[0]
	assert 'Por zonas: ' in warnings_es.spanish(told[0])


def test_the_days_of_all_the_zones():
	a, b, c = ZONES
	told = _told({a: _rows(a, few=(1991, 1995)), b: _rows(b, few=(1991, 1995, 2001)), c: _rows(c, few=(1991, 1995))})
	assert len(told) == 1 and 'on only a part of their seasons in all the zones' in told[0]
	assert 'season 2001 in 1300 to 1600 m' in told[0] or '2001 in 1300 to 1600 m' in told[0]
	assert told[0].count('1991-07-01 to 1991-07-10') == 1


def test_a_region_says_what_it_said():
	"""Without zones, or with only one, the warnings do not speak of zones."""
	a = list(ZONES)[0]
	rows = {a: _rows(a, (1991,), (1995,))}
	alone = _told(rows, {})
	assert alone == _told(rows, {a: ZONES[a]}) and len(alone) == 2 and not any('zone' in w for w in alone)


def test_an_error_leaves_no_zone_behind():
	"""A table that fails has no result: what its zones found is not said, and the next checks are those of a region."""
	a = list(ZONES)[0]
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with pytest.raises(ValueError, match='stopped'), coverage.by_zones(ZONES):
			_checked(_spec(), _rows(a, (1991,)))
			raise ValueError('stopped')
		assert notes.zones is None
		_checked(_spec(), _rows(a, (1995,)))
	told = [w for w in notes.warnings if 'Landsat 5' not in w]
	assert len(told) == 1 and '1995' in told[0] and 'zone' not in told[0]


def _random_cases():
	"""Series of several zones with steps seen in part, on a few days, without images or without data; by years and by months."""
	made = random.Random(616)
	out = []
	for k in range(60):
		features, labels = ('F', 'G') if k % 3 == 2 else ('F',), [f'z{i}' for i in range(made.choice((2, 3, 9)))]
		names = {f'{f}: {z}': z if len(features) == 1 else f'{f}: {z}' for z in labels for f in features}
		step = 'monthly' if k % 4 == 3 else 'annual'
		steps = STEPS if step == 'annual' else [(f'{y}-{m:02}-01', f'{y}-{m + 1:02}-01') for y in range(2014, 2020) for m in (7, 8, 9)]
		common = set(made.sample([a for a, _ in steps], made.choice((0, 2, 8))))
		rows = []
		for z in names:
			if made.random() < .1:
				continue
			top, few = made.choice((1, 1, .9, .45)), made.choice((0, .05, .3))
			for a, b in steps:
				n = 0 if made.random() < .03 else made.randint(1, 9)
				cover = 0 if not n else round(top * (made.uniform(0, .7) if a in common or made.random() < few else made.uniform(.85, 1)), 4)
				if n and made.random() < .02:
					cover = 0
				r = {'region': z, 'date': a, 'value': made.random() if cover else None, 'n_images': n, 'coverage': cover}
				if cover and step == 'annual':
					r['seen'] = [a, a[:8] + '09' if made.random() < few else a[:4] + '-09-1' + str(made.randint(0, 5))]
				rows.append(r)
		calls = [[r for r in rows if r['region'].endswith(f': {z}')] for z in labels]  # one for each zone, of all the regions with it
		out.append({'names': names, 'calls': [c for c in calls if c], 'step': step, 'steps': steps, 'left': k % 3 > 0, 'least': made.choice((None, None, .6))})
	return out


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_app_says_the_same():
	cases, spec = _random_cases(), _spec()
	expected = []
	for c in cases:
		expected.append(_told(dict(enumerate(c['calls'])), c['names'], spec, steps=c['steps'], step=c['step'], left=c['left'], least=c['least']))
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, given = JSON.parse(fs.readFileSync(0, "utf8"));'
	        'process.stdout.write(JSON.stringify({first: [mo.FIRST, mo.LAST], told: given.cases.map(function (c) {'
	        "var s = mo.spec({ref: given.ref, period: ['1990-01-01', '2021-12-31'], metric: 'mean', season: given.season}); mo.resetNotes();"
	        'var noted = mo.notes(); mo.byZones(noted, c.names);'
	        'c.calls.forEach(function (rows) { s.seenDates = {};'
	        "  rows.forEach(function (r) { if (r.seen) s.seenDates[r.region + '|' + r.date] = r.seen; delete r.seen; });"
	        "  mo.seenInPart(s, rows, c.steps, c.step, c.least, 'mean', c.left, '2026-12-30'); });"
	        'mo.zonesDone(noted); return noted.warnings.slice(); })}));')
	run = subprocess.run(['node', '-e', code], input=json.dumps({
		'cases': cases, 'ref': variable.entry_of(spec)['ref'], 'season': SEASON}), capture_output=True, text=True, cwd=GEE, timeout=60)
	assert run.returncode == 0, run.stderr[-2000:]
	out = json.loads(run.stdout)
	assert out['first'] == [[c.__name__[:-len('Warning')] for c in k] for k in (coverage.FIRST, coverage.LAST)]
	kinds = set()
	for k, (js, py) in enumerate(zip(out['told'], expected)):
		assert js == py, k
		for w in py:
			es = warnings_es.spanish(w)
			assert es and not re.search(r'\b(zones?|steps|more|which|and)\b', re.sub(r'\(.*?\)', '', es)), es
			assert (' half of the steps' in w) == ('más de la mitad de los pasos' in es), es  # no sentence lost
			kinds.add(' '.join(re.sub(r'[\d.,%]+', '', w).split()[:14]))
	assert len(kinds) >= 5  # seen in part, on a few days, without data, never whole, aerosols


def test_a_filtered_sum_of_the_zones():
	spec = services.make_spec('NDVI', 'Modis', '2019-01-01', '2020-12-31', metric='sum')
	steps = [('2019-01-01', '2020-01-01'), ('2020-01-01', '2021-01-01')]
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.by_zones(ZONES):
			for i, z in enumerate(ZONES):
				coverage.mark_partial(spec, [{'region': z, 'date': a, 'value': 1, 'observed': .5 if k <= i else 1}
				                             for k, (a, _) in enumerate(steps)], steps, (), True)
	told = [w for w in notes.warnings if w.startswith('The sum of')]
	assert len(told) == 1 and ' in some zones (50% ' in told[0] and 'en algunas zonas' in warnings_es.spanish(told[0])


def _several():
	"""Two regions with the same two zones."""
	return {f'{f}: {z}': f'{f}: {z}' for z in ('Trees', 'Bare') for f in ('Somiedo', 'Teide')}


def test_several_regions_by_zones():
	"""What is said of a zone is that of the one of its region, also in Spanish."""
	half = set(range(1990, 2010))
	told = _told({'Trees': _rows('Somiedo: Trees', (2005,)) + _rows('Teide: Trees', half), 'Bare': _rows('Somiedo: Bare') + _rows('Teide: Bare')}, _several())
	assert len(told) == 1 and ' In Teide: Trees: that is more than half of the steps' in told[0]
	assert ' En Teide: Trees: son más de la mitad de los pasos' in warnings_es.spanish(told[0])


def test_every_zone_of_several_regions():
	names, steps = _several(), [(f'{y}-{m:02}-01', f'{y}-{m + 1:02}-01') for y in range(2014, 2020) for m in (1, 7, 8)]
	rows = {z: [r for n in names if n.endswith(z) for r in _rows(n, steps=steps)] for z in ('Trees', 'Bare')}
	for r in rows['Trees'] + rows['Bare']:
		r['coverage'] = .3 if r['date'][5:7] == '01' else 1
	told = _told(rows, names, steps=steps, step='monthly')
	assert 'of every zone' in told[0] and told[0].count('No year is left of month 01.') == 1
	spec, years = services.make_spec('NDVI', 'Modis', '2019-01-01', '2020-12-31', metric='sum'), [('2019-01-01', '2020-01-01')]
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.by_zones(names):
			for z in ('Trees', 'Bare'):
				coverage.mark_partial(spec, [{'region': n, 'date': '2019-01-01', 'value': 1, 'observed': .5} for n in names if n.endswith(z)], years, (), True)
	assert len(notes.warnings) == 1 and 'a part of its images (50% ' in notes.warnings[0]


def test_the_gaps_of_the_collection_once():
	"""A zone without a value in a year with a gap does not repeat the warning."""
	spec = services.make_spec('NDVI', 'Modis', '2001-01-01', '2020-12-31')
	steps = [(f'{y}-01-01', f'{y + 1}-01-01') for y in range(2001, 2021)]
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.by_zones(ZONES):
			for i, z in enumerate(ZONES):
				coverage.mark_partial(spec, [{'region': z, 'date': a, 'value': None if i and a[:4] == '2008' else 1, 'coverage': 1,
				                              'n_images': 5 if a[:4] in ('2003', '2008') else 23} for a, _ in steps], steps, (), True)
	assert len(notes.warnings) == 1 and '2003-01-01' in notes.warnings[0] and '2008-01-01' in notes.warnings[0]


def test_the_steps_without_images_of_some_zones():
	spec = _spec()
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.by_zones(ZONES):
			for i, z in enumerate(ZONES):
				coverage.thin_warning(spec, {STEPS[5]: coverage.NO_IMAGES} if i else {}, True)
	assert len(notes.warnings) == 1 and 'has no images over some of the zones in 1 step,' in notes.warnings[0]
	assert 'no tiene imágenes de alguna de las zonas en 1 paso' in warnings_es.spanish(notes.warnings[0])


def test_the_tide_of_the_zones():
	from monitoreo import tides
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.by_zones(ZONES):
			for z in ZONES:
				_, found = tides.years([{'region': z, 'date': f'{y}-07-0{d}', 'value': .5, 'coverage': 1, 'n_images': 1} for y in range(2018, 2022)
				                        for d in (1, 5)], [(y, *map(dt.date.fromisoformat, (f'{y}-07-01', f'{y}-09-16'))) for y in range(2018, 2022)], .05, ())
				coverage._tell(services._tide_not_taken, found=found, rows=[])
	assert len(notes.warnings) == 1 and all(z in notes.warnings[0] for z in ZONES.values()) and 'Somiedo' not in notes.warnings[0]


def test_few_pixels_of_the_zones():
	spec = services.make_spec('TMEAN', 'ERA5-Land', '2001-01-01', '2004-12-31')
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.by_zones(ZONES):
			for n, z in enumerate(ZONES, 2):
				coverage._tell(timeseries._few_pixels_warning, spec=spec, scale=11132, rows=[
					{'region': z, 'date': '2001-01-01', 'value': 1, 'n_pixels': n}, {'region': 'another', 'date': '2001-01-01', 'value': 1, 'n_pixels': 1}])
	assert len(notes.warnings) == 1 and 'another' not in notes.warnings[0] and all(z in notes.warnings[0] for z in ZONES.values())


# the order ------------------------------------------------------------------------------------------------------------

def test_the_order():
	kinds = {'scan lines': coverage.Landsat7Warning, 'days': coverage.DaysInPartWarning, 'mean and median': coverage.MetricWarning,
	         'coverage': coverage.PartialCoverageWarning, 'ar1': coverage.AutocorrelationWarning}
	assert coverage.in_order(list(kinds) + ['unknown'], kinds) == (['ar1', 'mean and median', 'days', 'coverage', 'unknown', 'scan lines'], 2)
	assert coverage.in_order([], {}) == ([], 0)
	assert not set(coverage.FIRST) & set(coverage.LAST)


def test_the_answer_has_them_in_order():
	@services._cited
	def area_by_class(region, variable=None, sensor=None, start=None, end=None, **source):
		for text, kind in (('of Landsat 7', coverage.Landsat7Warning), ('of the days', coverage.DaysInPartWarning),
		                   ('of the test', coverage.AutocorrelationWarning)):
			coverage._warn(text, kind)
		return {'rows': []}
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		out = area_by_class({'bbox': [-6.2, 43, -6.1, 43.1]}, 'NDVI', 'Modis', '2001-01-01', '2020-12-31')
	assert out['warnings'] == ['of the test', 'of the days', 'of Landsat 7'] and out['main_warnings'] == 1


# the assistant --------------------------------------------------------------------------------------------------------

def test_the_assistant_folds_the_rest():
	told = ['the test', 'the metric', 'the days', 'Landsat 7']
	events = assistant.warning_events(told, told[:2], 3)
	assert [e['type'] for e in events] == ['data_warning', 'data_warning', 'more_warnings']
	assert events[0]['text'] == 'Result 3: the test'
	more = events[2]
	assert more['text'] == 'Result 3: 2 more warnings about the data' and more['text_es'] == 'Resultado 3: 2 avisos más sobre los datos'
	assert [w['text'] for w in more['items']] == told[2:]
	text = assistant.warnings_text(told, told[:2])
	assert text.index('must tell') < text.index('the metric') < text.index('folds 2 more') < text.index('the days')
	# none may change what is concluded: the first one in sight
	events = assistant.warning_events(told[2:], (), 3, of_map=True)
	assert [e['text'] for e in events] == ['Result 3, map: the days', 'Result 3, map: 1 more warning about the data']
	assert events[1]['text_es'] == 'Resultado 3, mapa: 1 aviso más sobre los datos'
	assert assistant.warning_events([]) == [] and len(assistant.warning_events(['one'])) == 1


def test_the_assistant_with_the_warnings_of_a_result(monkeypatch):
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)
	monkeypatch.setattr(assistant, '_log', lambda entry: None)

	class Series(assistant.Assistant):
		async def call(self, name, args):
			return None, [json.dumps({'rows': [], 'title': 'NDVI', 'warnings': ['main', 'second', 'third'], 'main_warnings': 1})], []
	a = Series({**assistant.DEFAULTS, 'project': 'p'})
	a.tools = a.tools_big = assistant.model_tools([{'name': 'time_series', 'description': '', 'inputSchema': {'type': 'object', 'properties': {
		'region': {'type': 'object'}, **{k: {'type': 'string'} for k in ('variable', 'sensor', 'start', 'end', 'step')}}}}])

	async def run():
		return [e async for e in a.run_tool({'name': 'time_series', 'arguments': {
			'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2001-01-01',
			'end': '2020-12-31', 'step': 'annual'}})]
	events = asyncio.run(run())
	assert [e['text'] for e in events if e['type'] == 'data_warning'] == ['Result 1: main']
	assert [[w['text'] for w in e['items']] for e in events if e['type'] == 'more_warnings'] == [['second', 'third']]
	assert 'folds 2 more' in a.messages[-1]['content']
