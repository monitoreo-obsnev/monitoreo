"""The breaks of the annual series of each pixel with LandTrendr (Kennedy et al. 2010, doi 10.1016/j.rse.2010.07.008; in
Earth Engine, Kennedy et al. 2018, doi 10.3390/rs10050691): services.breaks_map.

LandTrendr fits to the yearly values of each pixel (one value a year: the METRIC of the images of each year, within a
season) a series of straight segments joined at vertices, with at most MAX_SEGMENTS, removing spikes (a value that
departs and returns the next year) and keeping the simplest model whose fit is close to that of the best (its
parameters, PARAMS, those of Kennedy et al. 2018). The greatest change of the variable in the DIRECTION of the
disturbance ('decrease': a loss, the NDVI after a fire; 'increase': e.g. the bare soil index) is that of the segment
with the greatest change in that direction: its bands are

- year: the first year of the change, the year after the vertex where it starts (the vertex is the last year before
  it), as LandTrendr's year of detection: a fire of September 2022 seen in the summers is a change of year 2023;
- magnitude: the change of the fitted value over the segment (end - start: negative for a decrease), in the unit of
  the variable;
- duration_years: the years of the segment (1: abrupt, a fire, a harvest; several: gradual, a dieback, a drought);
- pre_value: the fitted value at its start, the value before the change;
- rate: magnitude / duration_years, per year;
- rmse: the root mean square error of the fit of the whole series (LandTrendr's), in the unit of the variable;
- n_segments: the segments of the model of the pixel.

A pixel without a change in that direction, or with fewer than MIN_OBSERVATIONS years with a value, has no value. A
pixel whose model has no vertex inside the period (one segment: a straight line from its first year to its last) has
no change either: its line is not a break, and a fire in the middle of the period on such a pixel would be read as a
slow loss over the whole period. Its bands rmse and n_segments (1) are kept, its other bands have no value
(services.breaks_map counts them, and warns above NO_VERTEX_SHARE of the pixels with a model). LandTrendr keeps only
the models whose F test has a p-value below PVAL_THRESHOLD, and refuses a recovery faster than 1 / RECOVERY_THRESHOLD
years (Kennedy et al. 2018, table 1: 0.25, a recovery of 4 years at least): with few years (fewer than SHORT_SERIES,
LandTrendr was built and tested on series of 20 years or more) or a fast recovery (a Mediterranean shrubland after a
fire), every model with a vertex may be refused, and the pixel keeps the line. recovery_threshold (1: a recovery of
a year allowed) and pval_threshold (e.g. 0.1) relax them. A
change is not a disturbance: LandTrendr finds the greatest segment of every pixel, also of the noise of an undisturbed
one. Give min_magnitude (in the unit of the variable, as a positive number) to keep only the changes at least that big
(e.g. the NDVI loss of a fire, 0.1 or more), and see its distribution over an undisturbed area (as the control ring of
recovery_map) before choosing it. CCDC (Zhu & Woodcock 2014, doi 10.1016/j.rse.2014.01.011), which fits harmonic
models to every image instead of one value a year, is not here.
"""

import ee

DIRECTIONS = ('decrease', 'increase')
BANDS = ['year', 'magnitude', 'duration_years', 'pre_value', 'rate', 'rmse', 'n_segments']
# the parameters of LandTrendr in Earth Engine, as Kennedy et al. (2018), table 1
PARAMS = {'maxSegments': 6, 'spikeThreshold': 0.9, 'vertexCountOvershoot': 3, 'preventOneYearRecovery': True,
          'recoveryThreshold': 0.25, 'pvalThreshold': 0.05, 'bestModelProportion': 0.75, 'minObservationsNeeded': 6}
MAX_SEGMENTS = PARAMS['maxSegments']
MIN_OBSERVATIONS = PARAMS['minObservationsNeeded']
RECOVERY_THRESHOLD = PARAMS['recoveryThreshold']
PVAL_THRESHOLD = PARAMS['pvalThreshold']
SHORT_SERIES = 15  # years: fewer, a warning (LandTrendr was built and tested on series of 20 years or more)
NO_VERTEX_SHARE = 0.2  # a warning when more of the pixels with a model have no vertex
CHANGE_BANDS = ['year', 'magnitude', 'duration_years', 'pre_value', 'rate']  # no value where there is no change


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


def params(max_segments=MAX_SEGMENTS, recovery_threshold=RECOVERY_THRESHOLD, pval_threshold=PVAL_THRESHOLD):
	"""The parameters of LandTrendr of a call: PARAMS with those given."""
	return dict(PARAMS, maxSegments=int(max_segments), recoveryThreshold=float(recovery_threshold),
	            pvalThreshold=float(pval_threshold))


def image(yearly, direction='decrease', min_magnitude=None, max_segments=MAX_SEGMENTS,
          recovery_threshold=RECOVERY_THRESHOLD, pval_threshold=PVAL_THRESHOLD):
	"""ee.Image of the BANDS of the greatest change in DIRECTION of each pixel of YEARLY ([(year, ee.Image of one band,
	the value of that year)]) with LandTrendr (see the module), and the band 'kept': 1 where that change is in DIRECTION,
	at least MIN_MAGNITUDE and starts at a vertex inside the period (the model has 2 segments or more), else 0 (see
	split). Masked where LandTrendr has no model."""
	sign = -1 if direction == 'decrease' else 1  # LandTrendr takes a disturbance as a rise of its first band
	col = ee.ImageCollection.fromImages([
		ee.Image(img).multiply(sign).rename('value').toFloat().set('system:time_start',
		                                                            ee.Date.fromYMD(int(y), 7, 1).millis())
		for y, img in yearly])
	lt = ee.Algorithms.TemporalSegmentation.LandTrendr(timeSeries=col, **params(max_segments, recovery_threshold,
	                                                                                 pval_threshold))
	arr = lt.select('LandTrendr')  # rows: year, value, fitted value, is a vertex; a column per year
	vertices = arr.arrayMask(arr.arraySlice(0, 3, 4))
	vertices = vertices.updateMask(vertices.arrayLength(1).gte(2))  # a pixel with a model: one segment at least
	left, right = vertices.arraySlice(1, 0, -1), vertices.arraySlice(1, 1, None)
	start_year, end_year = left.arraySlice(0, 0, 1), right.arraySlice(0, 0, 1)
	start_value, end_value = left.arraySlice(0, 2, 3), right.arraySlice(0, 2, 3)
	change = end_value.subtract(start_value)  # positive: the disturbance (in the flipped series)
	duration = end_year.subtract(start_year)
	segments = start_year.arrayCat(change, 0).arrayCat(duration, 0).arrayCat(start_value, 0)
	greatest = segments.arraySort(change.multiply(-1)).arraySlice(1, 0, 1)
	flat = greatest.arrayProject([0]).arrayFlatten([['start', 'change', 'duration', 'pre']])
	magnitude = flat.select('change').multiply(sign)
	duration_years = flat.select('duration')
	out = ee.Image.cat([
		flat.select('start').add(1).rename('year'),
		magnitude.rename('magnitude'),
		duration_years.rename('duration_years'),
		flat.select('pre').multiply(sign).rename('pre_value'),
		magnitude.divide(duration_years).rename('rate'),
		lt.select('rmse').rename('rmse'),
		vertices.arrayLength(1).subtract(1).rename('n_segments'),
	]).toFloat()
	keep = flat.select('change').gt(0)  # a change in the direction of the disturbance
	if min_magnitude:
		keep = keep.And(flat.select('change').gte(float(min_magnitude)))
	keep = keep.And(vertices.arrayLength(1).gte(3))  # a vertex inside the period: two segments at least
	return out.addBands(keep.rename('kept').toFloat())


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
