"""Time series of a variable over one or several regions, as the charts of MonitorEO: one value per step and region.

Each step (a day with images, 16 days, a month or a year of the period, within the season if there is one) is
reduced in time with METRIC (e.g. the mean of the NDVI of the images of each month), and then over each region with
STAT (e.g. its spatial mean, or its coefficient of variation, 'cv', in %: see composite). Every row also gives the number of images of the step and of valid pixels of the
region, so that steps with few clear observations can be told apart. With MIN_COVERAGE (a fraction, 0 to 1), the rows
also give the fraction of the pixels of the region with a valid value in the step (coverage: the valid pixels over the pixels of
the region kept by where and exclude_landcover), and the steps below it have no value: a month with clouds, shadow or
snow over most of the region gives the value of the few pixels left, which can be far from that of the region.

By day of the year (time_series with doy): the rows get the year and the day of the year of each step (with_doy), to
draw a line per year; or the seasonal profile (doy_profile), a metric between the years (over_years: e.g. the median)
of the values of each step of the year (each month, 16-day period or calendar day), a line per variable.
"""

import calendar
import csv
import datetime as dt
import math
import re
import time

import ee

from . import areas, composite, coverage as _coverage, sensors, variable

STEPS = ('daily', '16-day', 'monthly', 'annual')
COLUMNS = ['region', 'date', 'value', 'n_pixels', 'n_images']
MAX_ROWS = 4000      # rows per request to Earth Engine (getInfo returns at most 5000 elements)
MAX_STEPS = 120      # steps per request: reduced together, as the bands of one image
# the steps per request with the topographic correction (sensors.TOPOGRAPHIC), which fits two lines for each image: about those of a
# year in months or 16-day periods; a longer request had no capacity in Earth Engine (41 summers of Landsat in a park)
TOPOGRAPHIC_STEPS = {'annual': 5, 'monthly': 12, '16-day': 23, 'daily': 50}
TARGET_PIXELS = 1e6  # pixels per region and step for the automatic scale
SPLIT_ERRORS = ('too many concurrent', 'memory limit', 'timed out', 'computation timed out')
RETRY_ERRORS = ('429', 'quota', 'unavailable', '503', '500', 'deadline', 'internal error', 'capacity exceeded')
# «Earth Engine capacity exceeded.» is either a moment of overload, which passes, or a request that is too heavy (many images with
# the topographic correction), which fails every time: it is repeated once, and then split as those of SPLIT_ERRORS
CAPACITY = 'capacity exceeded'


def too_big(error, attempt=1):
	"""Whether the request that failed with ERROR has to be split instead of repeated whole: at once when Earth Engine runs out of
	memory or time (SPLIT_ERRORS), and when it has no capacity (CAPACITY), from its second failure (ATTEMPT, from 0)."""
	msg = str(error).lower()
	return any(s in msg for s in SPLIT_ERRORS) or (attempt > 0 and CAPACITY in msg)


def get_info(obj, retries=4, splits=False):
	"""obj.getInfo(), repeated (after 5, 10, 20 s) when Earth Engine is busy or overloaded (RETRY_ERRORS, e.g. 'Earth
	Engine capacity exceeded.'). With SPLITS, the caller can split the request: the errors that ask for it (too_big) are
	raised as soon as they do."""
	for attempt in range(retries):
		try:
			return obj.getInfo()
		except ee.EEException as e:
			if attempt == retries - 1 or not any(s in str(e).lower() for s in RETRY_ERRORS) or (splits and too_big(e, attempt)):
				raise
		time.sleep(2 ** attempt * 5)


def max_steps(spec, step, common=None):
	"""The steps of STEP of SPEC in each request: MAX_STEPS, or fewer with the topographic correction (TOPOGRAPHIC_STEPS). Not
	on common pixels (COMMON): each request has all the steps of the reference, so more requests only repeat them."""
	if sensors.topographic((spec or {}).get('quality')) and not common:
		return TOPOGRAPHIC_STEPS.get(step, TOPOGRAPHIC_STEPS['annual'])
	return MAX_STEPS


def bins(spec, step, region_geom=None):
	"""[(first day, day after the last)] ('YYYY-MM-DD') of the steps of the period (and season) of SPEC. The days
	('daily') are those with images over REGION_GEOM."""
	if step not in STEPS:
		raise ValueError(f"unknown step {step}: use {', '.join(STEPS)}")
	wins = composite.windows(spec['period'], spec['season'])
	if step == 'annual':
		out = [(ws, we) for _, ws, we in wins]
	elif step in ('monthly', '16-day'):
		out = [(bs, be) for w in wins for _, bs, be in composite.bins(w, step)]
	else:
		col = variable.collection(dict(spec, resample='nearest', where=None, exclude_landcover=None), region_geom,
		                          1e9).filter(composite.date_filter(wins))  # the days with images: no mask
		days = col.aggregate_array('system:time_start').map(lambda t: ee.Date(t).format('YYYY-MM-dd')).distinct().sort()
		out = []
		for d in days.getInfo():
			day = dt.date.fromisoformat(d)
			out.append((day, day + dt.timedelta(days=1)))
	return [(a.isoformat(), b.isoformat()) for a, b in out]


def auto_scale(spec, regions):
	"""Pixel size (m) for the statistics: that of the data, or bigger so that the biggest region has about
	TARGET_PIXELS pixels (rounded to 10, 20, 50, 100, 200, ... m); in a large area (more than areas.LARGE_AREA_KM2: a
	country, a biome, most seas), 1 to 10 km, never finer than the data (areas.default_scale)."""
	return areas.default_scale(variable.native_scale(spec), areas.max_area(regions), TARGET_PIXELS)


# MODIS: its products are on the sinusoidal grid of NASA (SR-ORG:6974), of pixels of these sizes (their nominal 250,
# 500 and 1000 m) from the corner (-20015109.354, 10007554.677): at the resolution of the data, the statistics are
# computed on that grid (see native_grid), each pixel once, not on pixels of 1000 m of the UTM zone, each of them the
# MODIS pixel of its centre (2-3 per MODIS pixel, some from outside the region: the 1-km cells of a land cover mixed
# their neighbours)
MODIS_CRS = 'SR-ORG:6974'
MODIS_PIXEL = {250: 231.656358263958, 500: 463.312716527917, 1000: 926.625433055833}
MODIS_ORIGIN = (-20015109.354, 10007554.677)


def native_grid(spec, scale):
	"""(crs, crs_transform) of the grid of the MODIS product of SPEC (a variable of the catalog of Modis) when SCALE is
	its resolution (see MODIS_PIXEL), or None (other data, or a coarser scale: the UTM grid of region_crs)."""
	if variable.kind(spec) != 'catalog':
		return None
	e = variable.entry_of(spec)
	if e.get('sensor') != 'Modis' or not str(e.get('col', '')).startswith('MODIS/'):
		return None
	m = float(e['m'])  # the nominal size (250, 500, 1000) or the real one (463) of the catalog
	pixel = next((p for k, p in MODIS_PIXEL.items() if abs(m - k) < 1e-6 or abs(m - p) < 1), None)
	if pixel is None or scale is None or abs(float(scale) - m) > 1e-6:
		return None
	return MODIS_CRS, [pixel, 0, MODIS_ORIGIN[0], 0, -pixel, MODIS_ORIGIN[1]]


# Coarse data (the climate: ERA5-Land, TerraClimate, CHIRPS, SPEIbase, WorldClim; the chlorophyll of the sea of MODIS;
# and any other data of about 1 km or more off the grid of MODIS): on UTM pixels of their size, each with the value of the data at its centre, the mean of a
# region of a few pixels depended on where that grid fell (Ordesa, 157 km², TMEAN of ERA5-Land of August 2026: 19.4 °C,
# and from 16.6 to 19.5 °C moving the grid, instead of 17.7 °C). They are reduced on pixels up to FINE_DIVISIONS times
# finer, each with the value of the data that covers it (not interpolated), so each pixel of the data weighs as its area
# in the region. Not on their own grid of degrees, whose pixels are smaller towards the poles and would all weigh the
# same, and which gives no value for a region much smaller than a pixel
COARSE_PIXEL = 900.0   # m: data of pixels of this size or bigger
FINE_DIVISIONS = 16.0


def is_coarse(spec, scale):
	"""Whether the statistics of SPEC at SCALE are computed on finer pixels (see COARSE_PIXEL): coarse data at their
	resolution, neither class codes nor on the grid of MODIS."""
	if scale is None or float(scale) < COARSE_PIXEL or variable.is_categorical(spec) or \
			variable.truthy(spec.get('categorical')) or native_grid(spec, scale):
		return False
	return abs(float(scale) - variable.native_scale(spec)) < 1e-6


def fine_pixel(scale, area=None):
	"""The pixel (m) on which coarse data of pixels of SCALE m are reduced over regions whose biggest feature has AREA m²:
	FINE_DIVISIONS times finer, or less in a big region (about TARGET_PIXELS pixels at most), never coarser than SCALE."""
	scale = float(scale)
	return min(scale, max(scale / FINE_DIVISIONS, math.sqrt((area or 0) / TARGET_PIXELS)))


def data_pixels(count, scale, pixel):
	"""COUNT pixels of PIXEL m as pixels of the data of SCALE m, at least 1 (n_pixels of coarse data: their fine pixels
	are not independent values); None and 0 as they are. Approximate: SCALE is the nominal pixel, at the equator, and
	those of a grid of degrees are narrower towards the poles; the pixels that the region only touches count too."""
	return max(1, math.floor(count * (pixel / scale) ** 2 + 0.5)) if count else count


# A region of fewer pixels of coarse data than these gets a warning. A convention, not a test: 10 pixels of ERA5-Land
# are about 1200 km², little more than one of ERA5 (31 km), whose meteorology it interpolates (Muñoz-Sabater et al. 2021)
FEW_PIXELS = 10
FEW_NAMED = 5  # the regions that the warning names; of the others, how many they are


def few_pixels(rows, spec, scale):
	"""The text of the warning of the regions of ROWS ([{region, n_pixels}], also with date or zone_label: a region, or
	each of its zones, has those of its step with the most) with data on fewer than FEW_PIXELS pixels of the coarse data
	of SPEC (is_coarse at their resolution), or None. The n_pixels of a SCALE finer than the data are counted as pixels
	of the data (data_pixels); with a coarser one, the values are those of the pixels of SCALE."""
	native = variable.native_scale(spec)
	if not is_coarse(spec, native):
		return None
	steps = {}  # the features of the same name: that of fewer pixels
	for r in rows:
		if r.get('n_pixels'):
			name = str(r['region']) + (f", {r['zone_label']}" if r.get('zone_label') else '')
			by = steps.setdefault(name, {})
			by[r.get('date')] = min(r['n_pixels'], by.get(r.get('date'), r['n_pixels']))
	few = [(name, data_pixels(max(by.values()), native, min(scale, native))) for name, by in steps.items()]
	few = sorted([(name, n) for name, n in few if n < FEW_PIXELS], key=lambda x: (x[1], x[0]))
	if not few:
		return None
	named = '; '.join(f'{name} (about {n})' for name, n in few[:FEW_NAMED])
	more = f'; and {len(few) - FEW_NAMED} more' if len(few) > FEW_NAMED else ''
	entry = variable.entry_of(spec) if variable.kind(spec) == 'catalog' else None
	data = entry['sensor'] if entry else 'the data'
	smoothed = 'between the shore and the open water' if sensors.of_water(entry) else 'the relief of a mountain area'
	return (f'Fewer than {FEW_PIXELS} pixels of {data} (of about {max(scale, native) / 1000:.3g} km) in: {named}{more}. The values '
	        'are those of a few big pixels, which smooth the differences within them '
	        f'(e.g. {smoothed}): compare them with field measurements before using their absolute values')


# A value on fewer of the pixels of the region than this fraction is that of a part of it: the charts draw its point
# hollow (hollow), as those of the steps that the warning of coverage.seen_in_part names. A convention, not a test: the half
# that the help of min_coverage suggests
LOW_COVERAGE = 0.5


def hollow(row):
	"""Whether the point of ROW (of series, with its coverage) is drawn hollow: its value is that of less than
	LOW_COVERAGE of the pixels of its region, or its step is one of those that a warning names because they see less of it,
	or of their days, than the others (low_coverage: coverage.seen_in_part and days_in_part)."""
	return row.get('value') is not None and (bool(row.get('low_coverage')) or
	                                         row.get('coverage') is not None and row['coverage'] < LOW_COVERAGE)


def partial(row):
	"""Whether the point of ROW (of a series marked by coverage.mark_partial) is drawn as a hollow diamond: its step is
	incomplete, because it is not over, the data end inside it, the period cuts it, the collection has a gap in it or the
	pixel filters take many of its images out."""
	return row.get('value') is not None and bool(row.get('partial'))


def extremes(rows, step, season=None, period=None, today=None):
	"""The highest, the lowest and the last step of each region (and variable) of ROWS, a series by STEP and SEASON:
	[{region, highest, lowest, last, left_out}], each step as {date, name (composite.step_name), value} and, in the highest
	and the lowest, ties: how many other steps have the same value. The steps that see less of the region, or of their days, than the others
	(low_coverage) and the incomplete ones (partial, and the years, seasons and months that the PERIOD (start, end) cuts or
	that are not over TODAY: classes.cut_steps) do not count: left_out, how many. Without the series with fewer than two whole
	steps with a value."""
	from . import classes
	cut = set()
	if period and all(period) and step in ('annual', 'monthly', '16-day'):
		wins = composite.windows([str(d)[:10] for d in period], season)
		steps = [(a.isoformat(), b.isoformat()) for w in wins for _, a, b in ([w] if step == 'annual' else composite.bins(w, step))]
		cut = {a for a, _ in classes.cut_steps(steps, step, period, season, today)}
	groups = {}
	for r in rows:
		if isinstance(r.get('value'), (int, float)) and math.isfinite(r['value']):
			groups.setdefault((r.get('region'), r.get('variable')), []).append(r)
	out = []
	for (region, name), found in groups.items():
		whole = sorted((r for r in found if not r.get('low_coverage') and not partial(r)
		                and str(r['date'])[:10] not in cut), key=lambda r: str(r['date']))
		if len(whole) < 2:
			continue

		def one(r, ties=True):
			n = sum(1 for x in whole if math.isclose(x['value'], r['value'], rel_tol=1e-9)) - 1 if ties else 0
			return {'date': str(r['date'])[:10], 'name': composite.step_name(r['date'], step, season), 'value': r['value'],
			        **({'ties': n} if n else {})}
		out.append({'region': region, **({'variable': name} if name else {}), 'highest': one(max(whole, key=lambda r: r['value'])),
		            'lowest': one(min(whole, key=lambda r: r['value'])), 'last': one(whole[-1], False),
		            'left_out': len(found) - len(whole)})
	return out


# The cloud mask of MAIAC (MCD19A2, the ARSL) has tests that keep the smoke and the dust, but at 1 km the brightness and
# the contrast of a dense plume compete with those of a cloud (Lyapustin et al. 2018), and pixels of smoke without clouds
# may be filtered as cloud (Ye et al. 2022). In the dust episode of March 2022 over Sierra Nevada, the 15th and 16th had
# images but no data (there may have been clouds too), while the optical depth of the dust of MERRA-2 was 0.60 and 1.12
# (0.01 the days before); that reanalysis assimilates, among others, the aerosols of MODIS of other algorithms (Randles et al. 2017)
DUST_REANALYSIS = 'NASA/GSFC/MERRA/aer/2, band DUEXTTAU'


def is_aerosols(spec):
	"""Whether the data of SPEC are the aerosols of MODIS (sensors.AEROSOLS_COL), of the catalog or by their ID."""
	if variable.kind(spec) == 'catalog':
		return variable.entry_of(spec).get('col') == sensors.AEROSOLS_COL
	return sensors.is_optical_depth(spec.get('collection'), variable.bands_of(spec) or spec.get('bands'))


def dust_warning(rows, spec):
	"""The text of the warning of the steps of ROWS ([{date, value, n_pixels, n_images}], maybe with coverage) of the
	aerosols of MODIS of SPEC (is_aerosols) that have images but no data, or few data for their region, or None: less
	than LOW_COVERAGE of the coverage of its best step, because the sea never has data and lowers that of every step of a
	coast (of the region itself with a single step, which has no other to compare with). A step without images is not one
	of them."""
	if not is_aerosols(spec):
		return None
	seen = [r for r in rows if r.get('n_images')]
	every = {str(r['date'])[:10] for r in seen}
	best = {}
	for r in seen:
		best[r.get('region')] = max(best.get(r.get('region'), 0), r.get('coverage') or 0)
	if len(every) < 2:
		best = dict.fromkeys(best, 1)
	few = sorted({str(r['date'])[:10] for r in seen if r.get('value') is None or not r.get('n_pixels') or
	              (r.get('coverage') is not None and r['coverage'] < LOW_COVERAGE * best[r.get('region')])})
	if not few:
		return None
	named = ', '.join(few[:FEW_NAMED]) + (', ...' if len(few) > FEW_NAMED else '')
	return (f'{len(few)} of the {len(every)} steps with images have no data, or data on few pixels of the region '
	        f'({named}). The cloud mask of the aerosols of MODIS can take dense dust or smoke for cloud, so '
	        'an episode may be missing there, and the means and the maxima may be too low. Compare those dates with the '
	        f'dust of the reanalysis MERRA-2 ({DUST_REANALYSIS}, on pixels of about 55 km)')


def region_crs(regions):
	"""The CRS of the statistics of REGIONS, on square pixels: WGS 84 / UTM zone of their centre or, for regions too
	wide for one (a whole biome), an equal-area CRS in metres (areas.auto_crs)."""
	return areas.auto_crs(regions.geometry())


def _stat_name(stat):
	"""Name of the output of the spatial reducer STAT for a single band image (mean, median, p95, stdDev, ...; for the
	coefficient of variation, that of its mean: see composite.ee_value_of)."""
	return composite.reducer(stat).getOutputs().getInfo()[0]


def check_min_coverage(min_coverage):
	"""MIN_COVERAGE as a number greater than 0 and at most 1, or None (not asked: 0, None, '' or false); ValueError if
	it is something else (e.g. 50: give 0.5)."""
	v = min_coverage
	if v is None or v is False or (isinstance(v, str) and v.strip().lower() in ('', 'none', 'null', 'false', 'off')):
		return None
	try:
		x = float(v)
	except (TypeError, ValueError):
		raise ValueError(f'min_coverage: give the smallest fraction of valid pixels of a step, e.g. 0.5, not {v!r}') from None
	if isinstance(v, bool) or not 0 <= x <= 1:
		raise ValueError(f'min_coverage: a fraction of the pixels of the region, from 0 to 1 (e.g. 0.5 for half), not {v!r}')
	return x or None


def table(spec, regions, step='monthly', metric='mean', stat='mean', scale=None, steps=None, crs=None, tile_scale=4,
          min_coverage=None, coverage=False, pixel=None, common=None):
	"""ee.FeatureCollection with a row (region, date, value, n_pixels, n_images) per step of STEPS (default: all
	the steps of the period) and region of REGIONS (an ee.FeatureCollection with a 'name' property), computed on
	pixels of SCALE metres in CRS (default: that of region_crs, the UTM zone of the regions). The steps are reduced
	over the regions in a single pass, as the bands of one image: with a reduction per step, Earth Engine went over the
	regions again for each one (96 months over the Sierra Nevada National Park took 5 minutes). With MIN_COVERAGE, the
	rows also have coverage, and those of the steps below it no value (see the module); with COVERAGE, the rows have
	it without a minimum (image_count). Coarse data at their resolution are reduced on pixels of PIXEL metres (default:
	that of fine_pixel for the regions), and n_pixels is about their area in pixels of the data (data_pixels). The rows of
	a sum whose pixel filters take images out (variable.filtered_sum) also have observed: the fraction of the images of
	each pixel that it adds, their mean over the region (see coverage.mark_partial). COMMON (see common_reference): each pixel
	minus its own mean of the reference, plus the mean of those of the region."""
	min_coverage = check_min_coverage(min_coverage)
	coverage = bool(coverage) or min_coverage is not None
	if variable.kind(spec) == 'image':
		raise ValueError('a fixed image has no time series')
	geom = regions.geometry()
	scale = scale or auto_scale(spec, regions)
	crs = crs or region_crs(regions)
	native = native_grid(spec, scale)  # MODIS at its resolution: on its own grid
	fine = is_coarse(spec, scale)  # coarse data: on finer pixels, so that each of theirs weighs as its area in the region
	if fine:
		pixel = pixel or fine_pixel(scale, areas.max_area(regions))
	grid = {'crs': native[0], 'crsTransform': native[1]} if native else {'scale': pixel if fine else scale, 'crs': crs}
	spec = variable.with_metric(spec, metric)
	variable.filled(spec, regions, steps, step)
	col = variable.collection(spec, geom, scale)
	composite.check_metric(metric)
	variable.check_step(spec, step, metric)  # the snow melt-out day, the GPP: one per year
	# the statistic count is the number of pixels: once (Earth Engine refuses two outputs count)
	only_count = str(stat).strip().lower() == 'count'
	sred = ee.Reducer.count() if only_count else composite.reducer(stat).combine(ee.Reducer.count(), '', True)
	out = _stat_name(stat)
	steps = steps if steps is not None else bins(spec, step, geom)
	bands = [f's{i}' for i in range(len(steps))]
	images = [variable.step_image(spec, col, a, b) for a, b in steps]
	if common:
		used = list(dict.fromkeys(common['part_of'][a] for a, _ in steps))
		own = {p: _own_mean(common, p, regions, geom, scale) for p in used}
		images = [i.subtract(own[common['part_of'][a]]) for i, (a, _) in zip(images, steps)]
		# their mean over the region, a property of each feature, on all the pixels that have one
		regions = ee.Image.cat([own[p].rename(f'own{k}') for k, p in enumerate(used)] + [
			ee.Image(1).rename('own')]).reduceRegions(collection=regions, reducer=ee.Reducer.mean(), **grid,
		                                          tileScale=tile_scale)
	img = ee.Image.cat([i.rename(band) for i, band in zip(images, bands)])
	days = variable.sum_days(spec)  # images of several days: those with some of them in the step
	every = variable.unfiltered(spec, geom, scale)
	if every is not None:  # the fraction of the images of its pixels that the sum of each step adds (observed), apart
		shares = [composite.share(col, every, a, b, days).rename(f'observed{i}') for i, (a, b) in enumerate(steps)]
		# (with a band more: the output of a single one would be called mean)
		regions = ee.Image.cat(shares + [ee.Image(1).rename('observed')]).reduceRegions(
			collection=regions, reducer=ee.Reducer.mean(), **grid, tileScale=tile_scale)
	if coverage:  # the pixels of each region (those that where and exclude_landcover keep), apart:
		# a band more would change the names of the outputs of the steps (those of count are the names of the bands)
		kept = variable.mask(spec, geom, scale) if variable.kind(spec) == 'catalog' or spec.get('where') or \
			spec.get('exclude_landcover') else None
		total = (kept if kept is not None else ee.Image(1)).rename('total')

		def with_total(f):
			f = ee.Feature(f)
			# with the reducer of the steps, which counts the pixels as they do (with mean or median, also those that
			# the region only touches): with count alone, the region would have fewer pixels than its steps
			n = total.reduceRegion(sred, f.geometry(), **grid, maxPixels=1e13,
			                       tileScale=tile_scale).get('total' if only_count else 'total_count')
			return f.set('total_count', ee.Algorithms.If(n, n, 0))

		regions = regions.map(with_total)
	stats = img.reduceRegions(collection=regions, reducer=sred, **grid, tileScale=tile_scale)
	prefix = [f'{band}_' if len(bands) > 1 else '' for band in bands]  # a single band keeps the names of the outputs
	# the output count of each step: with the reducer count alone over several bands, the name of its band (s0, s1...)
	counted = [band if only_count and len(bands) > 1 else p + 'count' for band, p in zip(bands, prefix)]

	def pixels_of(n):  # data_pixels, in Earth Engine
		if not fine:
			return n
		whole = ee.Number(n).multiply((pixel / scale) ** 2).add(0.5).floor().max(1)
		return ee.Algorithms.If(n, ee.Algorithms.If(ee.Number(n).gt(0), whole, 0), n)

	def row(f, i, p, a, sizes):
		n = pixels_of(f.get(counted[i]))
		value = n if only_count else composite.ee_value_of(f, stat, out, p)
		if common:  # back to the unit and the level of the variable
			level = f.get(f"own{used.index(common['part_of'][a])}")
			value = ee.Algorithms.If(ee.Algorithms.IsEqual(value, None), None, ee.Algorithms.If(
				ee.Algorithms.IsEqual(level, None), None, ee.Number(value).add(level)))
		if fine and str(stat).strip().lower() == 'sum':  # over the pixels of the data, not over the finer ones
			value = ee.Algorithms.If(value, ee.Number(value).multiply((pixel / scale) ** 2), value)
		props = {'region': f.get('name'), 'date': a, 'value': value, 'n_pixels': n,
		         'n_images': sizes.get(i)}
		if every is not None:
			props['observed'] = f.get(f'observed{i}')
		if coverage:  # the fraction of the pixels of the region with a value (none without its count)
			total, valid = ee.Number(f.get('total_count')), f.get(counted[i])
			cover = ee.Algorithms.If(valid, ee.Algorithms.If(total.gt(0), ee.Number(valid).divide(total), 0), None)
			props['coverage'] = cover
			if min_coverage is not None:
				props['value'] = ee.Algorithms.If(ee.Algorithms.IsEqual(cover, None), props['value'], ee.Algorithms.If(
					ee.Number(cover).gte(min_coverage), props['value'], None))
		return ee.Feature(None, props)

	def rows(f):
		f = ee.Feature(f)
		sizes = variable.step_sizes(spec, f.geometry(), steps)  # the images of this region, not those of all of them
		return ee.FeatureCollection([row(f, i, p, a, sizes) for i, (p, (a, _)) in enumerate(zip(prefix, steps))])

	return stats.map(rows).flatten()


def _uncorrected(spec):
	"""SPEC without the topographic correction, to ask only where or when it has data: the correction hardly changes that, and it is
	the slowest part (41 summers of Landsat in a park had no capacity in Earth Engine with it)."""
	if not sensors.topographic(spec.get('quality')):
		return spec
	return dict(spec, quality={**spec['quality'], 'topographic': False})


def filter_losses(spec, regions, steps, scale=None):
	"""What each pixel filter takes from the coverage of REGIONS (an ee.FeatureCollection with 'name') in the images of SPEC of
	STEPS ([(first day, day after the last)], as one), in one request: {region: {'now': the fraction of its pixels (those that where
	and exclude_landcover keep) with data, 'none': without any of its filters, filter (coverage.removable): without that one}};
	{} if none of its filters can be turned off."""
	on = _coverage.removable(spec)
	if not on:
		return {}
	spec = _uncorrected(spec)
	geom = regions.geometry()
	scale = scale or auto_scale(spec, regions)
	native = native_grid(spec, scale)
	grid = {'crs': native[0], 'crsTransform': native[1]} if native else {
		'scale': fine_pixel(scale, areas.max_area(regions)) if is_coarse(spec, scale) else scale, 'crs': region_crs(regions)}
	kept = variable.mask(spec, geom, scale)
	dates = composite.date_filter([(0, dt.date.fromisoformat(a), dt.date.fromisoformat(b)) for a, b in steps])
	last = dt.date.fromisoformat(max(b for _, b in steps)) - dt.timedelta(days=1)
	spec = dict(spec, metric='count', season=None, period=[min(a for a, _ in steps), last.isoformat()])  # those of the steps

	def seen(off):
		quality = dict(spec.get('quality') or {}, **{f: False for f in off})
		col = variable.collection(dict(spec, quality=quality), geom, scale).filter(dates)
		return col.select('value').count().gt(0).unmask(0)
	images = {'now': [], 'none': on, **{f: [f] for f in on}}
	img = ee.Image.cat([seen(off).rename(name) for name, off in images.items()])
	found = get_info((img if kept is None else img.updateMask(kept)).reduceRegions(
		collection=regions, reducer=ee.Reducer.mean(), **grid, tileScale=4))
	out, times = {}, {}
	for f in found['features']:
		p = f['properties']
		name = str(p.get('name'))
		times[name] = times.get(name, 0) + 1  # those of the same name, numbered as in coverage._names_of
		out[name if times[name] == 1 else f'{name} ({times[name]})'] = {k: p[k] for k in images if p.get(k) is not None}
	return out


DAYS_PIXELS = 2000  # about the pixels of the biggest region on which days_seen looks: some are enough for a median


def days_seen(spec, regions, steps, scale=None):
	"""When each of STEPS ([(first day, day after the last)]) of SPEC has data over each of REGIONS (an ee.FeatureCollection with
	'name'), after the pixel filters, in one request: {(name, numbered as in coverage._names_of, first day): [first day, last day]},
	the median of the first and that of the last day with data of its pixels, on a sample of them (pixels bigger than those of the
	variable, read from its nearest ones: DAYS_PIXELS). Without the steps too short for it (coverage.long_steps); {} when it does not
	apply (coverage.sees_days), and when Earth Engine cannot compute it, with a warning (coverage.days_not_seen_warning)."""
	if not _coverage.sees_days(spec, steps):
		return {}
	steps = _coverage.long_steps(steps)
	spec = _uncorrected(spec)
	apart = _coverage._notes.set(_coverage.apart())  # the images again: their own warnings are already given
	try:
		with _coverage.silent():
			geom = regions.geometry()
			native = float(variable.native_scale(spec))
			col = variable.collection(dict(spec, metric='mean'), geom, native)
			scale = max(scale or native, math.sqrt(areas.max_area(regions) / DAYS_PIXELS))

			def days(a, b):
				def day(i):
					n = ee.Image.constant(ee.Number(i.date().difference(ee.Date(a), 'day')).floor()).toInt16()
					return n.updateMask(ee.Image(i).select('value').mask()).rename('day')
				# (an image without data, so that a step without images has its bands too)
				none = ee.ImageCollection([ee.Image(0).toInt16().updateMask(0).rename('day')])
				return col.filterDate(a, b).map(day).merge(none).reduce(ee.Reducer.minMax())
			crs = region_crs(regions)

			def ask(some):  # in halves when they are too many for one request
				img = ee.Image.cat([days(a, b).rename([f'first{i}', f'last{i}']) for i, (a, b) in enumerate(some)])
				try:
					got = get_info(img.reduceRegions(collection=regions, reducer=ee.Reducer.median(), crs=crs, scale=scale, tileScale=4),
					               splits=len(some) > 1)
				except ee.EEException as e:
					if len(some) == 1 or not too_big(e):
						raise
					half = len(some) // 2
					return {**ask(some[:half]), **ask(some[half:])}
				return _days_of(got['features'], some)
			found = ask(steps)
	except Exception:  # only a warning needs them: the result goes on without it
		found = None
	finally:
		_coverage._notes.reset(apart)
	if found is None:
		_coverage.days_not_seen_warning(spec)
	return found or {}


def _days_of(features, steps):
	"""The answer of days_seen for STEPS, from the FEATURES of Earth Engine."""
	out, times = {}, {}
	for f in features:
		p = f['properties']
		name = str(p.get('name'))
		times[name] = times.get(name, 0) + 1
		name = name if times[name] == 1 else f'{name} ({times[name]})'
		for i, (a, _) in enumerate(steps):
			if p.get(f'first{i}') is not None and p.get(f'last{i}') is not None:
				out[(name, a)] = [(dt.date.fromisoformat(a) + dt.timedelta(days=round(p[f'{k}{i}']))).isoformat() for k in ('first', 'last')]
	return out


def common_reference(spec, steps, reference, part_of):
	"""What table and series need to compare the steps on common pixels (common): each pixel minus its own mean of the
	METRIC of the steps of the REFERENCE ([(first day, day after the last)], of the period of SPEC) of the same part of
	the year, before the mean of the region, plus the mean over the region of those means. So a step that sees only the
	wettest part of a forest is compared with that part, not with the whole forest: the anomaly method of the climate
	series with gaps (Jones 1994, https://doi.org/10.1175/1520-0442(1994)007<1794:HSATVA>2.0.CO;2). STEPS: all those of the
	series; PART_OF: {first day of a step: its part of the year}. A pixel needs a value in half of the steps of the reference
	(rounded up) of its part. ValueError if a part of the year of the series has none in the reference."""
	by = {}
	for a, b in reference:
		by.setdefault(part_of[a], []).append((a, b))
	missing = sorted({a for a, _ in steps if part_of[a] not in by})
	if missing:
		raise ValueError(f'common_pixels: the reference has no step of the part of the year of {missing[0]}, so its pixels '
		                 'have no mean to compare with: give a longer reference')
	return {'spec': spec, 'reference': by, 'part_of': part_of}


def check_common(common_pixels, stat, metric=None, step=None):
	"""Whether COMMON_PIXELS is asked, after checking that the statistics allow it (without Earth Engine)."""
	if not variable.truthy(common_pixels, 'common_pixels'):
		return False
	if str(stat).strip().lower() != 'mean':
		raise ValueError(f'common_pixels compares the mean of the region (stat mean), not its {stat}: the {stat} of the '
		                 'differences of the pixels is not a difference of the values of the region')
	if step == 'daily':
		raise ValueError('common_pixels needs steps of 16 days, a month or a year: the mean of each pixel on each calendar day '
		                 'has too few images')
	return True


def _own_mean(common, part, regions, geom, scale):
	"""The mean on each pixel of the steps of the reference of COMMON (common_reference) of PART of the year."""
	spec, spans = common['spec'], common['reference'][part]
	col = variable.collection(spec, geom, scale)
	every = variable.unfiltered(spec, geom, scale)
	means = ee.ImageCollection([variable.step_image(spec, col, a, b, every, gaps=True) for a, b in spans])
	return means.mean().updateMask(means.count().gte(math.ceil(len(spans) / 2)))


def series(spec, regions, step='monthly', metric='mean', stat='mean', scale=None, progress=None, steps=None,
           min_coverage=None, coverage=False, common=None, days=False):
	"""Rows [{region, date, value, n_pixels, n_images}] of the time series, sorted by region and date, and the scale
	used. STEPS: [(first day, day after the last)] instead of the steps of STEP. The steps are requested in blocks of
	at most MAX_ROWS rows; PROGRESS(done, total) is called after each. With MIN_COVERAGE, also coverage in each row, and
	no value in the steps below it (see table); with COVERAGE, coverage without a minimum. A region of few pixels of
	coarse data gives a warning (few_pixels), and so do the steps without data of the aerosols of MODIS (dust_warning,
	which needs the coverage). COMMON: see common_reference. With DAYS, the rows have seen where it applies (days_seen:
	[first day, last day] with data), which coverage.days_in_part takes."""
	min_coverage = check_min_coverage(min_coverage)
	coverage = bool(coverage) or is_aerosols(spec)
	geom = regions.geometry()
	scale = scale or auto_scale(spec, regions)
	crs = region_crs(regions)
	steps = steps if steps is not None else bins(spec, step, geom)
	variable.filled(spec, regions, steps, step)  # with all the steps, before their blocks
	if common:
		common['spec'] = variable.with_metric(common['spec'], metric)
	n_regions = max(regions.size().getInfo(), 1)
	block = max(1, min(MAX_ROWS // n_regions, max_steps(spec, step, common)))
	# the pixel of coarse data, once for all the requests (it asks Earth Engine for the area of the regions)
	fine = {'pixel': fine_pixel(scale, areas.max_area(regions))} if is_coarse(spec, scale) else {}
	rows = []
	for i in range(0, len(steps), block):
		rows += _fetch(spec, regions, step, metric, stat, scale, steps[i:i + block], crs, min_coverage=min_coverage,
		               coverage=coverage, **fine, **({'common': common} if common else {}))
		if progress:
			progress(min(i + block, len(steps)), len(steps))
	for r in rows:
		r['region'] = str(r.get('region'))
	rows.sort(key=lambda r: (r['region'], r['date']))
	if days:
		seen = days_seen(spec if days is True else variable.with_metric(spec, days), regions, steps, scale)
		names = _coverage._names_of(rows) if seen else {}
		for r in rows:
			if r.get('value') is not None and (names.get(id(r)), str(r['date'])[:10]) in seen:
				r['seen'] = seen[(names[id(r)], str(r['date'])[:10])]
	if metric != 'count':  # (not of the images counted)
		_coverage._tell(_few_pixels_warning, rows=rows, spec=spec, scale=scale)
	_coverage._tell(_dust_warning, rows=rows, spec=spec)
	return rows, scale


def _named_rows(each, zones):
	"""The rows of EACH zone together, with the names of ZONES (coverage.by_zones); those of another region of the same name of
	feature are left out. Without ZONES, those there are."""
	return [dict(r, region=zones[r['region']]) for x in each for r in x['rows'] if r['region'] in zones] if zones else each[0]['rows']


def _few_pixels_warning(each, zones):
	"""The warning of few_pixels, of a series or of those of EACH of the ZONES (coverage.by_zones)."""
	text = few_pixels(_named_rows(each, zones), each[0]['spec'], each[0]['scale'])
	if text:
		_coverage._warn(text, _coverage.FewPixelsWarning)


def _dust_warning(each, zones):
	"""The warning of dust_warning, of a series or of those of EACH of the ZONES (coverage.by_zones)."""
	text = dust_warning(_named_rows(each, zones), each[0]['spec'])
	if text:
		_coverage._warn(text, _coverage.DustWarning)


def _fetch(spec, regions, step, metric, stat, scale, steps, crs, retries=4, min_coverage=None, coverage=False,
           pixel=None, common=None):
	"""Rows of the STEPS: the request is split in two when Earth Engine has too many aggregations at the same time, runs out of
	memory or time, or has no capacity for it twice (too_big), and repeated (after 5, 10, 20 s) when it is busy."""
	for attempt in range(retries):
		try:
			covered = coverage or min_coverage is not None
			fc = table(spec, regions, step, metric, stat, scale, steps, crs,
			           **({'min_coverage': min_coverage} if min_coverage is not None else {}),
			           **({'coverage': True} if coverage else {}), **({'pixel': pixel} if pixel else {}),
			           **({'common': common} if common else {}))
			# Earth Engine leaves out the null properties: a step without images (e.g. Landsat in 2012) has no value
			blank = {'value': None, 'n_pixels': 0, **({'coverage': 0} if covered else {})}
			return [{**blank, **f['properties']} for f in fc.getInfo()['features']]
		except ee.EEException as e:
			msg = str(e).lower()
			if len(steps) > 1 and too_big(e, attempt):
				half = len(steps) // 2
				return (_fetch(spec, regions, step, metric, stat, scale, steps[:half], crs, retries, min_coverage, coverage,
				               pixel, common)
				        + _fetch(spec, regions, step, metric, stat, scale, steps[half:], crs, retries, min_coverage,
				                 coverage, pixel, common))
			if attempt == retries - 1 or not any(s in msg for s in SPLIT_ERRORS + RETRY_ERRORS):
				raise
		time.sleep(2 ** attempt * 5)


def write_csv(rows, path, meta=None, columns=COLUMNS):
	"""Write the COLUMNS of the rows to a CSV file, with the columns of META (e.g. variable, sensor, unit) repeated on
	every row."""
	meta = meta or {}
	with open(path, 'w', newline='', encoding='utf-8') as f:
		w = csv.writer(f)
		w.writerow(list(columns) + list(meta))
		for r in rows:
			w.writerow([r.get(c) if r.get(c) is not None else '' for c in columns] + list(meta.values()))
	return path


def with_doy(rows):
	"""ROWS with the year and the day of the year (1-366) of the first day of each step: 'year' and 'doy', to draw a
	line per year over the days of the year (as the day-of-year charts of geemap)."""
	for r in rows:
		d = dt.date.fromisoformat(str(r['date'])[:10])
		r['year'], r['doy'] = d.year, d.timetuple().tm_yday
	return rows


# The seasonal profile of a series by day of the year (time_series with doy and interannual or other_variable): for each
# step of the year (a month, a 16-day period, a calendar day) of each region and variable, a metric between the years
# (INTERANNUAL, or a percentile pN) of the values of that step in the years of the period
INTERANNUAL = ('mean', 'median', 'min', 'max', 'std', 'cv')
INTERANNUAL_TEXT = 'mean, median, min, max, std (sample standard deviation), cv (coefficient of variation, %) or pN ' \
                   '(percentile N, e.g. p25)'
PROFILE_COLUMNS = ['region', 'variable', 'part', 'doy', 'label', 'value', 'n_years']
# the columns of the CSV of a profile after PROFILE_COLUMNS: what each row was made with (the sensor, unit in UDUNITS
# and pixel size of the computation of its variable, the same step, metrics and statistic for both variables)
PROFILE_META = ['sensor', 'step', 'metric', 'stat', 'interannual', 'unit', 'scale_m']
MONTH_ABBR = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
COMMON_YEAR = 2023  # a year of 365 days, for the names of the days of the year
LEAP_YEAR = 2024  # a year of 366 days, for the days of the year of the calendar days (29 February apart from 1 March)


def check_interannual(metric):
	"""METRIC between the years of a profile in lower case (see INTERANNUAL), or ValueError (without Earth Engine)."""
	m = str(metric or '').strip().lower()
	p = re.fullmatch(r'p(\d+(?:\.\d+)?)', m)
	if m in INTERANNUAL or (p and 0 <= float(p.group(1)) <= 100):
		return m
	raise ValueError(f'unknown metric between the years (interannual) {metric}: use {INTERANNUAL_TEXT}')


def over_years(values, metric):
	"""METRIC (see check_interannual) of VALUES (numbers, one per year; the None left out), or None without values: the
	mean; the median (the mean of the two middle values when they are even); the minimum; the maximum; std, the sample
	standard deviation (n - 1; None with fewer than 2 values); cv, 100 × std / |mean| (None with fewer than 2 values or a
	mean of 0); pN, the percentile N with linear interpolation between the closest ranks (as numpy.percentile). The sums
	add the values in their order, one by one, as gee/core.js (mo.overYears) does."""
	m = check_interannual(metric)
	xs = [float(v) for v in values if v is not None]
	n = len(xs)
	if not n:
		return None

	def mean():
		total = 0.0
		for x in xs:
			total += x
		return total / n

	def std():
		mu, total = mean(), 0.0
		for x in xs:
			d = x - mu
			total += d * d
		return math.sqrt(total / (n - 1))

	if m == 'mean':
		return mean()
	if m in ('min', 'max'):
		return min(xs) if m == 'min' else max(xs)
	if m in ('std', 'cv'):
		if n < 2:
			return None
		if m == 'std':
			return std()
		mu = mean()
		return None if mu == 0 else 100.0 * std() / abs(mu)
	s = sorted(xs)
	if m == 'median':
		return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
	rank = float(m[1:]) / 100 * (n - 1)
	lo = math.floor(rank)
	hi = min(lo + 1, n - 1)
	return s[lo] + (s[hi] - s[lo]) * (rank - lo)


def day_label(doy):
	"""Name in English of the day of the year DOY (1-366) in a common year: 'Jan 17' (366 is 'Dec 31')."""
	d = dt.date(COMMON_YEAR, 1, 1) + dt.timedelta(days=min(max(int(doy), 1), 365) - 1)
	return f'{MONTH_ABBR[d.month - 1]} {d.day}'


def _split_month(season):
	"""(month, first day) of the SEASON ('MM-DD', 'MM-DD') when it starts and ends in the same month and crosses the new
	year (e.g. a hydrological year from 15 October to 14 October), whose windows have two parts of that month (from its
	first day, and to its last day); else None."""
	if not season:
		return None
	(m0, d0), (m1, d1) = ((int(x) for x in str(md).split('-')) for md in season)
	return (m0, d0) if m0 == m1 and d0 > d1 else None


def _part_of(day, step, wins, season):
	"""The step of the year of the first day DAY of a step of STEP: the month (1-12), or 'MM-DD' for the part of a month
	from the first day of a SEASON that starts and ends in that month (see _split_month: '10-15', from 15 October; the
	rest of October is 10); the number of the 16-day period from the start of its window of WINS (see composite.windows:
	1 January, or the first day of the SEASON, even if the period starts later), 0, 1, 2, ..., the closest one to DAY
	(the steps of a window that starts later start on its first day: 1 January in a season from 1 November is in the
	period of 4 January, 1 November + 64 days), and none after the last one of the window; or the calendar day
	'MM-DD'."""
	if step == 'monthly':
		split = _split_month(season)
		if split and day.month == split[0] and day.day >= split[1]:
			return f'{split[0]:02d}-{split[1]:02d}'
		return day.month
	if step == 'daily':
		return day.strftime('%m-%d')
	year, end = next(((y, we) for y, ws, we in wins if ws <= day < we), (day.year, None))
	first = composite._md(year, season[0]) if season else dt.date(year, 1, 1)
	part = math.floor((day - first).days / 16 + 0.5)
	return min(part, ((end - first).days - 1) // 16) if end else part


def _part_doy(part, step, season, doys):
	"""The day of the year (1-366) where the step of the year PART (see _part_of) of STEP is drawn: monthly, the median
	(rounded, .5 up) of the days of the year DOYS of its rows; daily, that of the calendar day in a leap year (29 February
	is 60, 1 March 61, 31 December 366); 16-day, that of the first day of the period in a common year (the first day of
	the window, 1 January or the first day of the SEASON, + 16 × PART days), which goes on after 31 December (1 November
	+ 64 days is 4 January), as the median of the days of its rows would not."""
	if step == 'daily':
		return dt.date(LEAP_YEAR, int(part[:2]), int(part[3:])).timetuple().tm_yday
	if step == '16-day':
		first = composite._md(COMMON_YEAR, season[0]) if season else dt.date(COMMON_YEAR, 1, 1)
		return (first.timetuple().tm_yday - 1 + 16 * part) % 365 + 1
	doys = sorted(doys)
	k = len(doys)
	mid = doys[k // 2] if k % 2 else (doys[k // 2 - 1] + doys[k // 2]) / 2
	return int(math.floor(mid + 0.5))


def _part_label(part, step, season, doy):
	"""The name in English of the step of the year PART (see _part_of) of STEP drawn on the day of the year DOY: monthly
	the month, 'Jan' to 'Dec', or its two parts in a season that starts and ends in it ('Oct 15-31' and 'Oct 1-14');
	daily the calendar day ('Feb 29'); 16-day the day of DOY in a common year (see day_label)."""
	if step == 'monthly':
		split = _split_month(season)
		if isinstance(part, str):
			last = calendar.monthrange(COMMON_YEAR, split[0])[1]
			return f'{MONTH_ABBR[split[0] - 1]} {split[1]}-{last}'
		if split and part == split[0]:
			return f'{MONTH_ABBR[part - 1]} 1-{split[1] - 1}'
		return MONTH_ABBR[part - 1]
	if step == 'daily':
		return f'{MONTH_ABBR[int(part[:2]) - 1]} {int(part[3:])}'
	return day_label(doy)


def doy_profile(rows, spec, step, interannual, variable=''):
	"""The seasonal profile of the time series ROWS ([{region, date, value, ...}], with 'variable' when they are of
	two variables, else VARIABLE, its name) of a STEP shorter than a year: [{region, variable, part, doy, label, value,
	n_years}] (PROFILE_COLUMNS), a row per region, variable and step of the year (part: the month '1'-'12' monthly, see
	_part_of, the number of the 16-day period in the year or the season of SPEC '0', '1', ..., or the calendar day
	'MM-DD' daily), whose value is INTERANNUAL (see over_years) of the values of that step in the years of the period
	(n_years: how many are not None; a step without them has value None and n_years 0); doy is the day of the year
	where it is drawn (see _part_doy) and label its name (see _part_label). The features of the same name are numbered
	from the second one ('Sierra Nevada (2)'), as the viewer names them, so that the values of each one stay apart: the
	rows of each date come in the order of the features (see series). Sorted by region, variable (in the order of
	ROWS), doy and part."""
	if step not in STEPS or step == 'annual':
		raise ValueError(f'the profile by day of the year needs a step shorter than a year: daily, 16-day or monthly, '
		                 f'not {step}')
	interannual = check_interannual(interannual)
	season = (spec or {}).get('season') if step != 'daily' else None
	wins = composite.windows(spec['period'], season) if step == '16-day' else []
	groups, names, seen = {}, [], {}
	for r in rows:
		date = str(r['date'])[:10]
		day = dt.date.fromisoformat(date)
		name = r.get('variable') or variable
		if name not in names:
			names.append(name)
		region = str(r['region'])
		k = seen[(region, name, date)] = seen.get((region, name, date), 0) + 1
		region = region if k == 1 else f'{region} ({k})'
		doy = r.get('doy') or day.timetuple().tm_yday
		groups.setdefault((region, name, _part_of(day, step, wins, season)), []).append((date, doy, r.get('value')))
	out = []
	for (region, name, part), items in groups.items():
		items.sort(key=lambda t: t[0])  # by date: the values in the order of the years
		doy = _part_doy(part, step, season, [d for _, d, _ in items])
		values = [v for _, _, v in items if v is not None]
		out.append({'region': region, 'variable': name, 'part': str(part), 'doy': doy,
		            'label': _part_label(part, step, season, doy), 'value': over_years(values, interannual),
		            'n_years': len(values)})
	out.sort(key=lambda r: (r['region'], names.index(r['variable']), r['doy'], r['part']))
	return out


def climatology(rows):
	"""Mean of each calendar month over the years, per region: [{region, month, value, n_years}]."""
	acc = {}
	for r in rows:
		if r.get('value') is None:
			continue
		key = (r['region'], int(r['date'][5:7]))
		acc.setdefault(key, []).append(r['value'])
	return [{'region': k[0], 'month': k[1], 'value': sum(v) / len(v), 'n_years': len(v)} for k, v in sorted(acc.items())]
