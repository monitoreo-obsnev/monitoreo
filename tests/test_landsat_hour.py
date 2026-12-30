"""The warnings of the land surface temperature of Landsat seen at other hours (coverage.hour_warning), of quality landsat7 with
it, and of the filter of aerosols that only Landsat 8 and 9 have (coverage.aerosols_warning), without Earth Engine: the package,
their Spanish and the core of the Earth Engine app."""

import json
import os
import re
import shutil
import subprocess
import warnings

import ee
import pytest

from monitoreo import catalog, coverage, references, sensors, services, timeseries, variable, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
SUMMER = ['06-15', '09-15']
LT05, LE07, LC08 = ('LANDSAT/%s/C02/T1_L2' % c for c in ('LT05', 'LE07', 'LC08'))
OLD, NEW = ['1985-01-01', '1994-12-31'], ['2015-01-01', '2024-12-31']
ALL = {'landsat7': True}
# (collection, variable or band, [periods], season, quality, [the words of the warning] or None)
HOURS = [
	('LANDSAT', 'LST', [OLD, NEW], SUMMER, None, ['1985-1994 are about 36 minutes', '2015-2024', 'false warming over the years', 'from 2013']),
	('LANDSAT', 'LST', [NEW, OLD], SUMMER, None, ['1985-1994 are about 36 minutes', 'false warming']),
	('LANDSAT', 'LST', [['1985-01-01', '2024-12-31']], None, None, ['images of 1995 are about 54', 'false warming', 'Landsat 5']),
	# no two years of 2000 to 2024 are 25 minutes apart, but the hours move with the years almost as from 1997
	('LANDSAT', 'LST', [['2000-01-01', '2024-12-31']], None, None, ['Landsat 5', 'false warming']),
	('LANDSAT', 'LST', [['2000-01-01', '2024-12-31']], SUMMER, None, ['images of 2003 are about 23', 'false warming']),
	('LANDSAT', 'LST', [['2005-01-01', '2024-12-31']], None, None, None),
	('LANDSAT', 'LST', [['2013-04-01', '2024-12-31']], None, None, None),
	# the years that differ most, 1995 and 1997, are not the trend, which goes the other way
	('LANDSAT', 'LST', [['1985-01-01', '1997-12-31']], None, None, ['1995 are about 25', 'part of the change comes']),
	('LANDSAT', 'LST', [['1984-01-01', '1996-12-31']], None, None, ['false cooling over the years']),
	('LANDSAT', 'LST', [['2000-01-01', '2024-12-31']], None, ALL, ['part of the change comes']),
	('LANDSAT', 'LST', [['2000-01-01', '2004-12-31'], NEW], SUMMER, None, ['about 18 minutes', 'false warming']),
	('LANDSAT', 'LST', [['1985-01-01', '1995-12-31'], ['1985-01-01', '2024-12-31']], SUMMER, None, ['false warming']),
	('LANDSAT', 'LST', [['1985-01-01', '1985-12-31'], ['1995-01-01', '1995-12-31']], None, None, ['false cooling']),
	('LANDSAT', 'LST', [['1984-06-01', '1994-12-31']], None, None, None),  # the same drift all along
	('LANDSAT', 'LST', [['2004-01-01', '2011-12-31'], NEW], None, None, None),
	('LANDSAT', 'LST', [['1998-01-01', '1998-12-31'], ['2020-01-01', '2020-12-31']], None, None, ['images of 1998 are about 22']),
	('LANDSAT', 'LST', [['2014-01-01', '2023-12-31']], None, ALL, ['images of 2023', 'false cooling', 'Landsat 7 after 2019']),
	('LANDSAT', 'LST', [['2014-01-01', '2023-12-31']], None, {'landsat7': 'fill'}, None),
	('LANDSAT', 'LST', [['1990-01-01', '1995-12-31'], NEW], ['12-01', '02-28'], None, ['1990-1995 are about 41', 'Landsat 5']),
	(LT05, 'ST_B6', [['1984-06-01', '2011-10-31']], None, None, ['images of 1995 are about 47', 'those of 2007']),
	(LE07, 'ST_B6', [['2005-01-01', '2023-12-31']], None, None, ['132 minutes', 'false cooling']),
	(LC08, 'ST_B10', [['2014-01-01', '2024-12-31']], None, None, None),
	('LANDSAT/LT05/C02/T2_L2', 'ST_B6', [['1995-01-01', '2008-12-31']], None, None, ['images of 1995 are about 47']),
	(LT05, 'SR_B4', [['1984-06-01', '2011-10-31']], None, None, None),
	('LANDSAT', 'NDVI', [OLD, NEW], None, None, None),
]


@pytest.mark.parametrize('col, name, periods, season, quality, words', HOURS)
def test_the_hour_of_landsat(col, name, periods, season, quality, words):
	text = coverage.drift_warning(col, name, periods, season, quality)
	assert bool(text) == bool(words), text
	for w in words or []:
		assert w in text, text
	if text:
		es = warnings_es.spanish(text)
		assert es and ('un calentamiento falso' in es) == ('false warming' in text)
		assert ('un enfriamiento falso' in es) == ('false cooling' in text)


def test_only_the_changes_and_with_its_references():
	args = {'variable': 'LST', 'sensor': 'Landsat', 'start': '1985-01-01', 'end': '2024-12-31'}
	assert services.drift_warning('trend_table', args) and services.drift_warning('time_series', args) is None
	recent = dict(args, start='2014-01-01', end='2023-12-31')  # with the quality of the call
	assert services.drift_warning('trend_table', recent) is None
	assert 'Landsat 7' in services.drift_warning('trend_table', dict(recent, quality=ALL))

	@services._cited
	def compare_series(region, variable=None, sensor=None, start=None, end=None, other_start=None, other_end=None, season=None,
	                   quality=None, **source):
		return {'rows': []}
	with pytest.warns(coverage.LandsatHourWarning, match='36 minutes'):
		out = compare_series({'bbox': [-2.5, 37, -2.3, 37.1]}, 'LST', 'Landsat', *OLD, *NEW)
	ids = {r['id'] for r in out['references']}
	assert {'gok2024', 'zhang2016', 'qiu2021'} <= ids and 'julien2021' not in ids
	assert references.get('gok2024')['doi'] == '10.5194/tc-18-5259-2024'


def test_landsat7_does_not_fill_the_lst_after_2019():
	lst, ndvi = catalog.find('LST', 'Landsat'), catalog.find('NDVI', 'Landsat')
	years = [(f'{y}-01-01', f'{y + 1}-01-01') for y in range(2000, 2026)]
	assert [a[:4] for a, _ in coverage.fillable(lst, years)] == [str(y) for y in range(2003, 2020)]
	assert [a[:4] for a, _ in coverage.fillable(ndvi, years)] == [str(y) for y in range(2003, 2025)]
	assert coverage.fillable(lst, [('2019-12-01', '2020-03-01')]) == []  # a winter with images of 2020
	for name, some in (('LST', False), ('NDVI', True)):
		spec = services.make_spec(name, 'Landsat', '2015-01-01', '2024-12-31')
		assert bool(coverage._fill_advice(spec, years[-6:-2])) is some  # 2020 to 2023


def test_fill_asks_only_for_the_steps_of_the_lst_that_it_fills(monkeypatch):
	asked = []
	monkeypatch.setattr(timeseries, 'series', lambda s, regions, step, *a, steps=None, **k: (asked.extend(steps), ([], None))[1])
	monkeypatch.setattr(coverage, 'thin', lambda *a: {})
	region = ee.FeatureCollection.__new__(ee.FeatureCollection)
	region.serialize = lambda: 'a region of this test'
	years = [(f'{y}-01-01', f'{y + 1}-01-01') for y in range(2018, 2023)]
	for name, last in (('LST', '2019'), ('NDVI', '2022')):
		asked.clear()
		spec = services.make_spec(name, 'Landsat', '2018-01-01', '2022-12-31', quality={'landsat7': 'fill'})
		with coverage.collect() as notes, warnings.catch_warnings():
			warnings.simplefilter('ignore')
			assert variable.filled(spec, region, years, 'annual') == []
		assert max(a for a, _ in asked)[:4] == last
		said = [w for w in notes.warnings if 'does not take the images of Landsat 7 after 2019-12-31' in w]
		assert len(said) == (name == 'LST') and all(warnings_es.spanish(w) for w in said)
		text = variable.landsat7_text(spec['quality'], variable.entry_of(spec))
		assert ('until 2019-12-31' in text) is (name == 'LST'), text


def test_all_of_landsat7_says_its_hour_in_the_lst():
	def text(name, end):
		with warnings.catch_warnings():
			warnings.simplefilter('ignore')
			return coverage.landsat7_warning({'period': ['2015-01-01', end], 'quality': ALL}, catalog.find(name, 'Landsat'))
	assert 'In 2023 it passed about 129 minutes earlier' in text('LST', '2024-12-31')
	assert 'In 2021 it passed about 57 minutes' in text('LST', '2021-12-31')
	assert 'minutes' not in text('LST', '2019-12-31') and 'minutes' not in text('NDVI', '2023-12-31')
	assert 'En 2021 pasaba unos 57 minutos antes' in warnings_es.spanish(text('LST', '2021-12-31'))


def _rows(old, new, region='El Ejido', years=(1985, 1995, 2015, 2025), **more):
	return [dict(region=region, date=f'{y}-06-15', value=.2, coverage=c, n_images=9, **more)
	        for a, b, c in ((*years[:2], old), (*years[2:], new)) for y in range(a, b)]


def _steps(rows):
	return sorted({(r['date'], r['date'][:4] + '-09-16') for r in rows})


def _spec(name='ALBEDO', quality=None, metric='mean', sensor='Landsat'):
	return services.make_spec(name, sensor, '1985-01-01', '2024-12-31', metric=metric, season=SUMMER, quality=quality)


both = _rows(.92, .86, 'Picos') + _rows(1, .9)
empty = [dict(r, coverage=0, n_images=0) for r in _rows(1, 1, years=(2012, 2013, 2025, 2026))]
# (the rows, the spec, the words of the warning or None)
AEROSOLS = [
	(_rows(.998, .941), {}, ['on 94% of El Ejido', '7 on 100%', '--no-aerosols']),
	(both, {}, ['on 90% of El Ejido', 'in 1 more region)']),
	(_rows(1, .98), {}, None),
	(_rows(1, .971), {}, None),  # the limit, 3 points
	(_rows(1, .969), {}, ['on 97% of El Ejido']),
	(_rows(.9, 1), {}, None),  # more images, more coverage: not the filter
	(_rows(.998, .941), {'quality': {'aerosols': False}}, None),
	(_rows(.998, .941), {'name': 'NDWI', 'quality': {'aerosols': 'auto'}}, None),
	(_rows(.998, .941), {'metric': 'count'}, None),
	(_rows(1, .98) + empty, {}, None),  # the steps without images do not count
	(_rows(1, .9, years=(1985, 1995, 2000, 2010)), {}, None),  # Landsat 5 and 7 alone
	(_rows(1, .9, years=(1985, 1995, 2000, 2010)), {'name': 'NDVI', 'sensor': 'Modis'}, None),
]


@pytest.mark.parametrize('rows, spec, words', AEROSOLS)
def test_the_filter_that_only_landsat_8_and_9_have(rows, spec, words):
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		if spec.get('sensor') == 'Modis':
			made = services.make_spec('NDVI', 'Modis', '2001-01-01', '2024-12-31')
		else:
			made = _spec(**spec)
		text = coverage.aerosols_warning(made, rows, _steps(rows))
	assert bool(text) == bool(words), text
	for w in words or []:
		assert w in text, text
	if text:
		assert text in notes.warnings and warnings_es.spanish(text)


def test_the_analyses_give_it():
	rows = _rows(1, .94)
	with pytest.warns(coverage.AerosolsFilterWarning):
		out, partial = services._seen_in_part(_spec(), rows, 'annual', None, 'mean', None, steps=_steps(rows))
	assert out == rows and partial == []
	with pytest.warns(coverage.AerosolsFilterWarning):  # also with every step kept
		services._seen_in_part(_spec(), rows, 'annual', 0, 'mean', None, steps=_steps(rows))


NODE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
process.stdout.write(JSON.stringify({
	hours: input.hours.map(function (c) {
		return mo.driftWarning(c.ref ? mo.byRef(c.ref) : c.entry, c.periods, c.season, c.quality);
	}),
	aerosols: input.aerosols.map(function (c) {
		var s = mo.spec({ref: c.ref, period: ['2001-01-01', '2024-12-31'], metric: c.metric, quality: c.quality});
		return mo.aerosolsWarning(s, c.rows, c.steps);
	}),
	fill: input.fill.map(function (r) { return mo.fillable(mo.byRef(r), input.years); }),
	limits: [mo.LANDSAT_HOUR, mo.HOUR_LIMITS, mo.AEROSOLS_LOST],
	inPart: input.aerosols.map(function (c) {  // the callers give it too
		var s = mo.spec({ref: c.ref, period: ['2001-01-01', '2024-12-31'], metric: c.metric, quality: c.quality});
		mo.resetNotes();
		mo.seenInPart(s, c.rows, c.steps, 'annual', 0, 'mean', true, '2026-12-30');
		return mo.notes().warnings.filter(function (n) { return /The aerosols filter, on/.test(n); }).length;
	}),
	filled: input.fill.map(function (r) {
		var s = mo.spec({ref: r, period: ['2020-01-01', '2022-12-31'], metric: 'mean', quality: {landsat7: 'fill'}}), state = 'asks';
		mo.resetNotes();
		mo.filled(s, {}, 1, input.years.slice(20, 23), {scale: 30}, function () { state = 'done'; });
		return [state, mo.notes().warnings.filter(function (n) { return /does not take the images of Landsat 7 after/.test(n); })];
	}),
	seven: input.fill.map(function (r) {
		return mo.landsat7Warning(mo.spec({ref: r, period: ['2015-01-01', '2021-12-31'], metric: 'mean', quality: {landsat7: true}}));
	})
}));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_gives_the_same():
	years = [[f'{y}-01-01', f'{y + 1}-01-01'] for y in range(2000, 2026)]
	refs = [catalog.find(v, 'Landsat')['ref'] for v in ('LST', 'NDVI')]
	data = {'hours': [dict({'ref': catalog.find(n, 'Landsat')['ref']} if c == 'LANDSAT' else
	                       {'entry': {'custom': True, 'col': c, 'band': n}}, periods=p, season=s, quality=q)
	                  for c, n, p, s, q, _ in HOURS],
	        'aerosols': [{'ref': catalog.find(s.get('name', 'ALBEDO'), s.get('sensor', 'Landsat'))['ref'], 'rows': r,
	                      'steps': _steps(r), 'metric': s.get('metric', 'mean'), 'quality': s.get('quality') or {}}
	                     for r, s, _ in AEROSOLS], 'fill': refs, 'years': years}
	run = subprocess.run(['node', '-e', NODE, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['hours'] == [coverage.drift_warning(c, n, p, s, q) for c, n, p, s, q, _ in HOURS]
	assert out['fill'] == [[list(x) for x in coverage.fillable(catalog.find(v, 'Landsat'), years)] for v in ('LST', 'NDVI')]
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		expected = [None if s.get('sensor') else coverage.aerosols_warning(_spec(**s), r, _steps(r)) for r, s, _ in AEROSOLS]
		seven = [coverage.landsat7_warning({'period': ['2015-01-01', '2021-12-31'], 'quality': ALL}, catalog.find(v, 'Landsat'))
		         for v in ('LST', 'NDVI')]
	assert out['aerosols'] == expected and out['inPart'] == [int(bool(x)) for x in expected]
	tables = {k: {int(y): m for y, m in t.items()} for k, t in out['limits'][0].items()}
	assert tables == coverage.LANDSAT_HOUR
	assert out['limits'][1:] == [[coverage.HOUR_OF_PERIODS, coverage.HOUR_OF_YEARS], coverage.AEROSOLS_LOST]
	assert out['seven'] == seven and '57 minutes' in seven[0]
	(state, said), (other, none) = out['filled']  # the LST of 2020 to 2022 needs no request, and says why
	assert state == 'done' and len(said) == 1 and warnings_es.spanish(said[0]) and other == 'asks' and none == []


def test_the_panels_give_the_quality_to_the_warning():
	for path in (('ui.js',), ('..', 'campo', 'app', 'src', 'main', 'assets', 'www', 'app.js')):
		with open(os.path.join(GEE, *path), encoding='utf-8') as f:
			assert re.search(r'mo\.driftWarning\([^;]*quality\);', f.read()), path


def test_the_filter_of_aerosols_is_only_of_landsat_8_and_9():
	assert [c for c, bands, _ in sensors.LANDSAT if 'SR_QA_AEROSOL' in bands] == [LC08, LC08.replace('08', '09')]
	assert variable.LANDSAT7_TEXT
