"""The gaps inside a collection (coverage.thin: MODIS-Aqua without ocean colour in the summer of 2021), the years with data
that each pixel of the map of a trend needs (trends.default_min_years, few_years) and the season in the title of the
anomalies, in the package and in the Earth Engine app; the last ones, with Earth Engine."""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import coverage, report, report_es, services, trends, variable as variables, warnings_es

GEE = os.path.join(os.path.dirname(__file__), '..', 'gee')
TODAY = dt.date(2026, 12, 27)
ALBORAN = {'sea': 'Alboran Sea'}


def _spec(index='Chl-a', sensor='Modis', period=('2003-01-01', '2025-12-31'), metric='mean', season=None, **more):
	return services.make_spec(index, sensor, *period, metric=metric, season=season, **more)


def _app(code, given):
	node = shutil.which('node')
	if not node:
		pytest.skip('needs node')
	head = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, out = null, given = JSON.parse(fs.readFileSync(0, "utf8"));')
	done = subprocess.run([node, '-e', head + code + 'process.stdout.write(JSON.stringify(out));'], cwd=GEE,
	                      input=json.dumps(given), capture_output=True, text=True, timeout=60)
	assert done.returncode == 0, done.stderr[-2000:]
	return json.loads(done.stdout)


def _year(y):
	return f'{y}-01-01', f'{y + 1}-01-01'


# The calendar of each collection --------------------------------------------------------------------------------------

@pytest.mark.parametrize('index, sensor, metric, step, images', [
	('Chl-a', 'Modis', 'mean', _year(2021), 365), ('Chl-a', 'Modis', 'mean', ('2020-02-01', '2020-03-01'), 29),
	('LST', 'Modis', 'mean', _year(2020), 366), ('NDVI', 'Modis', 'mean', _year(2021), 23),
	('ET', 'Modis', 'mean', _year(2021), 46), ('ET', 'Modis', 'sum', ('2021-01-10', '2021-01-20'), 2),  # days 9 and 17
	('ET', 'Modis', 'mean', ('2021-01-10', '2021-01-20'), 1), ('PRECIP', 'TerraClimate', 'sum', _year(2021), 12),
	('NDVI', 'Sentinel-2', 'mean', _year(2021), None), ('NDVI', 'Landsat', 'mean', _year(2021), None),
	('GPP', 'Modis', 'sum', _year(2021), None)])  # one image a year
def test_the_images_that_a_step_should_have(index, sensor, metric, step, images):
	assert coverage.dates_of_images(_spec(index, sensor, metric=metric), *step) == images


def test_the_years_of_8_and_16_days_start_again():
	"""The first image of MODIS of each year is that of 1 January, whatever the day of the last one of the year before."""
	ndvi = _spec('NDVI', 'Modis')
	months = [coverage.dates_of_images(ndvi, f'2020-{m:02d}-01', f'2020-{m + 1:02d}-01') for m in range(1, 12)]
	assert months == [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1] or sum(months) in (21, 22)  # 23 a year, one or two in December
	assert sum(coverage.dates_of_images(ndvi, *_year(y)) for y in (2019, 2020, 2021)) == 69


def test_the_gap_of_the_ocean_colour_of_aqua_in_2021():
	spec = _spec()
	assert coverage.thin(spec, [_year(2020), _year(2021)], {'2020-01-01': 366, '2021-01-01': 275}, TODAY) == {
		_year(2021): '275 of its 365 images'}
	assert coverage.thin(spec, [_year(2022)], {'2022-01-01': 351}, TODAY) == {}  # 14 days fewer: 96 %
	assert coverage.thin(spec, [_year(2021)], {}, TODAY) == {}  # not counted
	spring = ('2022-02-01', '2022-05-01')
	assert coverage.thin(spec, [spring], {'2022-02-01': 75}, TODAY) == {}  # 75 of 89: 84 %
	total = _spec(metric='sum')
	assert coverage.thin(total, [spring], {'2022-02-01': 75}, TODAY) == {spring: '75 of its 89 images'}  # a sum: 95 %
	# the year in course: of the images until today
	now = _year(2026)
	assert coverage.thin(spec, [now], {'2026-01-01': 340}, TODAY) == {}
	assert coverage.thin(spec, [now], {'2026-01-01': 200}, TODAY) == {now: '200 of its 361 images'}


def test_the_gap_between_landsat_5_and_8():
	spec = _spec('NDVI', 'Landsat', ('2000-01-01', '2020-12-31'))
	found = coverage.thin(spec, [_year(y) for y in (2011, 2012, 2013, 2014)], today=TODAY)
	assert list(found) == [_year(2012), _year(2013)] or list(found) == [_year(2012)]
	assert re.fullmatch(r'\d+ of its 366 days', found[_year(2012)])
	assert coverage.least_of_map(spec, *_year(2012)) == coverage.ALL_IMAGES
	assert coverage.least_of_map(spec, *_year(2014)) is None  # any number of images
	filled = _spec('NDVI', 'Landsat', ('2000-01-01', '2020-12-31'), quality={'landsat7': 'gap'})
	assert _year(2012) not in coverage.thin(filled, [_year(2012)], today=TODAY)  # with Landsat 7 in the gap


def test_the_first_year_of_the_data_without_a_regular_calendar():
	"""Sentinel-2 begins on 28 March 2017: its mean of that year has no winter, as that of Landsat in 1984."""
	spec = _spec('NDVI', 'Sentinel-2', ('2017-01-01', '2020-12-31'))
	assert coverage.thin(spec, [_year(y) for y in (2016, 2017, 2018)], today=TODAY) == {_year(2017): '279 of its 365 days'}
	assert coverage.thin(spec, [('2017-06-01', '2017-10-01')], today=TODAY) == {}


def test_a_step_without_any_image():
	"""July 2021 of Aqua: no value to mark, but the warning names it; not the steps out of the data nor those to come."""
	spec = _spec()
	july, august, september = (f'2021-{m:02d}-01' for m in (7, 8, 9))
	assert coverage.thin(spec, [(july, august)], {july: 0}, TODAY) == {(july, august): '0 of its 31 images'}
	assert coverage.thin(spec, [_year(2001)], {'2001-01-01': 0}, TODAY) == {}  # before the first image
	assert coverage.thin(spec, [('2025-12-01', '2026-01-01')], {'2025-12-01': 0}, TODAY) == {}  # after the last one
	rain = _spec('PRECIP', 'ERA5-Land', ('2020-01-01', '2026-12-31'))
	late = [('2026-10-01', '2026-11-01'), ('2026-11-01', '2026-12-01')]
	assert coverage.thin(rain, late, {a: 0 for a, _ in late}, TODAY) == {}  # they come months later
	assert list(coverage.thin(rain, late, {'2026-10-01': 0, '2026-11-01': 1}, TODAY)) == late[:1]
	rows = [{'region': 'a', 'date': a, 'value': v, 'n_images': n} for a, v, n in ((july, None, 0), (september, 0.4, 30))]
	with pytest.warns(coverage.GapWarning, match='0 of its 31 images'):
		assert coverage.mark_partial(spec, rows, [(july, august), (september, '2021-10-01')], today=TODAY) == rows


def test_one_composite_less_is_no_gap():
	ndwi = _spec('NDWI', 'Modis')
	month = ('2001-06-01', '2001-07-01')
	n = coverage.dates_of_images(ndwi, *month)
	assert n in (3, 4) and coverage.least_images(ndwi, *month) == n - 1
	assert coverage.least_images(_spec('ET', 'Modis', metric='sum'), *month) == coverage.dates_of_images(
		_spec('ET', 'Modis', metric='sum'), *month)  # a sum: every one


def test_the_same_collection_by_its_id():
	spec = _spec(None, None, collection='NASA/OCEANDATA/MODIS-Aqua/L3SMI', band='chlor_a')
	assert coverage.thin(spec, [_year(2021)], {'2021-01-01': 275}, TODAY) == {_year(2021): '275 of its 365 images'}
	assert coverage.least_images(_spec(None, None, collection='UNKNOWN/COLLECTION', band='b1'), *_year(2021)) is None


def test_the_counts_have_no_gap():
	spec = dict(_spec(), metric='count', metrics=['count'])
	assert coverage.least_images(spec, *_year(2021)) is None and coverage.thin(spec, [_year(2021)], {'2021-01-01': 9}) == {}


def test_the_rows_of_a_series_with_a_gap():
	rows = [{'region': r, 'date': d, 'value': v, 'n_images': n} for r in 'ab' for d, v, n in (
		('2020-01-01', 0.5, 366), ('2021-01-01', 0.6, 275), ('2022-01-01', None, 340))]
	steps = [_year(y) for y in (2020, 2021, 2022)]
	with pytest.warns(coverage.GapWarning, match=r'^The mean of Chl-a \(Modis\) over 2021-01-01 to 2021-12-31 \(275 of its 365 '
	                                             r'images\) misses .+ do not compare it with the others\.$'):
		out = coverage.mark_partial(_spec(), rows, steps, today=TODAY)
	assert [(r['date'][:4], r['value']) for r in out if r.get('partial')] == [('2021', 0.6)] * 2
	with pytest.warns(coverage.GapWarning, match='it is left out'):
		out = coverage.mark_partial(_spec(), rows, steps, left_out=True, today=TODAY)
	assert [r['value'] for r in out] == [0.5, None, None] * 2


SPECS = [('Chl-a', 'Modis', 'mean'), ('Chl-a', 'Modis', 'sum'), ('LST', 'Modis', 'max'), ('NDVI', 'Modis', 'median'),
         ('ET', 'Modis', 'sum'), ('ET', 'Modis', 'mean'), ('PRECIP', 'TerraClimate', 'sum'), ('PRECIP', 'CHIRPS', 'sum'),
         ('NDVI', 'Landsat', 'mean'), ('NDVI', 'Sentinel-2', 'mean'), ('SCD', 'Modis', 'days'), ('TMEAN', 'ERA5-Land', 'mean')]


def test_the_app_finds_the_same_gaps():
	"""coverage.thin and thin_warning in core.js, for every step of every kind of calendar, with 75, 90 and 100 % of the images."""
	steps = [_year(y) for y in range(2000, 2027)] + [(f'{y}-{m:02d}-01', f'{y}-{m + 1:02d}-01') for y in (2012, 2019, 2020)
	                                                 for m in range(2, 12)] + [('2021-12-01', '2022-03-01')]
	cases, expected, years = [], [], []
	for index, sensor, metric in SPECS:
		spec = _spec(index, sensor, ('2000-01-01', '2026-12-31'), metric=metric)
		years.append([trends.years_of(spec), trends.years_of(spec, 'monthly', 7), trends.years_of(spec, 'monthly', 7, [
			'2012-07-01', '2003-07-01']), trends.years_of(spec, left=[f'2012-{m:02d}-01' for m in range(1, 9)], deseasonalize=True)]
			if metric != 'days' else None)
		for share in (0, 0.75, 0.9, 1):
			images = {a: int(share * (coverage.dates_of_images(spec, a, b) or 0)) for a, b in steps}
			with coverage.collect() as notes, warnings.catch_warnings():
				warnings.simplefilter('ignore')
				found = coverage.thin(spec, steps, images, TODAY)
				coverage.thin_warning(spec, found, share < 0.8)
			expected.append([[a, b, t] for (a, b), t in found.items()] + list(notes.warnings))
			cases.append({'ref': variables.entry_of(spec)['ref'], 'metric': metric, 'images': images, 'out': share < 0.8})
	got = _app('out = given.cases.map(function (c) {'
	           "var s = mo.spec({ref: c.ref, period: ['2000-01-01', '2026-12-31'], metric: c.metric}); mo.resetNotes();"
	           'var found = mo.thin(s, given.steps, c.images, given.today); mo.thinWarning(s, found, c.out);'
	           'return found.concat(mo.notes().warnings); });', {'cases': cases, 'steps': steps, 'today': TODAY.isoformat()})
	js = _app("out = given.map(function (c) { var s = mo.spec({ref: c[0], period: ['2000-01-01', '2026-12-31'], metric: c[1]});"
	          "return [mo.trendYears(s, 'annual', 0), mo.trendYears(s, 'monthly', 7), mo.trendYears(s, 'monthly', 7, ['2012-07-01', "
	          "'2003-07-01']), mo.trendYears(s, 'annual', 0, [1, 2, 3, 4, 5, 6, 7, 8].map(function (m) { return '2012-0' + m + "
	          "'-01'; }), true)]; });", [[variables.entry_of(_spec(i, x, metric=m))['ref'], m] for i, x, m in SPECS])
	assert [a for a, b in zip(js, years) if b] == [b for b in years if b]
	for case, js, py in zip(cases, got, expected):
		assert js == py, case['ref']
	assert any(expected) and not all(expected)


def test_the_app_marks_the_same_rows():
	rows = [{'region': 'a', 'date': f'{y}-01-01', 'value': 0.5, 'n_images': n} for y, n in ((2020, 366), (2021, 275))]
	steps = [_year(2020), _year(2021)]
	got = _app("var s = mo.spec({ref: given.ref, period: ['2003-01-01', '2025-12-31'], metric: 'mean'});"
	           'out = [false, true].map(function (x) { return mo.markPartial(s, given.rows, given.steps, [], x, given.today); });',
	           {'ref': variables.entry_of(_spec())['ref'], 'rows': rows, 'steps': steps, 'today': TODAY.isoformat()})
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		assert got == [coverage.mark_partial(_spec(), rows, steps, left_out=x, today=TODAY) for x in (False, True)]


# The maps -------------------------------------------------------------------------------------------------------------

def test_a_comparison_of_a_period_whose_years_all_have_a_gap(monkeypatch):
	monkeypatch.setattr(services.variables, 'step_counts', lambda spec, region, steps: {a: 275 for a, _ in steps})
	ref, other = _spec(period=('2005-01-01', '2006-12-31')), _spec(period=('2021-01-01', '2021-12-31'))
	with pytest.warns(coverage.GapWarning), pytest.raises(ValueError, match=r'has no year or month with at least 80% of its images'):
		services._compared_gaps((ref, other), None, 'annual')
	with pytest.warns(coverage.GapWarning, match='the period has fewer images of that time of the year'):  # one value
		services._compared_gaps((ref, other), None, 'period')
	# the reference of a z with 2 of its 3 years
	monkeypatch.setattr(services.variables, 'step_counts', lambda spec, region, steps: {
		a: 275 if a == '2021-01-01' else 365 for a, _ in steps})
	three = _spec(period=('2020-01-01', '2022-12-31'))
	with pytest.warns(coverage.GapWarning), pytest.raises(ValueError, match='has 2 years without a gap .+ at least 3 in the'):
		services._compared_gaps((three, ref), None, 'annual', 3)
	with pytest.warns(coverage.GapWarning):
		assert services._compared_gaps((three, ref), None, 'annual', 2) == [{'2021-01-01'}, set()]


def test_the_z_star_is_without_the_years_left_out():
	spec = _spec(period=('2016-01-01', '2022-12-31'))
	every = services._z_star({'p_star': 0.05}, spec, '2023-01-01', '2024-12-31')
	kept = services._z_star({'p_star': 0.05}, dict(spec, gap_years=[{'2021-01-01'}, set()]), '2023-01-01', '2024-12-31')
	assert (every['years'], kept['years']) == ([7, 2], [6, 2]) and kept['z_star'] > every['z_star']
	got = _app("var s = mo.spec({ref: given.ref, period: ['2016-01-01', '2022-12-31'], metric: 'mean'});"
	           "out = mo.zStar({p_star: 0.05}, s, ['2023-01-01', '2024-12-31'], false, [['2021-01-01'], []]);",
	           {'ref': variables.entry_of(spec)['ref']})
	assert got['years'] == [6, 2] and got['z_star'] == pytest.approx(kept['z_star'])


def test_the_gaps_of_a_map_are_counted_only_with_a_calendar(monkeypatch):
	monkeypatch.setattr(services.variables, 'step_counts', lambda *a: pytest.fail('asked Earth Engine'))
	assert services._gaps(_spec(metric='count'), None, [_year(2019)], 'count') == set()  # a count is no gap
	# without a calendar (Landsat, Sentinel-2), the images over the region: a year may have none (issue 485)
	monkeypatch.setattr(services.variables, 'step_counts', lambda spec, region, steps: {a: 0 if a[:4] == '2011' else 20 for a, _ in steps})
	monkeypatch.setattr(services, '_days_of_map', lambda *a: None)  # the days of each year (tests/test_days_in_part.py)
	spec = _spec('NDVI', 'Landsat', ('2011-01-01', '2014-12-31'))
	with pytest.warns(coverage.GapWarning) as found:
		assert {'2011-01-01', '2012-01-01'} <= services._gaps(spec, None, [_year(y) for y in range(2011, 2015)], 'mean')
	text = ' '.join(str(w.message) for w in found)
	assert 'of its 366 days' in text and 'no images over the region in 1 step, which has no value: 2011-01-01' in text
	assert services._gaps(_spec('NDVI', 'Sentinel-2', ('2019-01-01', '2020-12-31')), None, [_year(2019)], 'mean') == set()


# The years that each pixel needs --------------------------------------------------------------------------------------

def test_the_years_that_each_pixel_needs_by_default():
	assert [trends.default_min_years(n) for n in (1, 2, 3, 4, 5, 6, 7, 10, 15, 16, 23, 60)] == \
		[2, 2, 3, 3, 3, 3, 4, 5, 8, 8, 8, 8]
	assert trends.check_min_years(None, 23) == 8 and trends.check_min_years('', 10) == 5
	assert trends.check_min_years(12, 23) == 12 and trends.check_min_years('4', 23) == 4
	for bad in (1, 0, -3, 2.5, 'many', True, 'nan', 'inf'):
		with pytest.raises(ValueError, match='a whole number from 2 on'):
			trends.check_min_years(bad, 23)
	with pytest.raises(ValueError, match='the period has 10 years with data, so no pixel would have a trend'):
		trends.check_min_years(11, 10)
	assert trends.years_of(_spec(season=['02-01', '04-30'])) == 23
	# only those that can have a value: MODIS begins in 2000, and the steps left out
	assert trends.years_of(_spec('NDVI', 'Modis', ('1990-01-01', '2005-12-31'))) == 6
	assert trends.years_of(_spec(), left={'2021-01-01', '2003-01-01'}) == 21
	months = {f'2021-{m:02d}-01' for m in range(1, 8)}
	assert trends.years_of(_spec(), left=months, deseasonalize=True) == 22  # 5 of its 12 months left
	assert trends.years_of(_spec(period=('2003-07-01', '2006-03-31')), 'monthly', 7) == 3


INFOS = [{'min_years': 8, 'left_out': 53, 'm': 2657, 'scale': 4616}, {'min_years': 8, 'left_out': 1, 'm': 2000, 'scale': 30},
         {'min_years': 5, 'left_out': 200, 'm': 20000, 'scale': 30, 'sampled': True}, {'min_years': 3},
         {'min_years': 8, 'left_out': 0, 'm': 10, 'scale': 30}]


def test_the_app_needs_the_same_years_and_says_it_the_same():
	years = list(range(1, 40))
	asked = [[None, 23], ['', 9], [12, 23], ['4', 23], [1, 23], [2.5, 23], [11, 10], ['many', 10]]
	got = _app('function t(f) { try { return f(); } catch (e) { return e.message; } }'
	           'out = [given.years.map(mo.defaultMinYears), given.asked.map(function (a) {'
	           'return t(function () { return mo.checkMinYears(a[0], a[1]); }); }), given.infos.map(function (i) {'
	           "return ['en', 'es'].map(function (l) { return mo.fewYearsText(i, 23, l); }); })];",
	           {'years': years, 'asked': asked, 'infos': INFOS})
	assert got[0] == [trends.default_min_years(n) for n in years]

	def attempt(a):
		try:
			return trends.check_min_years(*a)
		except ValueError as e:
			return str(e)
	assert [str(x).replace("'", '') for x in got[1]] == [str(attempt(a)).replace("'", '') for a in asked]
	texts = [trends.few_years_text(i, 23) for i in INFOS]
	assert [en for en, _ in got[2]] == texts and texts[-1] is None
	assert [es for _, es in got[2]] == [t and warnings_es.spanish(t) for t in texts]  # the Spanish of the assistant
	assert texts[0].startswith('53 of the 2657 pixels with data (2.0 %) have a value in fewer than 8 of the 23 years')


def test_a_trend_of_few_years_is_never_significant():
	for n in (3, 4, 5):
		z = (n * (n - 1) / 2 - 1) / (n * (n - 1) * (2 * n + 5) / 18) ** 0.5
		assert (z > 1.96) == (n >= trends.SHORT_TREND)
	years = [2, 3, 4, 5, 23]
	got = _app("out = given.map(function (n) { return ['en', 'es'].map(function (l) { return mo.shortTrendText(n, l); }); });", years)
	texts = [trends.short_text(n) for n in years]
	assert got == [[t, t and warnings_es.spanish(t)] for t in texts] and texts[3:] == [None, None]


def test_the_warning_of_a_gap_in_spanish():
	spec, p90, landsat, step = _spec(), _spec(metric='p90'), _spec('NDVI', 'Landsat', metric='sum'), _year(2021)
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		coverage.thin_warning(spec, {step: '275 of its 365 images'}, True)
		coverage.thin_warning(p90, {step: '275 of its 365 images'})
		coverage.thin_warning(landsat, {_year(y): '126 of its 366 days' for y in range(2000, 2006)})
	es = [warnings_es.spanish(t) for t in notes.warnings]
	assert es[0] == ('La media de Chl-a (Modis) de 2021-01-01 a 2021-12-31 (275 de sus 365 imágenes) no tiene una parte de sus '
	                 'imágenes: la colección no las tiene en esas fechas, así que su valor es el de los demás días, quizá de '
	                 'otra época del año: se deja fuera.')
	assert es[1].startswith('El percentil 90 de Chl-a') and es[1].endswith('no lo compares con los demás.')
	with pytest.warns(coverage.GapWarning):
		assert warnings_es.spanish(coverage.thin_warning(spec, {('2021-07-01', '2021-08-01'): '0 of its 31 images'})) == (
			'La media de Chl-a (Modis) de 2021-07-01 a 2021-07-31 (0 de sus 31 imágenes) no tiene valor: la colección no tiene '
			'imágenes en esas fechas.')
	for how, text in (('map', 'el mapa lo toma con los demás.'), ('period', 'parte de la diferencia puede ser de la estación.')):
		with pytest.warns(coverage.GapWarning):
			assert warnings_es.spanish(coverage.thin_warning(spec, {step: '275 of its 365 images'}, how)).endswith(text)
	assert 'es menor que el total' in es[2] and ' y otros no tiene' in es[2] and '126 de sus 366 días' in es[2]


def test_the_report_and_the_readme_say_the_pixels_left_out():
	args = dict(region=ALBORAN, variable='Chl-a', sensor='Modis', start='2003-01-01', end='2025-12-31')
	facts = dict(report.item_facts('download_trend', args, {'few_years': INFOS[0], 'warnings': [trends.few_years_text(INFOS[0], 23)]}))
	assert facts['Years with data of each pixel'].startswith('at least 8; 53 of the 2')
	assert facts['Years with data of each pixel'].endswith('pixels with data have fewer and are left out')
	assert 'are left out: the slope' in facts['Warnings']
	name = 'Years with data of each pixel'
	assert report_es.fact(name, facts[name]) == ('Años con datos de cada píxel', 'al menos 8; 53 de los 2657 píxeles con datos '
	                                             'tienen menos y quedan fuera')
	assert dict(report.item_facts('trend_map', args, {'few_years': {'min_years': 8}}))['Years with data of each pixel'] == 'at least 8'


# The title of the anomalies -------------------------------------------------------------------------------------------

def test_the_title_of_the_anomalies_says_the_season(monkeypatch):
	monkeypatch.setattr(services.timeseries, 'series', lambda spec, regions, step, *a, **k: (
		[{'region': 'x', 'date': a_, 'value': 1 + i % 3, 'n_images': 90, 'n_pixels': 5, 'coverage': 1}
		 for i, (a_, _) in enumerate(services.timeseries.bins(spec, step))], 4616))
	monkeypatch.setattr(services.areas, 'region', lambda r: r)
	call = dict(region=ALBORAN, variable='Chl-a', sensor='Modis', start='2003-01-01', end='2025-12-31', step='annual',
	            reference=['2003-01-01', '2017-12-31'])
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		title = services.anomalies(season=['02-01', '04-30'], **call)['title']
		whole = services.anomalies(**call)['title']
	assert title == ('Standardized anomalies of Chl-a Modis (season 02-01 to 04-30) | annual mean, spatial mean, reference '
	                 '2003-01-01 / 2017-12-31, |z|\u00a0≥\u00a01.5')
	assert 'season' not in whole
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		assert f.read().count(r'|z|\u00a0≥\u00a0%s') == 2  # in both languages (its title has the season: title())


# With Earth Engine ----------------------------------------------------------------------------------------------------

@pytest.mark.ee
def test_the_trend_of_the_chlorophyll_of_alboran():
	"""The test case of issue 467: a few pixels with 2 to 7 years of data had slopes 5 times those of the others."""
	services.init()
	call = dict(region=ALBORAN, variable='Chl-a', sensor='Modis', start='2003-01-01', end='2025-12-31',
	            season=['02-01', '04-30'])
	with pytest.warns(coverage.FewYearsWarning, match='have a value in fewer than 8 of the 23 years with data'):
		new = services.trend_map(**call)
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		old = services.trend_map(min_years=2, **call)
	assert 0 < new['few_years']['left_out'] < 0.05 * new['few_years']['m']
	assert new['max'] < old['max'] and 'few_years' not in old


@pytest.mark.ee
def test_the_year_with_the_gap_is_marked_and_left_out():
	services.init()
	call = dict(region={'bbox': [-4.2, 35.8, -4.0, 36.0]}, variable='Chl-a', sensor='Modis', start='2019-01-01', end='2023-12-31',
	            step='annual')
	with pytest.warns(coverage.GapWarning, match='275 of its 365 images'):
		rows = services.time_series(**call)['rows']
	assert [r['date'][:4] for r in rows if r.get('partial')] == ['2021']
	with pytest.warns(coverage.GapWarning, match='it is left out'):
		assert services.trend_table(**call)['rows'][0]['n'] == 4
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		spec = services.make_spec('Chl-a', 'Modis', '2019-01-01', '2023-12-31', metric='mean')
	region = services.areas.region(call['region']).geometry()
	n = trends.trend_image(spec, region, 4616, min_years=1).select('n')
	assert n.reduceRegion(services.ee.Reducer.max(), region, 4616).getInfo()['n'] == 4
