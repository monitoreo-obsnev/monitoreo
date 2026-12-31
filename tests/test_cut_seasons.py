"""The seasons that the period cuts (coverage.whole_start, whole_end), left out of the analyses of the snow cover days and
of the sums, in the package and in the Earth Engine app, without Earth Engine."""
import datetime as dt
import json
import shutil
import subprocess
import warnings

import pytest

from monitoreo import coverage, services, timeseries, trends, warnings_es, variable as variables
from test_incomplete_snow import GEE, SEASON, _both, _spec

FIRST, LAST = ('2001-01-01', '2001-06-01'), ('2024-10-01', '2025-01-01')
CUT = ['2001-01-01', '2024-12-31']


def _es(text):
	out = warnings_es.spanish(text)
	assert out != text
	return out


def test_the_past_season_that_the_end_of_the_period_cuts_is_left_out():
	out, texts = _both(_spec(period=['2000-10-01', '2024-12-31']), 'days')
	assert out == [LAST] and texts == [
		'The period has only a part of 2024-10-01 to 2025-05-31 (only until 2024-12-31), so the snow cover days of SCD (Modis) '
		'come only from that part: it is left out. To have it whole, end the period on 2025-05-31.']
	assert _es(texts[0]) == (
		'El periodo solo tiene una parte de 2024-10-01 a 2025-05-31 (solo hasta el 2024-12-31), así que los días de nieve de SCD '
		'(Modis) salen solo de esa parte: se deja fuera. Para tenerlo completo, termina el periodo el 2025-05-31.')
	for end in ('2024-05-31', '2024-08-15', '2024-09-30', '2025-05-31'):  # after a whole season
		assert _both(_spec(period=['2000-10-01', end]), 'days') == ([], [])


def test_the_season_that_its_start_cuts_and_both():
	out, texts = _both(_spec(period=CUT), 'days')
	assert out == [FIRST, LAST] and texts == [
		'The period has only a part of 2000-10-01 to 2001-05-31 (only from 2001-01-01) and of 2024-10-01 to 2025-05-31 (only '
		'until 2024-12-31), so the snow cover days of SCD (Modis) come only from that part: they are left out. To have them '
		'whole, start the period on 2000-10-01 and end the period on 2025-05-31.']
	assert 'se dejan fuera' in _es(texts[0]) and ' y de 2024-10-01 a' in _es(texts[0])
	out, texts = _both(_spec(period=CUT), 'days', left_out=False)  # the time series: marked
	assert out == [FIRST, LAST] and 'do not read them as a change' in texts[0] and 'cambio' in _es(texts[0])
	inside = _spec(period=['2024-11-01', '2024-12-31'])  # one season, cut on both sides
	out, texts = _both(inside, 'days')
	assert out == [('2024-11-01', '2025-01-01')] and '(only from 2024-11-01 until 2024-12-31)' in texts[0]
	assert 'solo desde el 2024-11-01 hasta el 2024-12-31' in _es(texts[0])


def test_a_season_that_the_data_do_not_have_whole_keeps_their_warning():
	"""The images of MODIS start on 2000-02-24: no other start of the period has the season of 1999-2000 whole."""
	out, texts = _both(_spec(period=['2000-03-01', '2020-05-31']), 'days')
	assert out == [('2000-03-01', '2000-06-01')] and len(texts) == 1
	assert '1999-10-01 to 2000-05-31 has only a part of its days with data' in texts[0]
	out, texts = _both(_spec(period=['2001-01-01', '2026-12-20']), 'days')  # one cut, one not over: a warning of each
	assert [a for a, _ in out] == ['2001-01-01', '2026-10-01'] and len(texts) == 2


def test_the_sums_and_the_scf():
	rain = _spec('PRECIP', 'CHIRPS', 'sum', CUT)
	out, texts = _both(rain, 'sum')
	assert out == [FIRST, LAST] and 'so the sum of PRECIP (CHIRPS) is lower than that of the whole step: they are left' in texts[0]
	assert 'la suma de PRECIP (CHIRPS) es menor' in _es(texts[0])
	assert 'descenso' in _es(_both(rain, 'sum', left_out=False)[1][0])
	for period in (CUT, ['2000-10-01', '2024-12-31']):
		for index in ('SCF', 'NDSI'):  # the means too
			out, texts = _both(_spec(index, metric='mean', period=period), 'mean')
			assert out == ([FIRST, LAST] if period is CUT else [LAST]) and len(texts) == 1
			assert f'so the value of {index} (Modis) comes only from that part' in texts[0]
			assert f'el valor de {index} (Modis) sale solo de esa parte' in _es(texts[0])
	assert _both(_spec('GPP', metric='sum', period=CUT), 'sum') == ([], [])  # one image a year


def test_the_months_that_the_period_cuts():
	rain = _spec('PRECIP', 'CHIRPS', 'sum', ['2020-03-15', '2024-06-10'], None)
	out, texts = _both(rain, 'sum', 'monthly')
	assert out == [('2020-03-15', '2020-04-01'), ('2024-06-01', '2024-06-11')]
	assert '2020-03-01 to 2020-03-31 (only from 2020-03-15) and of 2024-06-01 to 2024-06-30 (only until 2024-06-10)' in texts[0]
	odd = _spec('PRECIP', 'CHIRPS', 'sum', ['2020-10-15', '2024-06-10'], ['10-15', '06-10'])  # the edges of the season
	assert _both(odd, 'sum', 'monthly') == ([], []) and _both(odd, 'sum') == ([], [])
	one = _spec('PRECIP', 'CHIRPS', 'sum', ['2024-06-03', '2024-06-10'], None)  # some days chosen on purpose
	assert _both(one, 'sum', 'monthly') == ([], [])


def test_the_16_days_that_the_period_cuts():
	rain = _spec('PRECIP', 'CHIRPS', 'sum', ['2020-03-15', '2024-06-10'], None)

	def cut(steps):
		with coverage.collect(), warnings.catch_warnings():
			warnings.simplefilter('ignore')
			return coverage.partial_sums(rain, steps, 'sum', True, step='16-day')
	series = timeseries.bins(rain, '16-day')  # from the first day of the period
	assert cut(series) == [series[-1]] and series[-1][1] == '2024-06-11'
	bins = [(a, b) for _, _, a, b in trends.seasonal_bins(rain, '16-day')]  # from 1 January
	assert cut(bins) == [bins[0], bins[-1]] and coverage.whole_start(rain, bins, '16-day', bins[0]) == '2020-03-05'
	summer = _spec('PRECIP', 'CHIRPS', 'sum', ['2020-06-10', '2024-08-31'], ['06-10', '08-31'])
	bins = [(a, b) for _, _, a, b in trends.seasonal_bins(summer, '16-day')]
	assert coverage.partial_sums(summer, bins, 'sum', True, step='16-day') == []  # that of every year


MEANS = [('TMEAN', 'ERA5-Land'), ('NDVI', 'Modis'), ('LST', 'Modis'), ('SCF', 'Modis')]


def _years(index, sensor, metric, period):
	return _both(dict(_spec(period=period, season=None), index=index, sensor=sensor, metric=metric), metric)


@pytest.mark.parametrize('index, sensor', MEANS)
def test_the_years_cut_without_a_season_are_left_out_of_the_means(index, sensor):
	out, texts = _years(index, sensor, 'mean', ['2001-10-01', '2025-03-31'])
	assert out == [('2001-10-01', '2002-01-01'), ('2025-01-01', '2025-04-01')]
	assert texts == [f'The period has only a part of some years of {index} ({sensor}) (2001-10-01 to 2001-12-31, 2025-01-01 to '
	                 '2025-03-31): they are left out. Choose a period of whole years, or a season with the same months of every year.']
	assert _years(index, sensor, 'mean', ['2001-01-01', '2024-12-31']) == ([], [])
	assert _years(index, sensor, 'mean', ['2020-03-01', '2020-05-31']) == ([], [])  # a part of a year, on purpose


def test_a_mean_keeps_a_year_without_a_few_days_and_a_sum_does_not():
	assert _years('NDVI', 'Modis', 'mean', ['2001-01-05', '2024-12-27'])[0] == []  # 4 days less
	assert len(_years('NDVI', 'Modis', 'mean', ['2001-01-06', '2024-12-26'])[0]) == 2
	assert len(_years('SCD', 'Modis', 'days', ['2001-01-02', '2024-12-30'])[0]) == 2
	assert len(_years('PRECIP', 'CHIRPS', 'sum', ['2001-01-02', '2024-12-30'])[0]) == 2


def test_the_monthly_products_have_whole_months():
	assert _years('TMEAN', 'ERA5-Land', 'mean', ['2001-01-01', '2024-12-15'])[0] == []
	assert _years('PRECIP', 'ERA5-Land', 'sum', ['2001-01-01', '2024-12-15'])[0] == []
	assert _years('PRECIP', 'ERA5-Land', 'sum', ['2001-01-01', '2024-11-30'])[0] == [('2024-01-01', '2024-12-01')]


def test_a_mean_of_monthly_images_needs_the_twelve():
	for first in ('2001-01-02', '2001-01-05'):  # without the image of January
		assert _years('TMEAN', 'ERA5-Land', 'mean', [first, '2024-12-31'])[0] == [(first, '2002-01-01')]
	for last in ('2026-12-27', '2026-12-31'):  # a December that is not over (TODAY)
		assert [a for a, _ in _years('TMEAN', 'ERA5-Land', 'mean', ['2001-01-01', last])[0]] == ['2026-01-01']


@pytest.mark.parametrize('col, band', [('MODIS/061/MCD12Q1', 'LC_Type1'), ('BNU/FGS/CCNL/v1', 'b1'), ('AAFC/ACI', 'landcover')])
def test_the_data_with_an_image_a_year_have_whole_years(col, band):
	spec = {'collection': col, 'band': band, 'metric': 'mean', 'season': None, 'period': ['2010-01-01', '2012-06-30']}
	assert coverage.partial_sums(spec, timeseries.bins(spec, 'annual'), 'mean', True, dt.date(2026, 12, 27), 'annual') == []


def test_the_first_year_of_the_data_does_not_depend_on_the_first_day_asked_for():
	for first in ('2000-01-01', '2000-02-18'):  # MODIS: 87 % of the days of 2000
		assert _years('NDVI', 'Modis', 'mean', [first, '2024-12-31']) == ([], [])
	assert _years('NDVI', 'Sentinel-2', 'mean', ['2017-03-28', '2024-12-31'])[0] == [('2017-03-28', '2018-01-01')]  # 76 %
	assert _years('NDVI', 'Modis', 'mean', ['2000-03-10', '2024-12-31'])[0] == [('2000-03-10', '2001-01-01')]


def test_a_year_that_is_not_over_does_not_depend_on_the_last_day_asked_for():
	for last in ('2027-05-31', '2027-12-31'):
		with coverage.collect() as notes:
			spec = dict(_spec(period=['2001-01-01', last], season=None), index='NDVI', metric='mean')
			out = coverage.partial_sums(spec, timeseries.bins(spec, 'annual'), 'mean', True, dt.date(2027, 5, 31), 'annual')
		assert [a for a, _ in out] == ['2027-01-01'] and '2027-01-01 to 2027-05-31' in notes.warnings[0]


def test_no_whole_year_is_an_error():
	spec = dict(_spec(period=['2022-10-01', '2023-09-30'], season=None), index='NDVI', metric='mean')
	with pytest.raises(ValueError, match='has no year with data in all its days: choose a period of whole years, or a season'):
		services._whole(spec, 'annual')
	assert services._whole(spec, 'period') is spec  # the mean of all its images


def test_the_trends_the_reference_on_common_pixels_and_the_maps(monkeypatch):
	monkeypatch.setattr(services.timeseries, 'series', lambda *a, steps=None, **k: (
		[{'region': 'x', 'date': d, 'value': 1.0} for d, _ in steps], 500.0))
	spec = _spec(period=CUT)
	with pytest.warns(coverage.DataDatesWarning, match='they are left out'):
		rows, _ = services._seasonal_rows(spec, None, 'annual', 'days', 'mean', None, None)
	assert [r['year'] for r in rows if r['value'] is not None] == list(range(2001, 2024))
	steps = timeseries.bins(spec, 'annual')
	common = services._common(spec, steps, steps, {a: 0 for a, _ in steps}, 'annual')['common']
	assert common['reference'][0] == steps[1:-1]
	monkeypatch.setattr(trends.variables, 'collection', lambda *a: 'images')
	monkeypatch.setattr(trends.variables, 'step_image', lambda s, col, a, b, *k, **kw: (a, b))
	with pytest.warns(coverage.DataDatesWarning, match='they are left out'):
		assert [y for y, _ in trends._yearly_images(spec, None, 500, 'annual', 0, 'days')] == list(range(2001, 2024))


def _app_whole(spec, temporal):
	node = shutil.which('node')
	if not node:
		pytest.skip('needs node')
	given = {'ref': variables.entry_of(spec)['ref'], 'period': spec['period'], 'season': spec['season'], 'temporal': temporal}
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, g = ' + json.dumps(given) + ', out;'
	        "var s = mo.spec({ref: g.ref, period: g.period, season: g.season, metric: 'days'}); mo.resetNotes();"
	        'try { out = mo.wholePeriod(s, g.temporal).period; } catch (e) { out = e.message; }'
	        'process.stdout.write(JSON.stringify(out));')
	done = subprocess.run([node, '-e', code], cwd=GEE, capture_output=True, text=True, timeout=60)
	assert done.returncode == 0, done.stderr[-2000:]
	return json.loads(done.stdout)


@pytest.mark.parametrize('temporal', ['annual', 'period'])
def test_the_period_of_a_map_of_a_comparison(temporal):
	spec = _spec(period=CUT)
	with pytest.warns(coverage.DataDatesWarning, match='they are left out'):
		found = services._whole(spec, temporal)['period']
	assert list(found) == ['2001-10-01', '2024-05-31'] == _app_whole(spec, temporal)
	spec = _spec(period=['2024-01-01', '2024-12-31'])  # a calendar year with the season of two winters
	with pytest.warns(coverage.DataDatesWarning), pytest.raises(ValueError, match='choose a period of whole seasons') as e:
		services._whole(spec, temporal)
	assert _app_whole(spec, temporal) == str(e.value)


def test_the_snow_melt_out_day_of_a_season_without_its_end():
	"""At 31 December the last snow is that of autumn: day 364, not 145."""
	winter = ['10-01', '08-31']
	out, texts = _both(_spec('SMOD', metric='melt', period=['2000-10-01', '2024-12-31'], season=winter), 'melt')
	assert out == [LAST] and texts[0].endswith(
		'so the snow melt-out day of SMOD (Modis) is that of the snow seen until then: it is left out. To have it whole, end the '
		'period on 2025-08-31.')
	assert 'el día de deshielo de SMOD (Modis) es el de la nieve vista hasta entonces: se deja' in _es(texts[0])
	assert _both(_spec('SMOD', metric='melt', period=['2000-10-01', '2025-08-31'], season=winter), 'melt') == ([], [])
	spring = _spec('SMOD', metric='melt', period=['2001-02-15', '2024-12-31'], season=None)  # the last snow comes later
	assert spring['season'] == ['01-01', '08-31'] and _both(spring, 'melt') == ([], [])
	out, texts = _both(_spec('SMOD', metric='melt', period=['2000-01-01', '2026-12-31'], season=winter), 'melt')
	assert [a for a, _ in out] == ['2026-10-01'] and 'se deja fuera' in _es(texts[0])  # not over yet; 2000 stays
	spec = _spec('SMOD', metric='melt', period=['2000-10-01', '2024-12-31'], season=winter)
	for temporal in ('annual', 'period'):
		with pytest.warns(coverage.DataDatesWarning, match='it is left out'):
			assert list(services._whole(spec, temporal)['period']) == ['2000-10-01', '2024-08-31']


def test_the_image_of_a_month_has_all_of_it():
	"""ERA5-Land and TerraClimate have an image a month, of its day 1: until 15 May, May is whole."""
	for sensor in ('ERA5-Land', 'TerraClimate'):
		rain = _spec('PRECIP', sensor, 'sum', ['2000-10-01', '2024-05-15'])
		assert _both(rain, 'sum') == ([], [])
		assert _both(_spec('PRECIP', sensor, 'sum', ['2000-01-01', '2024-06-10'], None), 'sum', 'monthly') == ([], [])
	out, texts = _both(_spec('PRECIP', 'ERA5-Land', 'sum', ['2000-10-15', '2024-04-15']), 'sum')
	assert len(out) == 2 and 'start the period on 2000-10-01 and end the period on 2024-05-31' in texts[0]


def test_the_16_days_from_january_end_with_the_year_and_the_season():
	def cut(spec):
		bins = [(a, b) for _, _, a, b in trends.seasonal_bins(spec, '16-day')]
		with coverage.collect() as notes, warnings.catch_warnings():
			warnings.simplefilter('ignore')
			return coverage.partial_sums(spec, bins, 'sum', True, step='16-day'), notes.warnings
	rain = lambda a, b, season=None: _spec('PRECIP', 'CHIRPS', 'sum', [a, b], season)
	assert cut(rain('2000-10-01', '2024-12-31', SEASON)) == ([], [])
	assert cut(rain('2001-01-01', '2024-06-08', ['06-01', '08-31'])) == ([], [])  # days 153 to 160 of a leap year
	out, texts = cut(rain('2005-12-25', '2024-12-31'))
	assert out == [('2005-12-25', '2006-01-01')] and 'start the period on 2005-12-19' in texts[0]
	assert cut(rain('2005-12-19', '2024-12-31')) == ([], [])


def test_the_z_of_a_reference_without_enough_whole_seasons(monkeypatch):
	monkeypatch.setattr(services.areas, 'region', lambda r: None)
	with pytest.warns(coverage.DataDatesWarning), pytest.raises(ValueError, match='at least 3 whole seasons, and .+ has 2'):
		services._comparison(None, 'SCD', 'Modis', '2001-01-01', '2003-12-31', '2015-10-01', '2020-05-31', 'days', 'period', 'mean',
		                     SEASON, None, None, {}, z=True)


# The means of a season that the period cuts --------------------------------------------------------------------------

SUMMER = ['05-01', '09-30']


def _seasons(index, sensor, period, season=SUMMER, metric='mean', left_out=True):
	return _both(dict(_spec(period=period, season=season), index=index, sensor=sensor, metric=metric), metric, left_out=left_out)


@pytest.mark.parametrize('index, sensor', MEANS)
def test_the_seasons_cut_are_left_out_of_the_means(index, sensor):
	out, texts = _seasons(index, sensor, ['2001-07-01', '2025-05-31'])
	assert out == [('2001-07-01', '2001-10-01'), ('2025-05-01', '2025-06-01')]
	assert texts == ['The period has only a part of 2001-05-01 to 2001-09-30 (only from 2001-07-01) and of 2025-05-01 to 2025-09-30 '
	                 f'(only until 2025-05-31), so the value of {index} ({sensor}) comes only from that part: they are left out. To '
	                 'have them whole, start the period on 2001-05-01 and end the period on 2025-09-30.']
	assert _es(texts[0]).endswith('se dejan fuera. Para tenerlos completos, empieza el periodo el 2001-05-01 y termina el periodo el '
	                              '2025-09-30.')
	assert 'do not compare them with a whole season' in _seasons(index, sensor, ['2001-07-01', '2025-05-31'], left_out=False)[1][0]
	assert _seasons(index, sensor, ['2001-05-01', '2024-09-30']) == ([], [])
	assert _seasons(index, sensor, ['2020-05-01', '2020-06-30'])[0] == []  # a single one, on purpose


def test_a_season_that_is_not_over_is_left_out_of_the_means():
	out, texts = _seasons('NDVI', 'Modis', ['2001-10-01', '2026-12-31'], ['10-01', '05-31'])
	assert [a for a, _ in out] == ['2026-10-01'] and len(texts) == 1
	assert texts[0].startswith('NDVI (Modis) over 2026-10-01 to 2027-05-31 has only a part of its days with data of ')
	assert texts[0].endswith('and its value comes only from that part: it is left out.')
	assert _es(texts[0]).endswith('y su valor sale solo de esa parte: se deja fuera.')


def test_a_mean_keeps_a_season_without_a_few_days_if_it_is_not_short():
	assert _seasons('NDVI', 'Modis', ['2001-05-05', '2024-09-26']) == ([], [])  # 4 days less
	assert _seasons('SCF', 'Modis', ['2001-05-05', '2024-09-26']) == ([], [])
	assert len(_seasons('NDVI', 'Modis', ['2001-05-06', '2024-09-25'])[0]) == 2
	assert len(_seasons('NDVI', 'Modis', ['2001-05-01', '2024-05-07'], ['05-01', '05-10'])[0]) == 1  # 3 of its 10 days
	assert len(_seasons('PRECIP', 'CHIRPS', ['2001-05-02', '2024-09-29'], metric='sum')[0]) == 2


def test_a_mean_of_monthly_images_needs_the_months_of_its_season():
	winter = ['10-01', '05-31']
	assert _seasons('TMEAN', 'ERA5-Land', ['2001-10-01', '2025-05-15'], winter) == ([], [])  # the image of May, whole
	assert _seasons('TMEAN', 'ERA5-Land', ['2001-10-01', '2025-04-30'], winter)[0] == [('2024-10-01', '2025-05-01')]
	assert _seasons('TMEAN', 'ERA5-Land', ['2001-10-02', '2025-05-31'], winter)[0] == [('2001-10-02', '2002-06-01')]


def test_the_months_and_the_data_with_an_image_a_year_do_not_change():
	assert _both(dict(_spec(period=['2001-07-10', '2025-05-20'], season=SUMMER), index='NDVI', metric='mean'), 'mean', 'monthly') == ([], [])
	spec = {'collection': 'MODIS/061/MCD12Q1', 'band': 'LC_Type1', 'metric': 'mean', 'season': SUMMER, 'period': ['2010-07-01', '2012-06-30']}
	assert coverage.partial_sums(spec, timeseries.bins(spec, 'annual'), 'mean', True, dt.date(2026, 12, 27), 'annual') == []


def test_an_error_if_no_season_of_the_mean_is_whole():
	spec = dict(_spec(period=['2023-07-01', '2024-06-30'], season=SUMMER), index='NDVI', metric='mean')
	with coverage.collect(), warnings.catch_warnings(), pytest.raises(ValueError, match='choose a period of whole seasons'):
		warnings.simplefilter('ignore')
		coverage.whole_period(spec, timeseries.bins(spec, 'annual'), 'annual')
