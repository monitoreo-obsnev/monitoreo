"""The breaks of the annual series of each pixel with LandTrendr (Kennedy et al. 2010, doi 10.1016/j.rse.2010.07.008; in
Earth Engine, Kennedy et al. 2018, doi 10.3390/rs10050691): services.breaks_map.

LandTrendr fits to the yearly values of each pixel (one value a year: the METRIC of the images of each year, within a
season) a series of straight segments joined at vertices, with at most MAX_SEGMENTS, removing spikes (a value that
departs and returns the next year) and keeping the simplest model whose fit is close to that of the best (its
parameters, PARAMS, those of Kennedy et al. 2018). Of its segments in the DIRECTION of the disturbance ('decrease': a
loss, the NDVI after a fire; 'increase': e.g. the bare soil index), one is the change of the pixel: by default that of
the greatest change (SORTS: or the fastest, or the newest), among those that pass the filters. Its bands are

- year: the first year of the change, the year after the vertex where it starts (the vertex is the last year before
  it), as LandTrendr's year of detection: a fire of September 2022 seen in the summers is a change of year 2023;
- magnitude: the change of the fitted value over the segment (end - start: negative for a decrease), in the unit of
  the variable;
- duration_years: the years of the segment (1: abrupt, a fire, a harvest; several: gradual, a dieback, a drought);
- pre_value: the fitted value at its start, the value before the change;
- rate: magnitude / duration_years, per year;
- rmse: the root mean square error of the fit of the whole series (LandTrendr's), in the unit of the variable;
- n_segments: the segments of the model of the pixel;
- year_latest: the latest year in which the change can have started, the first year with a value after the vertex. It is
  year, or a later one where the pixel has no value in some years (no images, clouds): a pixel seen in 2010 and not
  again until 2013 has a change of 2011-2013 (years_label), whose year nobody can tell.

The filters, as those of the change maps of LandTrendr (LT-GEE, Kennedy et al. 2018), keep only the segments of at least
min_magnitude, that last at most max_duration years (an abrupt change apart from a gradual one: a pixel with a slow
decline of 15 years and a fire has the decline as its greatest change, which hides the fire) and that start in
change_years (the first and the last). They are applied to every segment before one is chosen. They leave out only what
surely fails them: in a gap of the images, at the start or at the end of the change, the duration is the shortest it can
have had (it started in year_latest, and ended the year after the last value before its end), and the change passes
change_years if any year from year to year_latest does.

LandTrendr fits its segments from the first value of a pixel to the last (Kennedy et al. 2018), so its first vertex is
always the first year with a value, whatever happened there. A change that starts at it (the internal band from_first) has no
start that the images saw: it may be older than them, or come from a low or a high first year. Its band year is the next
year, as of any other, but it only says "that year or before" (years_text: ≤ 1986). services.breaks_map counts those
pixels, and warns above FROM_FIRST_SHARE of the pixels with a change. Measured with the summer NDVI of Landsat in seven
areas of 12 x 11 km of Spain, Portugal and France, starting the same series in 1990, 1995, 2000 and 2005 and comparing
it with that of 1985 to 2026 (min_magnitude 0.1): about one in five of those changes kept its start within a year,
against seven in ten of the other decreases and four or five in ten of the other increases; the changes dated in the
third year are few and no worse than the later ones. FROM_FIRST_SHARE is a convention, as NO_VERTEX_SHARE.

A pixel without a change in that direction, or with fewer than MIN_OBSERVATIONS years with a value, has no value. A
pixel whose model has no vertex inside the period (one segment: a straight line from its first year to its last) has
no change either: its line is not a break, and a fire in the middle of the period on such a pixel would be read as a
slow loss over the whole period. Its bands rmse and n_segments (1) are kept, its other bands have no value
(services.breaks_map counts them, and warns above NO_VERTEX_SHARE of the pixels with a model). LandTrendr keeps only
the models whose F test has a p-value below PVAL_THRESHOLD, and refuses a recovery faster than 1 / RECOVERY_THRESHOLD
years (Kennedy et al. 2018, table 1: 0.25, a recovery of 4 years at least): with few years (fewer than SHORT_SERIES,
LandTrendr was built and tested on series of 20 years or more) or a fast recovery (a Mediterranean shrubland after a
fire), every model with a vertex may be refused, and the pixel keeps the line; or the model kept may smooth the fire into
a slow and small decline of many years, a false gradual change. recovery_threshold (1: a recovery of a year allowed) and
pval_threshold (e.g. 0.1) relax them. A
change is not a disturbance: LandTrendr finds the greatest segment of every pixel, also of the noise of an undisturbed
one. Give min_magnitude (in the unit of the variable, as a positive number) to keep only the changes at least that big
(e.g. the NDVI loss of a fire, 0.1 or more), and see its distribution over an undisturbed area (as the control ring of
recovery_map) before choosing it. CCDC (Zhu & Woodcock 2014, doi 10.1016/j.rse.2014.01.011), which fits harmonic
models to every image instead of one value a year, is not here.
"""

import ee

DIRECTIONS = ('decrease', 'increase')
SORTS = ('greatest', 'fastest', 'newest')  # the change of each pixel: of the greatest magnitude, the shortest or the last
BANDS = ['year', 'magnitude', 'duration_years', 'pre_value', 'rate', 'rmse', 'n_segments', 'year_latest']
# the parameters of LandTrendr in Earth Engine, as Kennedy et al. (2018), table 1
PARAMS = {'maxSegments': 6, 'spikeThreshold': 0.9, 'vertexCountOvershoot': 3, 'preventOneYearRecovery': True,
          'recoveryThreshold': 0.25, 'pvalThreshold': 0.05, 'bestModelProportion': 0.75, 'minObservationsNeeded': 6}
MAX_SEGMENTS = PARAMS['maxSegments']
MIN_OBSERVATIONS = PARAMS['minObservationsNeeded']
RECOVERY_THRESHOLD = PARAMS['recoveryThreshold']
PVAL_THRESHOLD = PARAMS['pvalThreshold']
SHORT_SERIES = 15  # years: fewer, a warning (LandTrendr was built and tested on series of 20 years or more)
NO_VERTEX_SHARE = 0.2  # a warning when more of the pixels with a model have no vertex
FROM_FIRST_SHARE = 0.2  # a warning when more of the pixels with a change have it from their first year with a value
FROM_FIRST_LEFT = 0.05  # change_years advised: from the year that leaves this share of them at most (first_seen); and «≤ 1986»
# needs that at most this share of the changes of that year start later than the first year with a value (years_text)
CHANGE_BANDS = ['year', 'magnitude', 'duration_years', 'pre_value', 'rate', 'year_latest']  # no value without a change
# years: the changes that last this at most are abrupt in the summary, the longer ones gradual (LT-GEE maps as abrupt
# disturbances those of less than 4 years: https://emapr.github.io/LT-GEE/working-with-outputs.html)
ABRUPT_YEARS = 3


def _fraction(value, name, default, text):
	"""VALUE (DEFAULT when None) as a number above 0 and at most 1: ValueError with TEXT otherwise."""
	if value is None:
		return default
	try:
		value = float(value)
	except (TypeError, ValueError):
		raise ValueError(f'{name}: {text}') from None
	if not 0 < value <= 1:
		raise ValueError(f'{name}: {text}')
	return value


def check(direction, min_magnitude, max_segments, years, recovery_threshold=None, pval_threshold=None):
	"""(direction, min_magnitude, max_segments, recovery_threshold, pval_threshold) checked before Earth Engine:
	ValueError for a direction other than DIRECTIONS, a negative min_magnitude, max_segments outside 1 to 10, a
	recovery_threshold or pval_threshold outside (0, 1], or a period of fewer than MIN_OBSERVATIONS years (YEARS: those
	of the period)."""
	direction = str(direction or 'decrease').lower()
	if direction not in DIRECTIONS:
		raise ValueError(f"direction: 'decrease' (the disturbance lowers the variable, e.g. the NDVI) or 'increase', not "
		                 f'{direction!r}')
	if min_magnitude is not None:
		try:
			min_magnitude = float(min_magnitude)
		except (TypeError, ValueError):
			raise ValueError('min_magnitude: the smallest change to keep, a positive number in the unit of the '
		                 'variable') from None
		if min_magnitude < 0:
			raise ValueError('min_magnitude: the smallest change to keep, as a positive number (its direction is that of '
			                 'direction)')
	try:
		max_segments = int(max_segments if max_segments is not None else MAX_SEGMENTS)
	except (TypeError, ValueError):
		raise ValueError('max_segments: a whole number from 1 to 10') from None
	if not 1 <= max_segments <= 10:
		raise ValueError('max_segments: a whole number from 1 to 10')
	if years < MIN_OBSERVATIONS:
		raise ValueError(f'LandTrendr needs at least {MIN_OBSERVATIONS} years with a value on each pixel: the period has '
		                 f'{years}; give a longer one')
	recovery_threshold = _fraction(recovery_threshold, 'recovery_threshold', RECOVERY_THRESHOLD,
	                               'a number above 0 and at most 1: a recovery faster than 1 / recovery_threshold years '
	                               'is refused (0.25: 4 years at least; 1: a year)')
	pval_threshold = _fraction(pval_threshold, 'pval_threshold', PVAL_THRESHOLD,
	                           'a p-value above 0 and at most 1: the models whose F test has a greater p-value are '
	                           'refused (0.05; e.g. 0.1 with few years)')
	return direction, min_magnitude, max_segments, recovery_threshold, pval_threshold


def check_filters(sort=None, max_duration=None, change_years=None, first=None, last=None):
	"""(sort, max_duration, change_years) checked before Earth Engine: ValueError for a SORT other than SORTS, a
	MAX_DURATION that is not a whole number of years from 1, or CHANGE_YEARS that are not (first, last), in order, with
	some year in which a change can start in the period of FIRST to LAST (years): from its second one."""
	sort = str(sort or SORTS[0]).lower()
	if sort not in SORTS:
		raise ValueError("sort: the change of each pixel, 'greatest' (its magnitude; default), 'fastest' (the shortest, "
		                 f"and of those the greatest) or 'newest' (the last one), not {sort!r}")
	if max_duration is not None:
		words = 'max_duration: the most years that the change lasts, a whole number from 1 (e.g. 3, the abrupt changes)'
		try:
			whole = int(max_duration)
			if whole != float(max_duration) or whole < 1:
				raise ValueError
		except (TypeError, ValueError, OverflowError):
			raise ValueError(words) from None
		max_duration = whole
	if change_years is not None:
		words = 'change_years: the first and the last year in which the change starts, e.g. [2012, 2020]'
		try:
			a, b = (int(str(y)) for y in change_years)
		except (TypeError, ValueError):
			raise ValueError(words) from None
		if a > b:
			raise ValueError(f'{words}: {a} is after {b}')
		if first is not None and last is not None and (b <= first or a > last):
			raise ValueError(f'{words}: no change can start in {a}-{b} in a series of {first} to {last} (its first year '
			                 f'is the one before the first change: {first + 1} to {last})')
		change_years = [a, b]
	return sort, max_duration, change_years


def params(max_segments=MAX_SEGMENTS, recovery_threshold=RECOVERY_THRESHOLD, pval_threshold=PVAL_THRESHOLD):
	"""The parameters of LandTrendr of a call: PARAMS with those given."""
	return dict(PARAMS, maxSegments=int(max_segments), recoveryThreshold=float(recovery_threshold),
	            pvalThreshold=float(pval_threshold))


def image(yearly, direction='decrease', min_magnitude=None, max_segments=MAX_SEGMENTS,
          recovery_threshold=RECOVERY_THRESHOLD, pval_threshold=PVAL_THRESHOLD, sort='greatest', max_duration=None,
          change_years=None):
	"""ee.Image of the BANDS of the change in DIRECTION of each pixel of YEARLY ([(year, ee.Image of one band, the value
	of that year)]) with LandTrendr (see the module), the band 'shortest' (the fewest years that the change can have lasted,
	which is duration_years without a gap of the images), the band 'from_first' (1 when it starts at the first year with a
	value of the pixel, so its start was not seen) and the band 'kept': 1 where the pixel has one that passes
	MIN_MAGNITUDE, MAX_DURATION and CHANGE_YEARS and starts at a vertex inside the period (the model has 2 segments or
	more), else 0 (see split); of several, the one of SORT (SORTS). Masked where LandTrendr has no model or the pixel has
	fewer than MIN_OBSERVATIONS years with a value (Earth Engine fits a line, or even a change, to 3 of them)."""
	sign = -1 if direction == 'decrease' else 1  # LandTrendr takes a disturbance as a rise of its first band
	col = ee.ImageCollection.fromImages([
		ee.Image(img).multiply(sign).rename('value').toFloat().set('system:time_start',
		                                                            ee.Date.fromYMD(int(y), 7, 1).millis())
		for y, img in yearly])
	lt = ee.Algorithms.TemporalSegmentation.LandTrendr(timeSeries=col, **params(max_segments, recovery_threshold,
	                                                                                 pval_threshold))
	arr = lt.select('LandTrendr')  # rows: year, value, fitted value, is a vertex; a column per year with a value
	arr = arr.updateMask(arr.arrayLength(1).gte(MIN_OBSERVATIONS))
	observed = arr.arraySlice(0, 0, 1)
	following = observed.arraySlice(1, 1, None).arrayCat(observed.arraySlice(1, -1, None), 1)  # the next year with a value
	before = observed.arraySlice(1, 0, 1).arrayCat(observed.arraySlice(1, 0, -1), 1)  # and the one before
	is_vertex = arr.arraySlice(0, 3, 4)
	vertices = arr.arrayCat(following, 0).arrayCat(before, 0).arrayMask(is_vertex)
	vertices = vertices.updateMask(vertices.arrayLength(1).gte(2))  # a pixel with a model: one segment at least
	left, right = vertices.arraySlice(1, 0, -1), vertices.arraySlice(1, 1, None)
	start_year, end_year = left.arraySlice(0, 0, 1), right.arraySlice(0, 0, 1)
	start_value, end_value = left.arraySlice(0, 2, 3), right.arraySlice(0, 2, 3)
	latest = left.arraySlice(0, 4, 5)
	change = end_value.subtract(start_value)  # positive: the disturbance (in the flipped series)
	duration = end_year.subtract(start_year)
	# the shortest it can have been: from the latest year of its start to the year after the last value before its end
	least = right.arraySlice(0, 5, 6).subtract(latest).add(2).max(1)
	passes = change.gt(0)  # a change in the direction of the disturbance
	if min_magnitude:
		passes = passes.And(change.gte(float(min_magnitude)))
	if max_duration:
		passes = passes.And(least.lte(int(max_duration)))
	if change_years:
		passes = passes.And(latest.gte(int(change_years[0]))).And(start_year.add(1).lte(int(change_years[1])))
	# the order: the first one is the change of the pixel; those that do not pass, after all the others
	if sort == 'fastest':  # of the same duration, the greatest: its share of the greatest one, below 1 year
		top = change.abs().arrayReduce(ee.Reducer.max(), [1]).arrayGet([0, 0]).max(1e-30)
		key = least.toDouble().subtract(change.toDouble().divide(top).multiply(0.5))
	elif sort == 'newest':
		key = start_year.toDouble().multiply(-1)
	else:
		key = change.toDouble().multiply(-1)
	order = passes.Not().arrayCat(key, 0)
	ranked = _first(start_year.arrayCat(change, 0).arrayCat(duration, 0).arrayCat(start_value, 0).arrayCat(latest, 0)
	                .arrayCat(least, 0).arrayCat(passes, 0), order)
	flat = ranked.arrayProject([0]).arrayFlatten([['start', 'change', 'duration', 'pre', 'latest', 'least', 'passes']])
	magnitude = flat.select('change').multiply(sign)
	duration_years = flat.select('duration')
	out = ee.Image.cat([
		flat.select('start').add(1).rename('year'),
		magnitude.rename('magnitude'),
		duration_years.rename('duration_years'),
		flat.select('pre').multiply(sign).rename('pre_value'),
		magnitude.divide(duration_years).rename('rate'),
		lt.select('rmse').updateMask(vertices.arrayLength(1).mask()).rename('rmse'),  # 0 where there is no model
		vertices.arrayLength(1).subtract(1).rename('n_segments'),
		flat.select('latest').rename('year_latest'),
	]).toFloat()
	keep = flat.select('passes').eq(1).And(vertices.arrayLength(1).gte(3))  # a vertex inside: two segments at least
	from_first = flat.select('start').eq(observed.arrayGet([0, 0]))
	return out.addBands(flat.select('least').rename('shortest').toFloat()).addBands(
		from_first.rename('from_first').toFloat()).addBands(keep.rename('kept').toFloat())


def _first(segments, order):
	"""The column of SEGMENTS (rows x segments) first by the two rows of ORDER: the first one (0 before 1), then the
	second one, from the lowest."""
	by_key = order.arraySlice(0, 1, 2)
	failed = order.arraySlice(0, 0, 1)
	some = failed.arrayReduce(ee.Reducer.min(), [1]).arrayGet([0, 0]).eq(0)  # one passes: only those that do
	inside = failed.eq(0).Or(some.Not())
	return segments.arrayMask(inside).arraySort(by_key.arrayMask(inside)).arraySlice(1, 0, 1)


def what(sort='greatest', direction='decrease', max_duration=None, change_years=None):
	"""The change that a map has, in its titles: 'Greatest decrease', 'Newest decrease of 3 years at most, started in
	2012-2020'."""
	text = f'{sort.capitalize()} {direction}'
	if max_duration:
		text += f" of {max_duration} year{'s' if max_duration > 1 else ''} at most"
	if change_years:
		a, b = change_years
		text += f", started in {a if a == b else f'{a}-{b}'}"
	return text + (',' if change_years else '')


def years_label(year, latest):
	"""The year of a change as the tools write it: '2016', or '2011-2013' when it can have started in any of them."""
	return f'{int(year)}' if not latest > year else f'{int(year)}-{int(latest)}'


def years_text(row):
	"""The years of ROW (of the 'starts' of summary) as the texts and the legends write them: its 'years', or '≤ 1986'
	when its changes start at the first year with a value of their pixels (all but FROM_FIRST_LEFT of them), so that
	their start was not seen."""
	if row.get('from_first') and row['pixels'] - row['from_first'] <= FROM_FIRST_LEFT * row['pixels']:
		return '≤ ' + row['years'].split('-')[-1]
	return row['years']


def open_start(found):
	"""Whether the oldest year of the map of the summary FOUND is '≤ 1986' (as years_text), for its legend: not when its
	colour also has changes in a gap of the images (1986-1988), which may have started after that year."""
	rows = (found or {}).get('starts') or []
	oldest = [r for r in rows if r['years'].split('-')[0] == rows[0]['years'].split('-')[0]]
	pixels = sum(r['pixels'] for r in oldest)
	unseen = sum(r.get('from_first') or 0 for r in oldest if '-' not in r['years'])
	return unseen > 0 and pixels - unseen <= FROM_FIRST_LEFT * pixels


def first_seen(found):
	"""The first year to give in change_years for the changes whose start was seen: the earliest one that leaves at most
	FROM_FIRST_LEFT of them from the first year with a value of their pixels; None without any, or when it would also leave
	out more than FROM_FIRST_SHARE of the changes whose start was seen (pixels first seen in the middle of the series)."""
	rows = [(int(r['years'].split('-')[-1]), r['pixels'], r.get('from_first') or 0) for r in found.get('starts') or []]
	for year in sorted({r[0] + 1 for r in rows}):  # change_years keeps a change of 2011-2013 from 2013 on
		left = [r for r in rows if r[0] >= year]
		if left and sum(r[2] for r in left) <= FROM_FIRST_LEFT * sum(r[1] for r in left):
			seen, lost = (sum(r[1] - r[2] for r in some) for some in (rows, [r for r in rows if r[0] < year]))
			return year if lost <= FROM_FIRST_SHARE * seen else None
	return None


def first_text(found, direction, last):
	"""The warning of the changes of the summary FOUND whose start was not seen, or None when they are FROM_FIRST_SHARE of
	the pixels with a change at most. LAST: the last year of the series, or of the change_years given."""
	share = found['from_first'] / found['pixels'] if found.get('from_first') else 0
	if share <= FROM_FIRST_SHARE:
		return None
	top = sorted((r for r in found['starts'] if r.get('from_first')), key=lambda r: -r['from_first'])[:3]
	year = first_seen(found)
	year = year if year and year <= last else None
	return (f"the start of the change was not seen on {int(100 * share + 0.5)} % of the area with a change (most dated in "
	        f"{', '.join(r['years'] for r in top)}): it starts at the first year with data, where LandTrendr always puts a "
	        f"vertex. It may be older, or come from a {'low' if direction == 'increase' else 'high'} first year: do not "
	        'read that year as the date of the change. Give an earlier start, if there are images'
	        + (f', or change_years [{year}, {last}], the changes whose start was seen' if year else ''))


def summary(out, counts, pixel_ha=None, shortest=None, from_first=None):
	"""The summary of the bands OUT and the COUNTS of split (SHORTEST: the band of image, else the duration without the gap
	at its start; FROM_FIRST: that band of image): {'pixels' (with a change), 'years': {year: those whose
	change starts that year at the earliest}, 'magnitude_median', 'abrupt_share' (those of duration_years 1),
	'modelled', 'no_vertex', 'no_vertex_share'} and, with the years in a gap as 2011-2013 (years_label), 'starts':
	[{'years', 'pixels', 'abrupt', 'gradual'}] (abrupt: those that can have lasted ABRUPT_YEARS
	at most; the others gradual), their totals 'abrupt' and 'gradual', 'abrupt_max_years' and 'in_a_gap' (the pixels whose year is
	one of several). With FROM_FIRST, 'from_first' (the pixels whose change starts at their first year with a value) and
	'from_first_share', and from_first in each of 'starts' if there are any. With PIXEL_HA, the hectares of a pixel, 'ha'
	too, and in each of 'starts' (with abrupt_ha, gradual_ha and from_first_ha)."""
	import numpy as np
	have = np.isfinite(out['year'])
	n = int(have.sum())
	year, latest = out['year'][have].astype(int), out['year_latest'][have].astype(int)
	abrupt = (out['duration_years'][have] - (latest - year) if shortest is None else shortest[have]) <= ABRUPT_YEARS
	unseen = np.zeros(n, bool) if from_first is None else from_first[have] == 1
	starts = []
	for a, b in sorted(set(zip(year.tolist(), latest.tolist()))):
		these = (year == a) & (latest == b)
		row = {'years': years_label(a, b), 'pixels': int(these.sum()), 'abrupt': int((these & abrupt).sum()),
		       'gradual': int((these & ~abrupt).sum())}
		if unseen.any():
			row['from_first'] = int((these & unseen).sum())
		if pixel_ha:
			row.update({k: round(row[n] * pixel_ha, 2) for k, n in (('ha', 'pixels'), ('abrupt_ha', 'abrupt'),
			                                                        ('gradual_ha', 'gradual'), ('from_first_ha', 'from_first'))
			            if n in row})
		starts.append(row)
	share = counts['no_vertex'] / counts['modelled'] if counts['modelled'] else None
	res = {'pixels': n, 'years': {int(y): int((year == y).sum()) for y in sorted(set(year.tolist()))},
	       'magnitude_median': float(np.median(out['magnitude'][have])) if n else None,
	       'abrupt_share': float((out['duration_years'][have] == 1).mean()) if n else None,
	       'modelled': counts['modelled'], 'no_vertex': counts['no_vertex'],
	       'no_vertex_share': round(share, 4) if share is not None else None,
	       'starts': starts, 'abrupt': int(abrupt.sum()), 'gradual': int((~abrupt).sum()),
	       'abrupt_max_years': ABRUPT_YEARS, 'in_a_gap': int((latest > year).sum())}
	if from_first is not None:
		res.update(from_first=int(unseen.sum()), from_first_share=round(float(unseen.mean()), 4) if n else None)
	return dict(res, ha=round(n * pixel_ha, 2), pixel_ha=pixel_ha) if pixel_ha else res


def main_years(found, kind='pixels', most=5):
	"""[(years, pixels)] of the MOST years with most changes of the summary FOUND: of all of them, or of KIND 'abrupt'
	or 'gradual'; the years as years_text."""
	rows = [(years_text(r), r[kind]) for r in found.get('starts') or [] if r[kind]]
	return sorted(rows, key=lambda x: (-x[1], x[0]))[:most]


def amount(found, pixels):
	"""PIXELS as the texts give them: in hectares when the summary FOUND has them, else in pixels."""
	ha = found.get('pixel_ha')
	return f'{pixels * ha:,.0f} ha' if ha and pixels * ha >= 10 else f'{pixels * ha:,.2g} ha' if ha else f'{pixels:,} pixels'


def sentences(found):
	"""What the summary FOUND says of when the changes started, a sentence for the abrupt ones and one for the gradual
	ones, with their main years, and one for those whose start was not seen: ['abrupt (3 years at most): 3,244 ha, most from 2016 (875 ha), ...', ...]."""
	limit = found.get('abrupt_max_years', ABRUPT_YEARS)
	out = []
	for kind, words in (('abrupt', f'abrupt ({limit} years at most)'), ('gradual', f'gradual (more than {limit} years)')):
		if found.get(kind):
			top = ', '.join(f'{y} ({amount(found, n)})' for y, n in main_years(found, kind, 3))
			out.append(f'{words}: {amount(found, found[kind])}, most from {top}')
	if found.get('from_first'):
		out.append(f"start not seen: {amount(found, found['from_first'])} ({int(100 * found['from_first'] / found['pixels'] + 0.5)} %), "
		           'from the first year with data of their pixels (≤: that year or before); they may have lasted longer')
	return out


def split(got):
	"""The bands GOT ({band: array}, those of image with 'kept') as written: the CHANGE_BANDS without value where kept is
	not 1 (no change in the direction, smaller than min_magnitude, or a model without a vertex), rmse and n_segments on
	every pixel with a model; and the counts {'modelled': pixels with a model, 'no_vertex': those of one segment}."""
	import numpy as np
	kept = got['kept'] == 1
	modelled = np.isfinite(got['n_segments'])
	out = {b: np.where(kept, got[b], np.nan) if b in CHANGE_BANDS else np.where(modelled, got[b], np.nan)
	       for b in BANDS}
	return out, {'modelled': int(modelled.sum()), 'no_vertex': int((modelled & (got['n_segments'] == 1)).sum())}
