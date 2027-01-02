"""Area of each class over each feature of a region, in hectares and in % of the area with classes (as the zonal
statistics by group of geemap, Wu 2020): the classes of

  landcover  a land cover map of a year (monitoreo.landcover: ESA WorldCover, Dynamic World, CORINE Land Cover, MODIS
             MCD12Q1), each class of the map with its broad land cover;
  breaks     the map of a variable (also of a fixed layer: elevation, slope) cut at some values, e.g. [0.2, 0.4, 0.6]:
             below 0.2, 0.2 to 0.4, 0.4 to 0.6 and 0.6 or more (a value equal to a break goes to the class above it);
  trend      the trend of a variable on each pixel (Mann-Kendall and Sen, see monitoreo.trends): significant decrease
             (p-value below alpha and slope below 0), no significant trend, and significant increase, with the hectares that
             chance alone would give (by_chance); or those significant at a false discovery rate (fdr);
  classes    the classes of a categorical layer (monitoreo.categorical: the ecoregions and biomes of RESOLVE), its own
             classes, those with area in some feature of the region; the ecoregions with their biome (group), and the
             hectares of each biome (by_group).

The changes between two years of a land cover map (transitions) are the area of each pair of classes (the class of the
pixel in the first year and in the other), as the Sankey diagrams of land cover change that geemap draws: each class
of the map and each broad land cover, the unchanged area (the same class in both years) and a Sankey diagram of the
broad land covers. Those of CORINE mix changes on the ground with changes of method and corrections of its maps
(landcover.METHOD_CHANGES): the hectares that differ between each pair of consecutive maps (by_pair) show in which one most
of the change is, and a warning says it (method_warning).

The classes of the breaks also through time (steps): the map of each year, season, month or 16 days of the period cut at
the same values, the hectares of each class in each of them (e.g. the water surface of a reservoir each September), and
their key figures (summary): the first, lowest, highest and last step, and the changes between them.

The area of each pixel is its true area on the ground (ee.Image.pixelArea), summed by class over each feature on a
grid of the pixel of the data (bigger over big regions, see scale_for). The pixels without data (no class, or masked
by the pixel filters, the land cover mask or where) are not counted: the % is of the area with a class.

    Wu, Q. (2020). geemap: A Python package for interactive mapping with Google Earth Engine. Journal of Open Source
      Software, 5(51), 2305. https://doi.org/10.21105/joss.02305
    Martínez-Fernández, J., Ruiz-Benito, P., Bonet, A., & Gómez, C. (2019). Methodological variations in the production of
      CORINE land cover and consequences for long-term land cover change studies. The case of Spain. International Journal of
      Remote Sensing, 40(23), 8914–8932. https://doi.org/10.1080/01431161.2019.1624864
    García-Álvarez, D., & Camacho Olmedo, M. T. (2023). Analysing the inconsistencies of CORINE status layers (CLC) and layers
      of changes (CHA) (1990-2018) for a Spanish case study. Annals of GIS, 29(3), 369–386.
      https://doi.org/10.1080/19475683.2023.2166583 (and its preprint, García-Álvarez & Camacho Olmedo 2022)
    García-Álvarez, D., & Camacho Olmedo, M. T. (2022). Analyzing the uncertainty of the CORINE Land Cover time series
      (1990-2018) for Spain. EarthArXiv (preprint). https://doi.org/10.31223/x5qd1f
"""

import datetime as dt
import math
import re

import ee

from . import composite, landcover, trends

MODES = ('landcover', 'breaks', 'trend', 'classes')
TREND = [(-1, 'significant decrease', 'd7191c'), (0, 'no significant trend', 'bdbdbd'),
         (1, 'significant increase', '1a9641')]
TARGET_PIXELS = 1e7  # pixels per region for the automatic scale (the areas are sums: they need fewer than a map)
COLUMNS = {'landcover': ['region', 'map', 'year', 'class', 'label', 'landcover', 'ha', 'percent'],
           'transitions': ['region', 'map', 'year', 'other_year', 'from_class', 'from_label', 'from_landcover',
                           'to_class', 'to_label', 'to_landcover', 'ha', 'percent'],
           'breaks': ['region', 'class', 'label', 'value_from', 'value_to', 'ha', 'percent', 'coverage'],
           # the breaks in each step (its first day, date)
           'steps': ['region', 'date', 'class', 'label', 'value_from', 'value_to', 'ha', 'percent', 'coverage',
                     'no_data_ha', 'n_images'],
           'trend': ['region', 'class', 'label', 'ha', 'percent', 'coverage', 'by_chance_ha'],
           # the classes of a categorical layer (the ecoregions with their biome, group; the biomes without it)
           'classes': ['region', 'class', 'label', 'group', 'group_label', 'ha', 'percent']}
# colours of the broad land covers (those of Dynamic World, whose classes they are: see monitoreo.landcover)
LANDCOVER_COLOURS = {'water': '419bdf', 'trees': '397d49', 'grassland': '88b053', 'wetland': '7a87c6',
                     'cropland': 'e49635', 'shrubland': 'dfc35a', 'built': 'c4281b', 'bare': 'a59b8f',
                     'snow': 'b39fe1'}


def mode_of(landcover_map=None, breaks=None, trend=False, categorical=None):
	"""The kind of classes of a call: 'landcover', 'breaks', 'trend' or, for a CATEGORICAL layer (its entry, see
	monitoreo.categorical) without the others, 'classes'; ValueError (before Earth Engine) if it gives none or more than
	one, or breaks or a trend for a categorical layer, which has its own classes."""
	given = [m for m, v in (('landcover', landcover_map), ('breaks', breaks), ('trend', trend)) if v]
	if categorical and not landcover_map:
		if given:
			raise ValueError(f"the classes of {categorical['index']} ({categorical['sensor']}) are its own (a categorical "
			                 f"layer, of class codes): give no {' nor '.join(given)}")
		return 'classes'
	if len(given) != 1:
		raise ValueError('give one kind of classes: landcover (a land cover map, with its year), breaks (the values '
		                 'where to cut the map of a variable, e.g. [0.2, 0.4]) or trend (the trend of a variable: '
		                 'significant decrease, no trend, increase)' + (f"; not {' and '.join(given)}" if given else ''))
	return given[0]


def check_breaks(breaks):
	"""BREAKS as an increasing list of numbers (ValueError if it is not): a list, or a text with them separated by
	commas ('0.1, 0.2') or by semicolons, and then a comma between two digits is decimal ('0,1; 0,2')."""
	if isinstance(breaks, str):
		if ';' in breaks:
			breaks = re.sub(r'(\d),(\d)', r'\1.\2', breaks).replace(';', ',')
		breaks = [b for b in breaks.split(',') if b.strip()]
	try:
		out = [float(b) for b in breaks]
	except (TypeError, ValueError):
		raise ValueError(f'breaks are numbers, e.g. [0.2, 0.4, 0.6]; not {breaks!r}') from None
	if not out or any(not math.isfinite(b) for b in out):
		raise ValueError('give at least one break, e.g. [0.2, 0.4, 0.6]')
	if any(b2 <= b1 for b1, b2 in zip(out, out[1:])):
		raise ValueError(f'breaks go from the lowest to the highest, each once: {out}')
	return out


def _num(x):
	return f'{x:g}'


def break_classes(breaks, unit=''):
	"""[(class, label, from, to)] of the classes of BREAKS: class 0 below the first one, ..., len(BREAKS) from the last
	one (from and to None where there is no limit); the labels with UNIT."""
	u = f' {unit}' if unit else ''
	out = [(0, f'below {_num(breaks[0])}{u}', None, breaks[0])]
	for i, (a, b) in enumerate(zip(breaks, breaks[1:]), 1):
		out.append((i, f'{_num(a)} to {_num(b)}{u}', a, b))
	out.append((len(breaks), f'{_num(breaks[-1])}{u} or more', breaks[-1], None))
	return out


def classify_breaks(value, breaks):
	"""The class (0 to len(BREAKS)) of each pixel of the single band image VALUE, masked where it is."""
	out = ee.Image.constant(0).updateMask(ee.Image(value).mask().select(0))
	for b in breaks:
		out = out.add(ee.Image(value).gte(b))
	return out.toInt().rename('class')


MIN_CONTRAST = 0.1  # of the ramp, between two neighbouring classes placed by their values (break_colours): a convention


def _ramp_places(breaks, entry=None):
	"""The place (0 to 1) of each class of BREAKS on the colour ramp of the catalog ENTRY: the middle of its values between the
	lowest and the highest of the variable (minp and maxp), which close the open classes (below the first break, from the last
	one). Not the ends of the ramp for these: an NDVI below 0.3 was the blue of the water, and it is mostly bare soil. Two classes
	that would have almost the same colour are moved apart to MIN_CONTRAST, all as little as possible (_apart), so that the others
	keep the colour of their values. Without a range, or with too many classes for it, the middles of as many equal parts."""
	n = len(breaks) + 1
	even = [(i + 0.5) / n for i in range(n)]
	if not breaks:
		return even
	lo, hi = ((entry or {}).get(k) for k in ('minp', 'maxp'))
	if not all(isinstance(v, (int, float)) for v in (lo, hi)) or hi <= lo:
		return even
	ends = [min(lo, breaks[0]), *breaks, max(hi, breaks[-1])]
	places = [max(0.0, min(1.0, ((a + b) / 2 - lo) / (hi - lo))) for a, b in zip(ends, ends[1:])]
	return even if (n - 1) * MIN_CONTRAST > 1 else _apart(places)


def _apart(places, gap=MIN_CONTRAST):
	"""The increasing PLACES (0 to 1), each at least GAP over the one before, with the least sum of squares of the moves: an
	isotonic regression of place - i * GAP (pool adjacent violators), kept from 0 to 1."""
	blocks = []  # [sum, number] of the classes that move together
	for i, p in enumerate(places):
		blocks.append([p - i * gap, 1])
		while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
			total, k = blocks.pop()
			blocks[-1][0] += total
			blocks[-1][1] += k
	top = 1 - (len(places) - 1) * gap
	flat = [max(0.0, min(top, total / k)) for total, k in blocks for _ in range(k)]
	return [f + i * gap for i, f in enumerate(flat)]


def break_colours(breaks, entry=None, palette=None):
	"""The colour (hex, without #) of each class of BREAKS (break_classes) of the variable of the catalog ENTRY (None: other
	data), as its map has them: those of its ramp, or PALETTE, at the values of the class (_ramp_places). A variable with
	class_colours in the catalog has its own, with a meaning: the open-water NDWI (McFeeters 1996), blue from 0 up, the
	water, and a neutral colour below; a class across that value is of the side of its lowest one, but the first class is
	always below and the last one always above, the threshold that the user chose. With blue_below (NDVI, EVI...), as in the
	map (maps.blue_colours): the classes wholly below that value are the blue of the water, and the others, the rest of the
	ramp from that value up."""
	from . import animation, maps
	places = lambda n: [i / (n - 1) if n > 1 else 1.0 for i in range(n)]  # noqa: E731
	at = lambda ramp, t: '%02x%02x%02x' % animation.ramp(ramp, 101)[int(round(max(0.0, min(1.0, t)) * 100))]  # noqa: E731
	own = (entry or {}).get('class_colours')
	if own and not palette:
		n = len(breaks) + 1
		above = max(1, sum(b >= own['value'] for b in breaks))  # the classes from a break of that value or more
		return [at(own['below'], t) for t in places(n - above)] + [at(own['above'], t) for t in places(above)]
	zero = (entry or {}).get('blue_below')
	if zero is not None and not palette:
		k = sum(b <= zero for b in breaks)  # the classes wholly below it
		lo = entry.get('minp')
		up = dict(entry, minp=max(lo, zero)) if isinstance(lo, (int, float)) else entry
		water = [at(maps.WATER, i / (k - 1) if k > 1 else 0) for i in range(k)]
		return water + [at(maps.ramp(entry)[1:], t) for t in _ramp_places(breaks[k:], up)]
	return [at(palette or maps.ramp(entry), t) for t in _ramp_places(breaks, entry)]


def trend_classes(ramp=None):
	"""The classes of TREND, with the colours of the changes of its variable, RAMP (trends.diverging), if they are not
	those of most of them: near its ends (e.g. blue and red for a temperature)."""
	from . import trends
	if ramp is None or ramp is trends.DIVERGING:
		return list(TREND)
	ends = {-1: ramp[1], 1: ramp[-2]}
	return [(c, label, ends.get(c, colour)) for c, label, colour in TREND]


def classify_trend(trend, alpha=0.05, fdr=None):
	"""The class of TREND (an image of monitoreo.trends.trend_image: bands slope and p_value) on each pixel: -1
	significant decrease, 0 no significant trend, 1 significant increase (p-value of its trend test below ALPHA or, with FDR,
	the threshold of trends.bh_threshold, at most its p_star: none without it), masked where the trend is (fewer than 2
	years)."""
	trend = ee.Image(trend)
	p = trend.select('p_value')
	significant = p.lt(alpha) if fdr is None else p.lte(fdr['p_star']) if fdr.get('p_star') else p.multiply(0)
	slope = trend.select('slope')
	return significant.multiply(slope.gt(0).subtract(slope.lt(0))).toInt().rename('class').updateMask(slope.mask())


def landcover_map(key, year=None):
	"""(map, year) of the land cover map KEY (see monitoreo.landcover.maps) of YEAR (default: its last), or
	ValueError."""
	m, year, _ = landcover.check({'landcover': key, 'year': year, 'exclude': [landcover.classes()[0]['key']]})
	return m, year


def source(m, year, region=None):
	"""The image of the classes (band 'class') of the land cover map M of YEAR (see monitoreo.landcover.source)."""
	return landcover.source(m, year, region).rename('class')


def landcover_classes(m):
	"""[(code, name of the class in the map, broad land cover)] of the classes of the land cover map M."""
	return [(int(code), m['names'][code], k) for code, k in sorted(m['classes'].items(), key=lambda x: int(x[0]))]


def scale_for(native, regions):
	"""The pixel size (m) of the areas over REGIONS: that of the data, or bigger so that the biggest region has about
	TARGET_PIXELS pixels (rounded to 10, 20, 50, 100, ... m); in a large area (more than areas.LARGE_AREA_KM2), 1 to 10
	km, never finer than the data (areas.default_scale)."""
	from . import areas
	return areas.default_scale(native, areas.max_area(regions), TARGET_PIXELS)


def hectares(classes_img, regions, scale, crs):
	"""[(region, {class: hectares})] of the image of classes CLASSES_IMG (band 'class') over each feature of REGIONS,
	one for each feature in their order (region: its name; features with the same name, e.g. the areas of a wdpa_name,
	each with its own, as region_stats), on pixels of SCALE metres in CRS (the true area of each pixel)."""
	img = ee.Image.pixelArea().divide(1e4).updateMask(ee.Image(classes_img).mask()).addBands(classes_img)
	fc = img.reduceRegions(collection=regions, reducer=ee.Reducer.sum().group(1, 'class'), scale=scale, crs=crs,
	                       tileScale=4).getInfo()['features']
	return [(str(f['properties'].get('name')), {int(g['class']): g['sum'] for g in f['properties'].get('groups') or []})
	        for f in fc]


NO_DATA = -9999  # the class of the pixels without data (with_no_data), which no class has
MIN_COVERAGE = 0.9  # below it, a warning: the hectares are those of only a part of the region


def with_no_data(classes_img, kept=None):
	"""The image of classes CLASSES_IMG with the class NO_DATA where it has no data, only on the pixels of KEPT (the
	conditions of where: monitoreo.variable.mask; None: all)."""
	img = ee.Image(classes_img).unmask(NO_DATA, False)
	return img if kept is None else img.updateMask(kept)


def split_no_data(ha):
	"""HA ([(region, {class: hectares})], see hectares) without the class NO_DATA, and the fraction of the area of each
	feature with data ([0 to 1], or None without area)."""
	out, cover = [], []
	for region, by in ha:
		total, valid = sum(by.values()), {c: h for c, h in by.items() if c != NO_DATA}
		out.append((region, valid))
		cover.append(sum(valid.values()) / total if total else None)
	return out, cover


MAX_BANDS = 150  # the classes of the steps in a request to Earth Engine (hectares_steps), each a band


def hectares_steps(images, codes, regions, scale, crs, progress=None):
	"""[hectares of each of IMAGES] (the images of classes of each step, with the class NO_DATA: with_no_data), each as
	hectares gives them, of the classes CODES. Each class of each step is a band with its area, so that Earth Engine goes over
	the regions once for many steps (MAX_BANDS), not once for each: a request that is too big is split in two.
	PROGRESS(done, total) is called after each one."""
	codes = list(codes) + [NO_DATA]
	area = ee.Image.pixelArea().divide(1e4)

	def ask(steps):
		bands = [area.multiply(ee.Image(images[i]).eq(c)).rename(f's{i}c{k}') for i in steps for k, c in enumerate(codes)]
		try:
			found = timeseries.get_info(ee.Image.cat(bands).reduceRegions(
				collection=regions, reducer=ee.Reducer.sum(), scale=scale, crs=crs, tileScale=4),
				splits=len(steps) > 1)['features']
		except ee.EEException as e:
			if len(steps) < 2 or not timeseries.too_big(e):
				raise
			half = len(steps) // 2
			return ask(steps[:half]) + ask(steps[half:])
		return [[(str(f['properties'].get('name')), {c: f['properties'].get(f's{i}c{k}') or 0.0 for k, c in enumerate(codes)})
		         for f in found] for i in steps]
	from . import timeseries
	out, block = [], max(1, MAX_BANDS // len(codes))
	for i in range(0, len(images), block):
		out += ask(list(range(i, min(i + block, len(images)))))
		if progress:
			progress(len(out), len(images))
	return out


def cut_steps(steps, step, period, season=None, today=None):
	"""The STEPS ([(first day, day after the last)]) of STEP that are not whole: those that the PERIOD cuts (the year 2018 of a
	period from 1 September 2018: its water is that of the autumn, not that of the year) or that are not over TODAY. Only years
	(or seasons) and months, which have fixed ends; none for a single step, some days chosen on purpose."""
	if len(steps) < 2:
		return []
	over = ((today or dt.date.today()) + dt.timedelta(days=1)).isoformat()
	whole = None
	if step in ('annual', 'monthly'):
		first, last = (dt.date.fromisoformat(str(d)[:10]) for d in period)
		wins = composite.windows([(first - dt.timedelta(days=366)).isoformat(), (last + dt.timedelta(days=366)).isoformat()], season)
		whole = {(a.isoformat(), b.isoformat()) for w in wins for _, a, b in (
			[w] if step == 'annual' else composite.bins(w, step))}
	return [(a, b) for a, b in steps if b > over or (whole is not None and (a, b) not in whole)]


def cut_text(steps, step, season=None):
	"""The warning of the STEPS that are not whole (cut_steps), or None."""
	if not steps:
		return None
	names = ', '.join(composite.step_name(a, step, season) for a, _ in steps[:4]) + (' and others' if len(steps) > 4 else '')
	return (f'The areas by class of {names} are those of a part of the step only (the period cuts it, or it is not over yet): '
	        'they are left out of the key figures. Do not compare them with those of the whole steps; a period of whole years, '
	        'or a season, avoids it.')


def step_rows(steps, by_step, classes, images=None):
	"""Rows of the classes of the breaks in each step: [{region, date, class, label, value_from, value_to, ha, percent,
	coverage, no_data_ha, n_images}], by region, date and class. STEPS: [(first day, day after the last)]; BY_STEP: the
	hectares of each one (hectares_steps); IMAGES: [{first day: the images over it}] of each feature (variable.region_counts). The features of the same name are
	numbered. No_data_ha: the hectares of the region without data in the step, which may be of any class; ha None in a step
	without any data."""
	out = []
	for (day, _), ha in zip(steps, by_step):
		ha = numbered(ha)
		valid, cover = split_no_data(ha)
		for i, r in enumerate(rows(valid, classes, {'date': day}, cover)):
			k = i // len(classes)  # of its feature
			out.append(dict(r, no_data_ha=ha[k][1].get(NO_DATA, 0.0), n_images=images[k].get(day) if images else None))
	order = {name: i for i, (name, _) in enumerate(numbered(by_step[0]) if by_step else [])}
	return sorted(out, key=lambda r: (order[r['region']], r['date']))  # (stable: the classes in their order)


def change(a, b):
	"""The change of the hectares of a class from the step A to B (rows): {ha, percent (of those of A; None if they are 0),
	unsure}. Unsure: the pixels without data in one of them could turn its sign round if they were all of that class. Those that
	never have data (the sea in a variable of the land) count too, since the hectares do not tell them from the clouds: the region
	should leave them out."""
	d = b['ha'] - a['ha']
	hidden = {k: r.get('no_data_ha') or 0.0 for k, r in (('a', a), ('b', b))}
	unsure = hidden['a'] >= d if d > 0 else hidden['b'] >= -d if d < 0 else max(hidden.values()) > 0
	percent = 100 * d / a['ha'] if a['ha'] else None
	return {'ha': d, 'percent': percent, 'unsure': bool(unsure)}


def change_text(c):
	"""The size of the change C (change) in words, always the hectares and the % («-50.0 ha (-50.0%)»): the % of a few hectares may
	be huge or come from a few pixels, and the hectares show it. From 0 ha there is no %."""
	return f"{c['ha']:+,.1f} ha" + ('' if c['percent'] is None else f" ({c['percent']:+,.1f}%)")


def empty_steps(rows, step=None, season=None, fillable=(), scene=False):
	"""The steps of ROWS (step_rows) without any data: [{region, date, name (composite.step_name), n_images, fill}]. Fill: one of
	FILLABLE (first days), those that the images of Landsat 7 may fill (coverage.fillable). SCENE: the images are counted after a
	filter of the clouds of the scene (quality scene_clouds), and the steps say it (scene_clouds: True)."""
	out = {}
	for r in rows:
		if r['ha'] is None:
			out.setdefault((r['region'], r['date']), {
				'region': r['region'], 'date': r['date'], 'name': composite.step_name(r['date'], step, season),
				'n_images': r.get('n_images'), 'fill': r['date'] in fillable, **({'scene_clouds': True} if scene else {})})
	return list(out.values())


MAX_NAMED = 6  # the steps that a line of empty_text names


def empty_text(items, n_regions=1, season=None, fill='quality landsat7 "fill"'):
	"""Why the steps ITEMS (empty_steps) have no hectares, for the lines under the table: [«2012: no images in the season;
	--landsat7-fill may fill it»], a line for the steps of the same cause and region (without its name if they are N_REGIONS, all
	of them). FILL: how the tool names the option of Landsat 7."""
	where = {}
	for i in items:
		where.setdefault((i['date'], i['name'], not i['n_images'], i['fill']), []).append(i['region'])
	scene = ' that pass the filter of the clouds of the scene' if any(i.get('scene_clouds') for i in items) else ''
	groups = {}
	for (_, name, none, may), regions in sorted(where.items()):
		groups.setdefault((None if len(regions) >= n_regions else ', '.join(regions), none, may), []).append(name)
	out = []
	for (regions, none, may), names in groups.items():
		more = len(names) - MAX_NAMED
		why = f"no images{' in the season' if season else ''}{scene}" if none else \
			'no valid pixel in its images (clouds, the pixel filters or the mask)' if len(names) == 1 else \
			'no valid pixel in their images (clouds, the pixel filters or the mask)'
		out.append((f'{regions}, ' if regions else '') + ', '.join(names[:MAX_NAMED]) + (f' and {more} more' if more > 0 else '')
		           + f': {why}' + (f"; {fill} may fill {'it' if len(names) == 1 else 'them'}" if may else ''))
	return out


TREND_YEARS = 10  # years with enough data that the trend of the hectares needs: with fewer, the normal approximation of the
# p-value of Mann-Kendall moves away from its exact table (Gilbert, 1987, Statistical Methods for Environmental Pollution
# Monitoring, section 16.4.2, leaves the table above 10 years), and a few dry or wet years decide the slope
TREND_ALPHA = 0.05


def hectares_trend(used, step):
	"""The trend over the years of the hectares of a class in the rows USED (step_rows of a region and class, those that
	summary uses): {slope (Sen, ha per year), tau and p_value (Mann-Kendall), significant (p_value < TREND_ALPHA), p_ar1 and phi (of
	MK-AR1, which takes into account that each year may depend on the one before), n, first_year, last_year (those in which the
	season starts), unsure}. UNSURE: the % of the area with data gives another conclusion (another direction, or significant in only
	one of the two), so the trend may be that of the pixels without data. None if STEP is not 'annual' or with fewer than TREND_YEARS
	years."""
	if step != 'annual' or len(used) < TREND_YEARS:
		return None

	def of(key):
		return trends.trend_rows([{'region': '', 'part': 0, 'year': int(r['date'][:4]), 'value': r[key]} for r in used], 'annual',
		                         alpha=TREND_ALPHA, change=False)[0]
	t = of('ha')
	unsure = False
	if any(r.get('no_data_ha') for r in used):
		share = of('percent')
		unsure = t['significant'] != share['significant'] or (t['significant'] and t['slope'] * share['slope'] < 0)
	return {**{k: t[k] for k in ('slope', 'tau', 'p_value', 'significant', 'p_ar1', 'phi', 'n', 'first_year', 'last_year')}, 'unsure': unsure}


def p_text(p):
	"""The p-value P in words: 'p = 0.031', 'p < 0.001'; with the digits that tell it from TREND_ALPHA (0.0496, not 0.05)."""
	if p < 0.001:
		return 'p < 0.001'
	return 'p = ' + next((t for t in (f'{p:.{d}g}' for d in range(2, 8)) if p == TREND_ALPHA or (
		float(t) != TREND_ALPHA and (float(t) < TREND_ALPHA) == (p < TREND_ALPHA))), f'{p:.8g}')


def slope_text(slope):
	"""The SLOPE of hectares_trend in hectares per year, with its sign: '-12.3', '+0.042', '0'."""
	if not slope:
		return '0'
	return f'{slope:+,.1f}' if abs(slope) >= 10 else f'{slope:+.2g}'


def flat(t):
	"""Whether the trend T (hectares_trend) is significant with a slope of 0: a class with 0 ha in most years. Its direction is that of tau."""
	return bool(t['significant'] and not t['slope'] and t['tau'])


def trend_text(t):
	"""What the trend T of the hectares (hectares_trend) says: '-12.3 ha per year, significant (p = 0.003; 1985-2026, 42 years)'."""
	text = (f"{slope_text(t['slope'])} ha per year, {'' if t['significant'] else 'not '}significant ({p_text(t['p_value'])}; "
	        f"{t['first_year']}-{t['last_year']}, {t['n']} years)")
	if flat(t):
		text += f"; it {'rises' if t['tau'] > 0 else 'falls'}, although many years are equal"
	if t['significant'] and (t['p_ar1'] or 0) >= TREND_ALPHA:
		text += f", but not if each year depends on the one before (MK-AR1, {p_text(t['p_ar1'])})"
	return text + (', not sure: the % of the area with data gives another conclusion' if t['unsure'] else '')


def summary(rows, step=None, season=None):
	"""The key figures of ROWS (step_rows) for each region and class: [{region, class, label, first, lowest, highest, last,
	changes, trend, n_steps, left_out}]. First, lowest, highest and last (the earliest one of equal ones): {date, name (of the step:
	composite.step_name), ha, coverage, no_data_ha}, or None; changes: first_last, first_lowest and lowest_last, each as
	change gives it, or None with fewer than two steps; trend: that of the hectares over the years (hectares_trend), which does not
	depend on whether the first or the last year was dry, as the changes do. Only of the steps with data whose rows have neither
	low_coverage (they see less of the region than the others) nor partial (they are not whole); the first days of the others are
	in left_out."""
	groups = {}
	for r in rows:
		groups.setdefault((r['region'], r['class']), []).append(r)
	out = []
	for (region, code), every in groups.items():
		used = [r for r in every if r['ha'] is not None and not r.get('partial') and not r.get('low_coverage')]
		one = lambda r: {'date': r['date'], 'name': composite.step_name(r['date'], step, season),  # noqa: E731
		                 **{k: r[k] for k in ('ha', 'coverage', 'no_data_ha')}}
		item = {'region': region, 'class': code, 'label': every[0]['label'], 'first': None, 'lowest': None, 'highest': None,
		        'last': None, 'changes': None, 'trend': hectares_trend(used, step), 'n_steps': len(used),
		        'left_out': [r['date'] for r in every if r not in used]}
		if used:
			first, last = used[0], used[-1]
			low, high = min(used, key=lambda r: r['ha']), max(used, key=lambda r: r['ha'])
			item.update(first=one(first), lowest=one(low), highest=one(high), last=one(last))
			if len(used) > 1:
				item['changes'] = {'first_last': change(first, last), 'first_lowest': change(first, low),
				                   'lowest_last': change(low, last)}
		out.append(item)
	return out


def summary_text(item):
	"""A line with the key figures of a region and class (ITEM of summary): the first, lowest, highest and last step with their
	hectares, the changes in hectares and in % (change_text), those that the pixels without data could turn round said so, and the
	trend over the years (trend_text)."""
	if not item['first']:
		return f"{item['region']}, {item['label']}: no step with enough data"
	of = lambda k: f"{item[k]['ha']:,.1f} ha ({item[k]['name']})"  # noqa: E731

	def by(k, since):
		c = (item['changes'] or {}).get(k)
		if not c or not c['ha']:
			return ''
		return f' [{change_text(c)} from the {since}' + (', not sure: the pixels without data could turn it round' if c['unsure'] else '') + ']'
	return (f"{item['region']}, {item['label']}: first {of('first')}, lowest {of('lowest')}{by('first_lowest', 'first')}, highest "
	        f"{of('highest')}, last {of('last')}{by('first_last', 'first')}{by('lowest_last', 'lowest')}"
	        + (f"; trend {trend_text(item['trend'])}" if item.get('trend') else ''))


def low_coverage(cover):
	"""The warning of the regions of COVER ([(region, fraction with data)]) with data in less than MIN_COVERAGE of their
	area, or None."""
	low = [(r, c) for r, c in cover if c is not None and c < MIN_COVERAGE]
	if not low:
		return None
	names = ', '.join(f"{r} ({'no data' if not c else 'less than 1 %' if c < 0.01 else f'{100 * c:.0f} %'})" for r, c in low[:5])
	return (f"Only a part of the area has data in: {names}{' and others' if len(low) > 5 else ''}. The hectares are those "
	        'of that part, not of the whole region: do not compare them with those of another period or region without '
	        'looking at their coverage. A longer period or fewer pixel filters may give more data (image_count, count in '
	        'the command line, tells how many images there are).')


SHORT_TEST = 0.8  # the exact size of the Mann-Kendall test, as a fraction of alpha, under which chance_share gives it instead of alpha


def mk_size(n, alpha):
	"""The exact share of the series of N independent years without a trend nor ties with p < ALPHA in the Mann-Kendall test, whose
	p-value is that of a normal: with few years it is below ALPHA (at 0.05, 0 with 4, 0.017 with 6, 0.048 with 42)."""
	share = [1.0]  # of the orders of k values, those with each number of inversions
	for k in range(2, n + 1):
		wider = [0.0] * (len(share) + k - 1)
		for i, v in enumerate(share):
			for j in range(k):
				wider[i + j] += v / k
		share = wider
	pairs, sd = n * (n - 1) // 2, math.sqrt(n * (n - 1) * (2 * n + 5) / 18)
	return sum(v for i, v in enumerate(share) if pairs != 2 * i and math.erfc((abs(pairs - 2 * i) - 1) / sd / math.sqrt(2)) < alpha)


def chance_share(alpha=0.05, test='mk', years=None):
	"""The share of the pixels without a trend with p < ALPHA in TEST: ALPHA or, with so few YEARS that the test passes clearly less
	(SHORT_TEST), mk_size (for mk-ar1, which passes less than mk, at most; not for the other tests, which pass more)."""
	if not years or years < 2 or years > 60 or test not in ('mk', 'mk-ar1'):
		return alpha
	size = mk_size(int(years), alpha)
	return size if size < SHORT_TEST * alpha else alpha


def by_chance(ha, alpha=0.05, test='mk', years=None, fdr=None):
	"""What chance alone would give of the classes of a trend, HA ([(region, {class: hectares})], split_no_data), over all the
	features together, or None without any trend computed: {'tested_ha' (the hectares with a trend), 'decrease_ha',
	'increase_ha', 'test', 'years' (those of the period with data)} and
	with ALPHA   'alpha', 'share' (chance_share: ALPHA, or less with few years) and 'expected_ha', share x tested_ha: the
	             hectares with p < ALPHA if no pixel had a trend, half of them decreases and half increases, as the test is two-sided and symmetric. It is the mean over many regions alike
	             and not a limit: the pixels of a region share their weather, so that in one region without trends it can be
	             nearly nothing or many times as much; and it is higher if each year depends on the one before;
	with FDR     (the threshold of trends.bh_threshold) 'fdr', its q, 'p_star', 'm' and 'false_ha', q x the hectares
	             significant (both directions and all the features together). q bounds the mean of the false share over many
	             regions alike, not that of this one, which can be much higher (and 'min_q' when none is significant)."""
	tested, down, up = (sum(sum(h for c, h in by.items() if which(c)) for _, by in ha) for which in (
		lambda c: c in (-1, 0, 1), lambda c: c == -1, lambda c: c == 1))
	if not tested:
		return None
	out = {'tested_ha': tested, 'decrease_ha': down, 'increase_ha': up, 'test': test, 'years': years}
	if fdr is None:
		share = chance_share(alpha, test, years)
		return dict(out, alpha=alpha, share=share, expected_ha=share * tested)
	return dict(out, fdr=fdr['q'], p_star=fdr.get('p_star'), m=fdr.get('m'), false_ha=fdr['q'] * (down + up),
	            **({'min_q': fdr['min_q']} if 'min_q' in fdr else {}))


def chance_number(v, spec=None):
	"""V as chance_text writes it: hectares without decimals from 100 on and with one below, or with the format SPEC."""
	return f'{v:{spec}}' if spec else f"{v:,.{0 if abs(v) >= 100 else 1}f}"


def chance_text(info):
	"""The line of INFO (by_chance) for the results (report_es.chance_text, in Spanish)."""
	num, ar1 = chance_number, info.get('test') == 'mk-ar1'  # which corrects most of the autocorrelation
	down, up, tested = (num(info[k]) for k in ('decrease_ha', 'increase_ha', 'tested_ha'))
	if info.get('fdr') is not None:
		q, share = num(info['fdr'], 'g'), num(100 * info['fdr'], '.3g')
		both, false = info['decrease_ha'] + info['increase_ha'], info['false_ha']
		if info.get('m') == 0:
			return f'False discovery rate q = {q} (Benjamini-Hochberg): no pixel with a p-value to compare.'
		if not both:
			least = info.get('min_q')
			return (f'No pixel is significant at the false discovery rate q = {q} (Benjamini-Hochberg)' + (
				f'; the smallest q with any is {num(least, ".3g")}' if least else '') + '. That does not prove that there is no trend: '
				'few years only show the strong ones.')
		p = f", p ≤ {num(info['p_star'], '.3g')}" if info.get('p_star') else ''
		less, which = min((info['decrease_ha'], 'decrease'), (info['increase_ha'], 'increase'))
		return (f'False discovery rate q = {q} (Benjamini-Hochberg{p}): over many regions alike, on average at most {share} % of what is '
		        f'significant would be false; of the {num(both)} ha significant here, about {num(false)} ha, decreases and increases '
		        'together. It is a mean, not a limit: in a single region it can be much more' + (
		        ', and it is somewhat more if each year depends on the one before (mk-ar1 corrects most of that, not all)' if ar1 else
		        ', and it is more if each year depends on the one before (the test mk-ar1 corrects most of that)') + '.' + (
		        f' The {num(less)} ha of {which} are fewer than those: all of them could be false.' if 0 < less < false else ''))
	a, share, every, half = num(info['alpha'], 'g'), num(100 * info['share'], '.2g'), num(info['expected_ha']), num(info['expected_ha'] / 2)
	few = f", as with {info['years']} years the test passes less than {num(100 * info['alpha'], 'g')} %" if info['share'] < info['alpha'] else ''
	return (f'Expected by chance: if no pixel had a trend, about {every} ha ({share} % of the {tested} ha tested{few}) would still have '
	        f'p < {a}, {half} ha as decreases and {half} ha as increases; here they are {down} ha and {up} ha. It is a mean, not a '
	        'limit: neighbouring pixels change together, and in a single region chance can give much more or much less' + (
	        ', and it gives somewhat more if each year depends on the one before (mk-ar1 corrects most of that, not all)' if ar1 else
	        ', and it gives more if each year depends on the one before (the test mk-ar1 corrects most of that)') +
	        '. The false discovery rate (fdr) limits, on average, the false share of what is significant.')


def add_chance(rows, share):
	"""ROWS of the classes of a trend with by_chance_ha in each: the hectares of the class expected by chance in its feature if
	no pixel had a trend (half of SHARE, chance_share, of its hectares with a trend, for the decreases and for the increases; None for the
	class without a significant trend and in a feature without data)."""
	tested = {}
	for i, r in enumerate(rows):  # the three classes of each feature follow one another (also of those of the same name)
		tested[i // len(TREND)] = tested.get(i // len(TREND), 0.0) + (r['ha'] or 0.0)
	return [dict(r, by_chance_ha=share / 2 * tested[i // len(TREND)] if r['class'] and tested[i // len(TREND)] else None)
	        for i, r in enumerate(rows)]


def rows(ha, classes, extra=None, cover=None):
	"""Rows [{region, class, label, ..., ha, percent}] of every class of CLASSES ([(class, label, {more columns})]) in
	each feature of HA ([(region, {class: hectares})], see hectares), with the columns of EXTRA in each one; percent of
	the area with a class of the feature (None if it has none). With COVER (the fraction of each feature with data, in
	their order: split_no_data), also its coverage, and ha None in a feature without data."""
	out = []
	for i, (region, by) in enumerate(ha):
		total = sum(by.get(c, 0.0) for c, _, _ in classes)
		for c, label, more in classes:
			h = by.get(c, 0.0) if total or cover is None else None
			out.append(dict({'region': region}, **(extra or {}), **{'class': c, 'label': label}, **more,
			                ha=h, percent=100 * h / total if total else None,
			                **({} if cover is None else {'coverage': cover[i]})))
	return out


def by_landcover(ha, classes):
	"""The hectares of each feature of HA ([(region, {class: hectares})], see hectares) of the classes of a land cover
	map (CLASSES: [(class, label, {'landcover': its broad land cover})]) summed by broad land cover: [{region,
	landcover, label, ha, percent}], in the order of the features and of the broad land covers; percent of the area with
	a class of the feature (None if it has none)."""
	order = [c['key'] for c in landcover.classes()]
	out = []
	for region, by in ha:
		total = sum(by.get(c, 0.0) for c, _, _ in classes)
		acc = {}
		for c, _, more in classes:
			acc[more['landcover']] = acc.get(more['landcover'], 0.0) + by.get(c, 0.0)
		for k in sorted(acc, key=lambda k: order.index(k) if k in order else len(order)):
			out.append({'region': region, 'landcover': k, 'label': landcover.label(k), 'ha': acc[k],
			            'percent': 100 * acc[k] / total if total else None})
	return out


def by_group(ha, classes, group):
	"""The hectares of each feature of HA ([(region, {class: hectares})], see hectares) of the classes of a categorical
	layer (CLASSES: [(class, label, {'group': its group, ...})], the ecoregions with their biome) summed by group: [{region,
	group, label, ha, percent}], in the order of the features and of the codes of the groups, only those with area;
	GROUP is the categorical entry of the groups (BIOME), for their labels; percent of the area with a class of the
	feature (None if it has none)."""
	from . import categorical
	out = []
	for region, by in ha:
		total = sum(by.get(c, 0.0) for c, _, _ in classes)
		acc = {}
		for c, _, more in classes:
			if by.get(c):
				acc[more['group']] = acc.get(more['group'], 0.0) + by[c]
		for g in sorted(acc):
			out.append({'region': region, 'group': g, 'label': categorical.label(group, g), 'ha': acc[g],
			            'percent': 100 * acc[g] / total if total else None})
	return out


# Changes of a land cover map between two years -----------------------------------------------------------------------

PAIR = 1000  # the pair of classes of a pixel: its class in the first year × PAIR + its class in the other (< 1000)


def pairs(first, other):
	"""The image of the pair of classes of each pixel (band 'class'): its class in the image FIRST × PAIR + its class in
	OTHER, masked where either is."""
	return ee.Image(first).multiply(PAIR).add(ee.Image(other)).toInt().rename('class')


BITS = 1000000  # over the code of a pair of classes (at most 999999), the pairs of consecutive maps in which the pixel differs


def maps_between(m, year, other_year):
	"""The years of the land cover map M from YEAR to OTHER_YEAR, both included, the first one first."""
	first, last = sorted((year, other_year))
	return [y for y in landcover.years(m) if first <= y <= last]


def with_steps(img, maps):
	"""The image of pairs IMG (see pairs) with, over the code of each pixel, BITS times the sum of 2^i of the pairs i of
	consecutive images of MAPS (those of maps_between) whose class differs there; a pixel without class in one of the two
	does not count as a change."""
	bits = ee.Image(0)
	for i, (a, b) in enumerate(zip(maps, maps[1:])):
		bits = bits.add(ee.Image(a).neq(ee.Image(b)).unmask(0, False).multiply(2 ** i))
	return ee.Image(img).add(bits.multiply(BITS)).toInt().rename('class')


def split_steps(ha, years):
	"""(HA without the pairs of consecutive maps in its codes, by_pair) of HA, the hectares (see hectares) of the image of
	with_steps over the maps of YEARS. by_pair: [{region, year, other_year, ha, percent}], the hectares of each region whose class
	differs between each two consecutive maps, and their % of the area with a class in the first and the last year. A pixel can
	change more than once, or come back to its class: they do not add up to the change between the first and the last year."""
	plain, out = [], []
	for region, by in ha:
		pairs_, steps = {}, [0.0] * (len(years) - 1)
		for code, h in by.items():
			bits, pair = divmod(int(code), BITS)
			pairs_[pair] = pairs_.get(pair, 0.0) + h
			for i in range(len(steps)):
				if bits >> i & 1:
					steps[i] += h
		plain.append((region, pairs_))
		out.append((region, steps, sum(pairs_.values())))
	names = [region for region, _ in numbered(plain)]
	return plain, [{'region': name, 'year': a, 'other_year': b, 'ha': h, 'percent': 100 * h / total if total else None}
	               for name, (_, steps, total) in zip(names, out) for a, b, h in zip(years, years[1:], steps)]


def _ha(value):
	"""The hectares VALUE in words: '13,106', '5.3'."""
	return f'{value:,.0f}' if value >= 10 or not value else f'{value:.2g}' if value >= 0.01 else '<0.01'


def _share(percent):
	"""PERCENT in words, with its sign: '45 %', '0.6 %', '<0.01 %'."""
	if percent < 0.01:
		return '<0.01 %'
	return f'{percent:.0f} %' if percent >= 10 else f'{percent:.2g} %'


def most_changed(by_pair, region):
	"""The row of BY_PAIR (see split_steps) of REGION with the most hectares, or None if none of its maps differ."""
	rows = [r for r in by_pair or [] if r['region'] == region and r['ha'] > 0]
	return max(rows, key=lambda r: r['ha']) if rows else None


def chart_note(by_pair, region, es=False):
	"""The line under the title of the chart of the changes of REGION (in Spanish with ES): that they mix changes of method, and
	the pair of consecutive maps with most change (BY_PAIR); None if there is no change."""
	top = most_changed(by_pair, region)
	if not top:
		return None
	ha, share = _ha(top['ha']), _share(top['percent'])
	if es:
		ha, share = (t.translate(str.maketrans(',.', '\xa0,')) for t in (ha, share))
		return (f"Mezcla cambios del terreno y cambios de método del mapa. El par de mapas seguidos que más cambia: "
		        f"{top['year']}-{top['other_year']}, {ha} ha ({share})")
	return (f"Mixes changes on the ground with changes of method of the map. The consecutive maps that differ most: "
	        f"{top['year']}-{top['other_year']}, {ha} ha ({share})")


WARNED = 3  # the regions that the warning names, those with most change; the others are in by_pair


def method_warning(m, year, other_year, by_pair, change):
	"""The warning that the changes of the land cover map M from YEAR to OTHER_YEAR mix changes on the ground with changes of method
	(landcover.METHOD_CHANGES), with the pair of consecutive maps of each region with most change (BY_PAIR, see split_steps;
	CHANGE: see changed), or without the pairs if BY_PAIR is None (a table of a result without them); None for another map, or if
	nothing changed."""
	if by_pair is None:
		by_pair = [{'region': region, 'year': year, 'other_year': other_year, 'ha': ha, 'percent': 100 * ha / (ha + same)}
		           for region, (ha, same) in change.items() if ha + same]
	tops = [(region, ha, most_changed(by_pair, region)) for region, (ha, _) in change.items()]
	tops = sorted((t for t in tops if t[2]), key=lambda t: -t[2]['ha'])
	if m['key'] not in landcover.METHOD_CHANGES or not tops:
		return None
	said = []
	for region, ha, top in tops[:WARNED]:
		rest = [f"{r['year']}-{r['other_year']}, {_ha(r['ha'])} ha" for r in by_pair if r['region'] == region and r is not top]
		said.append(f"{region}: {_ha(ha)} ha differ between {year} and {other_year}" + (
			f"; the consecutive maps that differ most are {top['year']}-{top['other_year']}, with {_ha(top['ha'])} ha, "
			f"{_share(top['percent'])} of the area (the others: {'; '.join(rest)})" if rest else
			f", {_share(top['percent'])} of the area"))
	more = len(tops) - WARNED
	years = sorted((year, other_year))
	return (f"The difference between two maps of {m['name']} mixes changes on the ground with changes of method and corrections of the "
	        f"maps. {'. '.join(said)}." + (f' {more} more region{"s" if more > 1 else ""} in the table of the pairs of maps (by_pair).' if more > 0 else '')
	        + (' In Spain, the map of 2006 was remade with another method (from SIOSE, a more detailed map) and that of 2000 was not; those of '
	           'Earth Engine seem to have the remade one, so much of the change between them may be of the method.' if years[0] <= 2000 and years[1] >= 2006 else '')
	        + ' Do not read it as a rate of change: Copernicus advises its CLC-Change layers for that, which MonitorEO does not have. '
	          'Check it with a satellite series (e.g. the NDVI) or orthophotos.')


def numbered(ha):
	"""HA ([(region, {...})], see hectares) with the features of the same name numbered from the second one ('Sierra
	Nevada (2)'), as the viewer names them, so that the changes of each one stay apart."""
	seen, out = {}, []
	for region, by in ha:
		seen[region] = seen.get(region, 0) + 1
		out.append((region if seen[region] == 1 else f'{region} ({seen[region]})', by))
	return out


def transition_rows(ha, m, year, other_year):
	"""Rows [{region, map, year, other_year, from_class, from_label, from_landcover, to_class, to_label, to_landcover,
	ha, percent}] of the pairs of classes with area of each feature of HA ([(region, {pair: hectares})], see hectares
	and pairs; those of the same name numbered, see numbered) of the land cover map M, sorted by hectares; percent of
	the area with a class in both years."""
	names = {code: (f'{code} {name}', k) for code, name, k in landcover_classes(m)}
	out = []
	for region, by in numbered(ha):
		total = sum(by.values())
		for pair, h in sorted(by.items(), key=lambda x: -x[1]):
			a, b = divmod(int(pair), PAIR)
			fa, fb = names.get(a, (str(a), None)), names.get(b, (str(b), None))
			out.append({'region': region, 'map': m['name'], 'year': year, 'other_year': other_year, 'from_class': a,
			            'from_label': fa[0], 'from_landcover': fa[1], 'to_class': b, 'to_label': fb[0],
			            'to_landcover': fb[1], 'ha': h, 'percent': 100 * h / total if total else None})
	return out


def broad_transitions(rows):
	"""The ROWS of transition_rows summed by broad land cover: [{region, from_landcover, from_label, to_landcover,
	to_label, ha, percent}], in the order of the broad land covers."""
	acc = {}
	for r in rows:
		k = (r['region'], r['from_landcover'], r['to_landcover'])
		acc.setdefault(k, {'region': r['region'], 'from_landcover': r['from_landcover'],
		                   'from_label': landcover.label(r['from_landcover']), 'to_landcover': r['to_landcover'],
		                   'to_label': landcover.label(r['to_landcover']), 'ha': 0.0, 'percent': 0.0})
		acc[k]['ha'] += r['ha']
		acc[k]['percent'] += r['percent'] or 0.0
	order = [c['key'] for c in landcover.classes()]
	pos = lambda k: order.index(k) if k in order else len(order)
	return sorted(acc.values(), key=lambda r: (r['region'], pos(r['from_landcover']), pos(r['to_landcover'])))


def changed(rows):
	"""{region: (changed hectares, unchanged hectares)} of the ROWS of transition_rows: a pixel is unchanged if it has
	the same class of the map in both years."""
	out = {}
	for r in rows:
		c, u = out.get(r['region'], (0.0, 0.0))
		out[r['region']] = (c, u + r['ha']) if r['from_class'] == r['to_class'] else (c + r['ha'], u)
	return out
