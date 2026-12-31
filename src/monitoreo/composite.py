"""Temporal aggregation of a collection into one image.

temporal = 'period'   one metric over all the images of the period (and season): e.g. p95 of NDVI 2018-2021.
temporal = 'annual'   the metric of each year (or season of each year), then the interannual metric of those
                      images: e.g. the median of the annual maxima.
temporal = 'monthly'  the metric of each month, then the interannual metric of each calendar month (e.g. the mean
           '16-day'   of the twelve Julys), then the mean of the calendar months. '16-day' uses periods of 16 days
                      from the start of each year (or season) instead of months, grouped by the month in which
                      they start.

The true colour (RGB) of the images of a variable is aggregated with them (composite with bands): each band with the
metric (mean, median or pN), or, with max and min, the bands of the image where the variable is highest or lowest on
each pixel (Earth Engine qualityMosaic), so that the colours are those of one date and not a mix of the brightest
bands of several (clouds, snow). The metrics that do not give colours (sum, std, cv, count, mode) are refused
(check_rgb_metric).

The coefficient of variation ('cv', Pearson 1896) is 100 × the standard deviation / the mean, in %: of the images of
each pixel (as a metric, or between the years), or of the pixels of a region (as a statistic of the region: see
region_reducer and value_of). Earth Engine has no reducer of it: it is computed from those of the mean and of the
standard deviation (population, as std), without a value where the mean is 0. It compares the variability of
variables with a true zero and positive values (precipitation, NDVI of vegetation, albedo); with a mean near 0 (an
index around 0, a temperature in °C) it is huge and has no meaning.

The snow cover days (metric 'days', the only metric of the variable SCD) are not a reducer of the images: in each
window (a year, a season, a month or a step of a series) they are the sum over its calendar months of the mean of the
images of each month (100 = snow, 0 = no snow) / 100 x the days of that month in the window, a month without images
taking the mean of the others weighted by their days (see days). With temporal = 'period' they are the mean of the days
of each season of the period, or, without a season, of each span of 12 months from its first day (see spans): a period
of a year or less is one span, and gives its days; one of several years, the mean of its years. With 'monthly' or
'16-day' they are the sum of the calendar months (those of a season), not their mean. Every reduction of the images of a window goes through reduce_span, which knows
them.

The snow melt-out day (metric 'melt', the only metric of the variable SMOD) is not a reducer of the images either:
in each season of each year it is the day of the year of the first clear image without snow after the last one with
snow (see melt). It is one per season: with temporal = 'period' it is the mean of those of the seasons of the period;
with 'annual', the interannual metric of them; 'monthly' and '16-day' are refused, and so are the steps of a time
series, a trend or an animation shorter than a year (check_step). Without a season, that of MELT_SEASON.

The sum of a variable whose images each cover several days (the ET and the LE of MODIS, 8 days: sensors.image_days) is a
total of days: each image gives to a window the days that they share (see per_day and shared), as if its days were equal,
so a month has the total of its days whatever the images that begin in it, and the months add up to the year.

The period is [first day, last day] (both included). A season ['MM-DD', 'MM-DD'] keeps only those days of each year;
it can cross the new year (['11-01', '02-28']), and then it belongs to the year in which it starts.
"""

import calendar
import datetime as dt
import re

import ee

TEMPORAL = ('period', 'annual', 'monthly', '16-day')
METRICS = ('mean, median, mode, min, max, sum, std (standard deviation), cv (coefficient of variation, %), count or '
           'pN (percentile N, e.g. p95, p2.5)')
DAYS = 'days'  # the snow cover days, the only metric of the variable SCD (see the docstring and days)
MELT = 'melt'  # the snow melt-out day, the only metric of the variable SMOD (see the docstring and melt)
# the season of the snow melt-out day when none is given: from 1 January, so that the melt of the low mountain
# (February) is seen, to 31 August, before the first snowfalls of autumn would be taken for the last snow of spring
MELT_SEASON = ['01-01', '08-31']
# the metrics of one variable, that the others do not take: what each one is, for the errors (see variable.specs)
ONLY = {DAYS: 'that of the snow cover days (variable SCD)', MELT: 'that of the snow melt-out day (variable SMOD)'}
SIMPLE = ('mean', 'median', 'mode', 'min', 'max', 'sum', 'std', 'cv', 'count')
RGB_METRICS = 'mean, median, min, max or pN'  # the metrics of the true colour (see the docstring)
MOSAICS = ('max', 'min')  # the metrics of the true colour taken from one image (qualityMosaic)
CV = 'cv'  # the coefficient of variation (see the docstring)
# the metrics whose values are not in the range of the variable: their colour ramp comes from the map, not the catalog
SPREAD = ('std', 'cv')


def _low(metric):
	return str(metric).strip().lower()


def is_cv(metric):
	"""Whether METRIC is the coefficient of variation."""
	return _low(metric) == CV


def is_days(metric):
	"""Whether METRIC is that of the snow cover days ('days', see days)."""
	return isinstance(metric, str) and _low(metric) == DAYS


def is_melt(metric):
	"""Whether METRIC is that of the snow melt-out day ('melt', see melt)."""
	return isinstance(metric, str) and _low(metric) == MELT


def is_only(metric):
	"""Whether METRIC is the only metric of one variable, that the others do not take (ONLY: 'days', 'melt')."""
	return isinstance(metric, str) and _low(metric) in ONLY


def is_yearly(entry):
	"""Whether the variable of the catalog ENTRY has one image per year ('tr' yearly: the GPP and the NPP of MODIS), dated
	on its 1 January, with the value of the whole year."""
	return str((entry or {}).get('tr') or '').strip().lower() == 'yearly'


def check_step(metric, step, entry=None):
	"""Raise ValueError if METRIC is that of the snow melt-out day ('melt'), one per season of each year, or ENTRY, that of
	the variable in the catalog, has one image per year (is_yearly), and STEP (of a time series, a trend, an animation, or
	the temporal aggregation of a map) is shorter than a year; also for the sum by days of images of several days."""
	from . import sensors
	days = sensors.image_days(entry) if step == 'daily' and _low(metric) == 'sum' else None
	if days:
		raise ValueError(f"each image of {entry['index']} ({entry['sensor']}) covers {days[0]} days, so it has no sum by day: "
		                 "use the step '16-day', 'monthly' or 'annual', or the metric mean")
	if is_yearly(entry) and step not in ('annual', 'period'):
		raise ValueError(f"{entry['index']} ({entry['sensor']}) has one image per year: use the step 'annual' (temporal "
		                 f"'annual' or 'period' for a map; a trend without deseasonalize), not '{step}'")
	if is_melt(metric) and step not in ('annual', 'period'):
		raise ValueError(f"the snow melt-out day (metric '{MELT}') is one per year (or season of each year): use "
		                 f"the step 'annual' (temporal 'annual' or 'period' for a map), not '{step}'")


def reducer(metric):
	"""Earth Engine reducer of a metric. That of the coefficient of variation ('cv') is that of the mean and the
	standard deviation (outputs mean and stdDev), from which it is computed (see cv and value_of)."""
	m = _low(metric)
	simple = {'mean': ee.Reducer.mean, 'median': ee.Reducer.median, 'mode': ee.Reducer.mode,
	          'min': ee.Reducer.min, 'max': ee.Reducer.max, 'sum': ee.Reducer.sum,
	          'std': ee.Reducer.stdDev, 'count': ee.Reducer.count}
	if m in simple:
		return simple[m]()
	if m == CV:
		return ee.Reducer.mean().combine(ee.Reducer.stdDev(), '', True)
	p = re.fullmatch(r'p(\d+(?:\.\d+)?)', m)
	if p and 0 <= float(p.group(1)) <= 100:
		return ee.Reducer.percentile([float(p.group(1))])
	raise ValueError(f'unknown metric {metric}: use {METRICS}')


def check_metric(metric):
	"""Raise ValueError if METRIC is not valid (without Earth Engine). 'days' and 'melt' are only metrics of the images
	of the snow cover days and of the snow melt-out day (variable.specs refuses them for the other variables and
	between the years)."""
	m = _low(metric)
	if m in SIMPLE or m in ONLY:
		return
	p = re.fullmatch(r'p(\d+(?:\.\d+)?)', m)
	if not (p and 0 <= float(p.group(1)) <= 100):
		raise ValueError(f'unknown metric {metric}: use {METRICS}')


def cv(mean, std):
	"""ee.Image of the coefficient of variation (%) from the ee.Images of the mean and of the standard deviation:
	100 × STD / MEAN, masked where the mean is 0 (Earth Engine would give 0 there)."""
	mean, std = ee.Image(mean), ee.Image(std)
	return std.divide(mean).multiply(100).updateMask(mean.neq(0))


def cv_number(mean, std):
	"""The coefficient of variation (%) of the numbers MEAN and STD (Python), or None without them or with a mean
	of 0."""
	if mean is None or std is None or mean == 0:
		return None
	return 100.0 * std / mean


def _bases(stats):
	"""The metrics whose reducers give STATS, each once: the coefficient of variation needs the mean and the
	standard deviation (Earth Engine refuses two outputs with the same name)."""
	out = []
	for s in stats:
		for b in (('mean', 'std') if is_cv(s) else (_low(s),)):
			if b not in out:
				out.append(b)
	return out


def region_reducer(stats, count=True):
	"""ee.Reducer of the statistics STATS (e.g. ['mean', 'cv', 'p95']) over a region, for an image of one band
	(with COUNT, also the number of pixels, output count), and the names of the outputs of its reducers, {metric:
	output} (e.g. {'mean': 'mean', 'std': 'stdDev', 'p95': 'p95'}), from which value_of reads each statistic. With
	COUNT, the statistic count is that number of pixels (a second reducer of it would repeat the output count)."""
	bases = _bases(stats)
	kept = [b for b in bases if not (count and b == 'count')]
	reds = [reducer(b) for b in kept]
	names = dict(zip(kept, ee.List([r.getOutputs().get(0) for r in reds]).getInfo())) if reds else {}
	if count and 'count' in bases:
		names['count'] = 'count'
	red = ee.Reducer.count() if count else None
	for r in reds:
		red = r if red is None else red.combine(r, '', True)
	return red, names


def value_of(props, stat, names, prefix=''):
	"""The statistic STAT of a region from the properties PROPS (a dict, from getInfo) of the result of
	region_reducer (NAMES), with PREFIX before the names of its outputs (the band, e.g. 's0_')."""
	if is_cv(stat):
		return cv_number(props.get(prefix + names['mean']), props.get(prefix + names['std']))
	return props.get(prefix + names[_low(stat)])


def ee_value_of(feature, stat, out, prefix=''):
	"""The statistic STAT of a region, in Earth Engine (ee.Feature FEATURE, the result of the reducer of STAT over a
	region): the output OUT (its name), or, for the coefficient of variation, 100 × stdDev / mean (null without them
	or with a mean of 0)."""
	feature = ee.Feature(feature)
	if not is_cv(stat):
		return feature.get(prefix + out if isinstance(out, str) else ee.String(prefix).cat(out))
	mean, std = feature.get(prefix + 'mean'), feature.get(prefix + 'stdDev')
	return ee.Algorithms.If(mean, ee.Algorithms.If(std, ee.Number(std).multiply(100).divide(mean), 0), None)


def check_rgb_metric(metric):
	"""Raise ValueError if METRIC does not give the true colour of the images (see the docstring)."""
	check_metric(metric)
	m = _low(metric)
	if m not in ('mean', 'median', 'min', 'max') and not m.startswith('p'):
		raise ValueError(f"the true colour of the images takes the metrics {RGB_METRICS}, not {metric}: the {m} of "
		                 'the red, green and blue bands is not a colour')


def _date(text):
	return dt.date.fromisoformat(str(text))


def _md(year, md):
	"""Date of MM-DD in YEAR (29 February is the 28th in common years); ValueError if MM-DD is not a day of the year
	(06-31, 13-01: as the dates of the period, which date.fromisoformat checks)."""
	try:
		month, day = (int(x) for x in str(md).split('-'))
		ok = 1 <= month <= 12 and 1 <= day <= calendar.monthrange(2000, month)[1]
	except ValueError:
		ok = False
	if not ok:
		raise ValueError(f'not a valid day of the season (MM-DD): {md!r}')
	return dt.date(year, month, min(day, calendar.monthrange(year, month)[1]))


def check_season(season):
	"""SEASON, the first and the last day of a part of each year (MM-DD), or None; ValueError if it is not two days, as a
	name (summer) or a single one."""
	if not season:
		return None
	if not isinstance(season, (list, tuple)) or len(season) != 2:
		raise ValueError(f'the season is two days, the first and the last one (MM-DD), e.g. ["06-01", "08-31"], not '
		                 f'{season!r}')
	return season


def windows(period, season=None):
	"""(year, first day, day after the last) of each year of PERIOD, or of each season of each year."""
	season = check_season(season)
	start, end = _date(period[0]), _date(period[1])
	if end < start:
		raise ValueError(f'period {period}: the end is before the start')
	out = []
	for y in range(start.year - (1 if season else 0), end.year + 1):
		if season:
			ws, we = _md(y, season[0]), _md(y, season[1])
			if we < ws:
				we = _md(y + 1, season[1])
		else:
			ws, we = dt.date(y, 1, 1), dt.date(y, 12, 31)
		ws, we = max(ws, start), min(we, end)
		if ws <= we:
			out.append((y, ws, we + dt.timedelta(days=1)))
	if not out:
		raise ValueError(f'no day of the season {season} in the period {period}')
	return out


def crosses_year(season):
	"""Whether SEASON (check_season, or None) crosses the new year: its last day comes before the first one ('10-01', '06-30')."""
	if not season or len(season) != 2:
		return False
	first, last = (tuple(int(x) for x in str(d).split('-')) for d in season)
	return last < first


def season_of(step, season):
	"""SEASON if the steps of STEP are named by it (step_name): an annual step of a season that crosses the new year; else
	None."""
	return season if step == 'annual' and crosses_year(season) else None


def year_name(year, season=None):
	"""The name of the YEAR in which a season starts: '2022-23' if SEASON crosses the new year (from October 2022 to June
	2023), whose snow is that of the winter of 2023, else '2022'."""
	return f'{int(year)}-{(int(year) + 1) % 100:02d}' if crosses_year(season) else str(int(year))


def step_name(day, step, season=None):
	"""The label of the step of STEP that starts on DAY (a date or 'YYYY-MM-DD') in every chart, table and text (the CSV keep
	the date): '2022', or '2022-23' in a SEASON that crosses the new year (year_name), of an annual step; '2022-10' of a
	month; the date of the others. A season that the period cuts (from 1 January 2000) has the name of the whole one
	('1999-00')."""
	day = str(day)[:10]
	if step == 'annual':
		year = int(day[:4])
		if crosses_year(season) and tuple(map(int, day[5:].split('-'))) < tuple(map(int, str(season[0]).split('-'))):
			year -= 1  # its months after the new year
		return year_name(year, season)
	return day[:7] if step == 'monthly' and day[8:] == '01' else day


def years_name(period, season=None, to=' to '):
	"""The years of PERIOD in a few words: '2001-2020', '2023' or, by its seasons, '2000-01 to 2024-25' (with the word TO) in
	a SEASON that crosses the new year."""
	if not crosses_year(season):
		first, last = str(period[0])[:4], str(period[1])[:4]
		return first if first == last else f'{first}-{last}'
	years = [y for y, _, _ in windows([str(d)[:10] for d in period], season)]
	first, last = year_name(years[0], season), year_name(years[-1], season)
	return first if first == last else f'{first}{to}{last}'


def bins(win, temporal):
	"""(month, first day, day after the last) of the months or 16 days periods of a window."""
	_, ws, we = win
	out = []
	d = ws
	while d < we:
		if temporal == 'monthly':
			nxt = dt.date(d.year + d.month // 12, d.month % 12 + 1, 1)
		else:
			nxt = d + dt.timedelta(days=16)
		out.append((d.month, d, min(nxt, we)))
		d = nxt
	return out


def _iso(d):
	return d.isoformat()


def _reduce(col, metric, bands=('value',), mosaic=None):
	"""Image of COL reduced with METRIC (its name, or an ee.Reducer), with the bands BANDS (one, 'value', by default),
	all masked if COL is empty. With MOSAIC ('max' or 'min'), the bands of the image where the first band is highest or
	lowest on each pixel instead (the true colour of the date of the maximum or minimum of the variable)."""
	bands = list(bands)
	empty = ee.Image.constant([0] * len(bands) if len(bands) > 1 else 0).toFloat().rename(bands).updateMask(0)
	if isinstance(metric, str) and is_cv(metric):  # one band: the true colour refuses it (check_rgb_metric)
		both = col.reduce(reducer(CV))  # bands <band>_mean and <band>_stdDev
		out = cv(both.select(0), both.select(1)).rename(bands)
		return ee.Image(ee.Algorithms.If(col.size().gt(0), out, empty))
	red = reducer(metric) if isinstance(metric, str) else metric
	if mosaic == 'max':
		out = col.qualityMosaic(bands[0]).select(bands)
	elif mosaic == 'min':
		low = col.map(lambda i: ee.Image(i).addBands(ee.Image(i).select(bands[0]).multiply(-1).rename('_low')))
		out = low.qualityMosaic('_low').select(bands)
	else:
		out = col.reduce(red).rename(bands)
	return ee.Image(ee.Algorithms.If(col.size().gt(0), out, empty))


def _day(d):
	return d if isinstance(d, dt.date) else _date(d)


def days(col, start, end):
	"""ee.Image ('value') of the snow cover days of the images of COL (each 100 = snow, 0 = no snow, masked without a
	clear observation) between START and END (dates or 'YYYY-MM-DD', END excluded): the sum over the calendar months of
	the window of the mean of the images of each month / 100 x the days of that month in the window. A month without
	images on a pixel takes the mean of the others, weighted by their days, so the result is that weighted mean / 100 x
	all the days of the window; masked where no month has an image."""
	start, end = _day(start), _day(end)
	snow, seen = [], []
	for _, bs, be in bins((None, start, end), 'monthly'):
		n = (be - bs).days
		mean = _reduce(col.filterDate(_iso(bs), _iso(be)), 'mean')
		snow.append(mean.multiply(n / 100.0))
		seen.append(ee.Image.constant(n).toFloat().rename('value').updateMask(mean.mask()))
	weighted = ee.ImageCollection.fromImages(snow).sum()
	observed = ee.ImageCollection.fromImages(seen).sum()
	return weighted.divide(observed).multiply((end - start).days).updateMask(observed.gt(0)).toFloat().rename('value')


SNOW = 50  # an image of the snow (100 = snow, 0 = no snow) has snow from 50 up: its pixels averaged at a coarser scale


def melt(col, start, end):
	"""ee.Image ('value') of the snow melt-out day of the images of COL (each 100 = snow, 0 = no snow, masked
	without a clear observation) between START and END (dates or 'YYYY-MM-DD', END excluded): the day of the year (1 =
	1 January of the year of the last day of the window, so that a season across the new year counts from the 1 January
	of its spring; the days before it are 0 or negative) of the first image without snow after the last image with snow.
	With no image with snow, that of the first image without snow (the snow had gone before the window, or there was
	none); masked where no image after the last one with snow is clear of snow (the snow did not go in the window) or
	no image is clear. A day with snow is one whose image is SNOW or more."""
	start, end = _day(start), _day(end)
	jan1 = ee.Date(_iso(dt.date((end - dt.timedelta(days=1)).year, 1, 1)))
	col = col.filterDate(_iso(start), _iso(end))

	def day(img):  # the day of the year of the image where it has snow (band snow) and where it has none (free)
		img = ee.Image(img)
		value = img.select('value')
		doy = ee.Image.constant(ee.Date(img.get('system:time_start')).difference(jan1, 'day').floor().add(1)).toFloat()
		return doy.updateMask(value.gte(SNOW)).rename('snow').addBands(doy.updateMask(value.lt(SNOW)).rename('free'))

	days_of = col.map(day)
	last = days_of.select('snow').max().unmask(-1e6)  # no image with snow: before every image
	after = days_of.select('free').map(lambda i: ee.Image(i).updateMask(ee.Image(i).gt(last)))
	empty = ee.Image.constant(0).toFloat().rename('value').updateMask(0)
	return ee.Image(ee.Algorithms.If(col.size().gt(0), after.min().toFloat().rename('value'), empty))


def spans(period, season=None):
	"""(first day, day after the last) of the spans over which the snow cover days of PERIOD are averaged with temporal
	'period' (see the docstring): its seasons, or, without a season, the spans of 12 months from its first day (the
	last one ends with the period)."""
	if season:
		return [(ws, we) for _, ws, we in windows(period, season)]
	start, end = _date(period[0]), _date(period[1]) + dt.timedelta(days=1)
	out, d, k = [], start, 1
	while d < end:
		nxt = dt.date(start.year + k, start.month, min(start.day, calendar.monthrange(start.year + k, start.month)[1]))
		out.append((d, min(nxt, end)))
		d, k = nxt, k + 1
	return out


def per_day(col, days, total):
	"""The images of COL ('value'), each of DAYS days from its date (fewer in the last one of the year, until 31 December),
	as their amount per day: divided by their days if they are their TOTAL. With the property until, the end of their days
	(see shared)."""
	def one(img):
		img = ee.Image(img)
		start = ee.Date(img.get('system:time_start'))
		n = ee.Date.fromYMD(start.get('year').add(1), 1, 1).difference(start, 'day').min(days)
		out = img.divide(ee.Image.constant(n)) if total else img
		return out.toFloat().rename('value').copyProperties(img, ['system:time_start']).set(
			'until', start.advance(n, 'day').millis())
	return col.map(one)


def sharing(col, start, end, days):
	"""The images of COL (of per_day, with DAYS) with some of their days between START and END (dates or 'YYYY-MM-DD', END
	excluded). First by their dates, which Earth Engine knows without computing the images (300 months took minutes)."""
	first = _day(start)
	return col.filterDate(_iso(first - dt.timedelta(days=days - 1)), _iso(_day(end))).filter(
		ee.Filter.gt('until', ee.Date(_iso(first)).millis()))


def shared(col, start, end, days):
	"""The images of COL (of per_day) between START and END (see sharing), each times its days in them."""
	a, b = ee.Date(_iso(_day(start))).millis(), ee.Date(_iso(_day(end))).millis()

	def one(img):
		img = ee.Image(img)
		n = ee.Number(img.get('until')).min(b).subtract(ee.Number(img.get('system:time_start')).max(a)).divide(86400000)
		return img.multiply(ee.Image.constant(n)).toFloat().rename('value')
	return sharing(col, start, end, days).map(one)


def share(col, every, start, end, days=None):
	"""ee.Image ('value') of the fraction (0 to 1) of the images of each pixel between START and END (END excluded) that have
	a value in COL: those of EVERY, the same collection without its pixel filters; or, with DAYS (images of per_day), the
	fraction of the days. Masked where COL has none (water, or a pixel out of the area)."""
	if days:
		ones = col.map(lambda i: ee.Image(i).mask().selfMask().toFloat().rename('value').copyProperties(
			ee.Image(i), ['system:time_start', 'until']))
		return _reduce(shared(ones, start, end, days), 'sum').divide((_day(end) - _day(start)).days).rename('value')
	seen, of = (_reduce(c.filterDate(_iso(_day(start)), _iso(_day(end))), 'count') for c in (col, every))
	return seen.updateMask(seen.gt(0)).divide(of).toFloat().rename('value')


_snow_days = days  # by this name in reduce_span, whose argument days hides the function


def reduce_span(col, metric, start, end, bands=('value',), mosaic=None, days=None):
	"""Image of the images of COL between START and END (dates or 'YYYY-MM-DD', END excluded) reduced with METRIC (see
	_reduce), or, for the snow cover days ('days'), their days (see days), and for the snow melt-out day ('melt'),
	its day (see melt): the reduction of the images of a window, in every tool (maps, series, trends, animations). With
	DAYS, COL is of per_day (images of several days each), and its sum that of the days of the window (see shared)."""
	if days and _low(metric) == 'sum':
		return _reduce(shared(col, start, end, days), 'sum')
	if is_days(metric) or is_melt(metric):
		if len(tuple(bands)) > 1:
			raise ValueError(f"the snow {'cover days have' if is_days(metric) else 'melt-out day has'} no true colour")
		return _snow_days(col, start, end) if is_days(metric) else melt(col, start, end)
	return _reduce(col.filterDate(_iso(_day(start)), _iso(_day(end))), metric, bands, mosaic)


def whole(img, col, every, start, end, days=None):
	"""IMG, the sum of the images of COL between START and END, masked where less than coverage.WHOLE_SUM of them have a value
	(see share); IMG as it is without EVERY."""
	from . import coverage
	return img if every is None else img.updateMask(share(col, every, start, end, days).gte(coverage.WHOLE_SUM))


def enough(img, col, start, end, least, days=None):
	"""IMG, the reduction of the images of COL between START and END, masked where they are fewer than LEAST
	(coverage.least_of_map: a gap of the collection); IMG as it is without LEAST. DAYS: see reduce_span."""
	if not least:
		return img
	mine = sharing(col, start, end, days) if days else col.filterDate(_iso(_day(start)), _iso(_day(end)))
	return img.updateMask(ee.Image.constant(mine.size().gte(least)))


def date_filter(wins):
	"""Filter of the dates of the windows."""
	filters = [ee.Filter.date(_iso(ws), _iso(we)) for _, ws, we in wins]
	return filters[0] if len(filters) == 1 else ee.Filter.Or(*filters)


def _mosaic(metric, bands):
	"""The mosaic of METRIC for an image with BANDS (see _reduce): only for the true colour, whose first band is the
	variable."""
	m = _low(metric)
	return m if len(bands) > 1 and m in MOSAICS else None


def composite(col, metric, temporal='period', interannual='mean', period=None, season=None, bands=('value',), days=None,
              every=None, least=None):
	"""One image of the collection COL of images of PERIOD, aggregated as described in the docstring of the module:
	images with one band, 'value', or with BANDS, the variable ('value') and its true colour (red, green, blue). DAYS: see
	reduce_span. With EVERY (see share), without the years or months of each pixel with less than coverage.WHOLE_SUM of
	their images. LEAST: a function of the first day and the day after the last of each of them, the fewest images that
	they need (coverage.least_of_map), or None; those with fewer are left out."""
	if temporal not in TEMPORAL:
		raise ValueError(f"unknown temporal aggregation {temporal}: use {', '.join(TEMPORAL)}")
	bands = tuple(bands)
	check_metric(metric)
	check_step(metric, temporal)
	season = season or (MELT_SEASON if is_melt(metric) else None)
	wins = windows(period, season)
	red, mosaic = metric, _mosaic(metric, bands)

	def span(a, b):
		img = whole(reduce_span(col, red, a, b, bands, mosaic, **({'days': days} if days else {})), col, every, a, b, days)
		return enough(img, col, a, b, least(_iso(_day(a)), _iso(_day(b))), days) if least and temporal != 'period' else img

	if temporal == 'period':
		if days and _low(metric) == 'sum':  # each season has its days
			return _reduce(ee.ImageCollection.fromImages([span(ws, we) for _, ws, we in wins]), 'sum')
		if is_days(metric) or is_melt(metric):  # the mean of those of each season or year (see the docstring)
			each = [reduce_span(col, metric, a, b, bands) for a, b in spans(period, season)]
			return _reduce(ee.ImageCollection.fromImages(each), 'mean')
		return _reduce(col.filter(date_filter(wins)), red, bands, mosaic)
	check_metric(interannual)
	red2, mosaic2 = interannual, _mosaic(interannual, bands)
	if temporal == 'annual':
		years = [span(ws, we) for _, ws, we in wins]
		return _reduce(ee.ImageCollection.fromImages(years), red2, bands, mosaic2)
	parts = {}
	for win in wins:
		for month, bs, be in bins(win, temporal):
			parts.setdefault(month, []).append(span(bs, be))
	months = [_reduce(ee.ImageCollection.fromImages(imgs), red2, bands, mosaic2) for _, imgs in sorted(parts.items())]
	# the snow cover days of a season are those of its months, summed
	return _reduce(ee.ImageCollection.fromImages(months), 'sum' if is_days(metric) else 'mean', bands)
