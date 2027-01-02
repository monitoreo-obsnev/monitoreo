"""The control area of a disturbance: a ring around the affected area, as the EVEREST case studies built it
(herramientas/zonas.py): the land from GAP to GAP + WIDTH metres from the affected area (150 and 1500 m by default),
without the land near the areas of EXCLUDE (other fires or disturbances, within GAP of them) and, with WITHIN, only
inside that region (e.g. the protected area). Its pixels are then matched with those of the affected area by the
variables of MATCH (by default the elevation of the Copernicus DEM): a condition of where with their percentiles 5 and
95 in the affected area, for both areas. Used by services.control_ring, and by time_series and recovery_metrics with
ring: the series of the affected area, of the control and of their difference (a BACI design), which separates the
effect of the disturbance from the variability of the climate of the region.

The ring is a buffer in metres of the affected area (Earth Engine, with an error of MAX_ERROR m): its pixels of the
same ecosystem are not guaranteed, only those of the same elevation; check the map of the ring, add conditions of where
(e.g. a land cover) or give another control area (a feature of the region) when they differ.

The strata (STRATA, by default): the pixels of both areas are matched by strata of elevation (of ELEVATION_STEP m)
and aspect (ASPECT_CLASSES sectors of 45 degrees, and the flat pixels apart), a coarsened exact matching (Iacus,
King & Porro 2012, doi 10.1093/pan/mpr013): the share of each stratum in the control is made that of the affected area by keeping, at
random (a fixed seed), a fraction of the control pixels of each stratum (fractions: the ratio of its share in the
affected area to its share in the control, divided by the greatest ratio kept), the expected value of the weights of
CEM with pixels instead of weights, so that every tool that reads the pixels of a where (a mask) reads it. The strata
of the affected area without control pixels, and those with the fewest control pixels for their affected pixels, up to
MAX_DROP of the affected pixels, are left out of both areas: without them, a single stratum with almost no control
would leave almost no control in the others. The strata are a condition of where of their own ({'strata': {...}}, see
strata_mask), with the affected area (the region given), the limits of the strata and the fraction of each one.
Without strata (strata false), the pixels of both areas are only those between the percentiles 5 and 95 of MATCH in
the affected area (the method until v0.3.146), which trims the tails of the elevation but not its distribution inside
them: in a fire of 2022 in the south of Spain its SMD of the elevation was 0.86.

The balance of the matched pixels (balance): the standardized mean difference (SMD) of each covariate of BALANCE
(elevation, slope and northness, the cosine of the aspect) between both areas, after every condition of where, as the
matching of observational studies checks it (Austin 2009, doi 10.1002/sim.3697; Stuart 2010, doi 10.1214/09-STS313):
(mean of the affected area - mean of the control) / sqrt((variance of one + variance of the other) / 2), with no unit,
so that covariates of any unit compare. An |SMD| above SMD_LIMIT (0.25: Stuart 2010, after Rubin 2001) is an imbalance
that the difference affected - control may carry: a warning (coverage.ControlBalanceWarning). The percentiles of
MATCH trim the tails of the elevation, but not its distribution inside them, nor the other covariates.

The pixels of the analysis: the strata match pixels of 30 m, but the series is computed on those of its own scale, and a
ring of 1500 m can be a handful of pixels of 500 m of MODIS. The pixels of the control with data at that scale are
counted (pixels): none, an error; fewer than MIN_PIXELS, a warning (coverage.ControlPixelsWarning) with the narrowest
ring of WIDTHS that gives them, tried in Earth Engine (services._better_ring) and not extrapolated from its area,
because the strata keep a share of the ring that jumps with its width: around the fire of Sierra Bermeja (2021) a ring
of 1500 m has 18 pixels of 500 m, one of 3500 m, 21, and one of 6000 m, 188. A gap smaller than the pixel is a warning
too: the pixels at the edge of both areas mix burnt and unburnt land (gap_warning).

The other fires: the land burnt by another fire in the period is not a control. When the affected area is a burnt area
of EFFIS ({'effis_id': ID}), the other ones of the period that touch the ring are looked for in EFFIS, and a warning
(coverage.ControlFiresWarning) gives their ids, ready for EXCLUDE; with exclude 'effis' they are left out by themselves,
and the warning says which. EFFIS does not have every fire: many small ones are missing.
"""

import ee

DEFAULTS = {'gap': 150.0, 'width': 1500.0, 'exclude': None, 'within': None, 'match': None, 'strata': True}
MATCH_DEFAULT = ['ELEVATION']  # without strata: the percentiles of the elevation (with strata, none by default)
ELEVATION_STEP = 100.0  # m, the strata of elevation
ASPECT_CLASSES = 8  # sectors of 45 degrees of the aspect: north (337.5 to 22.5), north-east... (with 4, the
# northness still differed inside each sector: SMD -0.24 in the ring of Lanjarón, -0.03 with 8)
MAX_DROP = 0.05  # the share of the affected pixels that the strata with fewest control pixels may leave out
SEED = 0
MIN_CONTROL = 100  # control pixels of 30 m kept at least: fewer, a warning
MIN_PIXELS = 30  # control pixels of the analysis (at its scale) at least: fewer, a warning. A convention, not a test
WIDTHS = (2000, 3000, 4000, 5000, 6000, 8000, 10000, 15000, 20000)  # m, those tried to propose a wider ring
UNKNOWN = 'unknown'  # the search of a wider ring did not end: nothing is said of those of WIDTHS
EFFIS = 'effis'  # exclude: every other burnt area of EFFIS of the period in the ring
FIRES_NAMED = 10  # the fires that the warning describes; the ids are given for all
EFFIS_SINCE = 2000  # the first year of the burnt areas of EFFIS (perimeters.FIRST_YEAR)
MATCH = {'ELEVATION': 'Copernicus', 'SLOPE': 'Copernicus'}  # the fixed layers that can match the pixels
PERCENTILES = (5, 95)
BALANCE = {'ELEVATION': 'Copernicus', 'SLOPE': 'Copernicus', 'NORTHNESS': 'Copernicus'}  # NORTHNESS: cos(ASPECT)
SMD_LIMIT = 0.25
MAX_ERROR = 10  # metres, of the buffers of the ring
NAMES = ('affected', 'control')


def check(ring):
	"""The options of RING (True, or a dictionary of DEFAULTS' keys) with their defaults, checked before Earth Engine:
	ValueError for an unknown key, a gap below 0, a width of 0 or less, or a variable of match that cannot match."""
	if ring is True:
		ring = {}
	if not isinstance(ring, dict):
		raise ValueError(f'ring: true, or the options of the control ring {sorted(DEFAULTS)}, not {ring!r}')
	unknown = sorted(set(ring) - set(DEFAULTS))
	if unknown:
		raise ValueError(f"ring: unknown options {', '.join(unknown)}; the options are {', '.join(sorted(DEFAULTS))}")
	out = dict(DEFAULTS, **{k: v for k, v in ring.items() if v is not None})
	try:
		out['gap'], out['width'] = float(out['gap']), float(out['width'])
	except (TypeError, ValueError):
		raise ValueError('ring: gap and width are distances in metres (e.g. 150 and 1500)') from None
	if out['gap'] < 0 or out['width'] <= 0:
		raise ValueError('ring: gap (the distance from the affected area) is 0 or more metres, and width (that of the '
		                 'ring) more than 0')
	if not out['exclude']:
		out['exclude'] = None
	elif isinstance(out['exclude'], str):
		if out['exclude'].strip().lower() != EFFIS:
			raise ValueError('ring: exclude is a region (e.g. {"effis_id": [203085]}), or "effis": the other burnt areas '
			                 f"of EFFIS of the period in the ring, not {out['exclude']!r}")
		out['exclude'] = EFFIS
	strata = out['strata']
	if strata in (True, None) or strata == {}:
		strata = {}
	elif strata is False:
		strata = None
	elif isinstance(strata, dict):
		unknown = sorted(set(strata) - {'elevation_step', 'aspect_classes'})
		if unknown:
			raise ValueError(f"ring: strata takes elevation_step (m) and aspect_classes, not {', '.join(unknown)}")
	else:
		raise ValueError(f'ring: strata is true (the default), false, or {{"elevation_step": 100, "aspect_classes": 8}}, '
		                 f'not {strata!r}')
	if strata is not None:
		try:
			step = float(strata.get('elevation_step', ELEVATION_STEP))
			classes = int(strata.get('aspect_classes', ASPECT_CLASSES))
		except (TypeError, ValueError):
			raise ValueError('ring: strata has elevation_step (metres, e.g. 100) and aspect_classes (0, 4 or 8)') from None
		if step <= 0 or classes not in (0, 1, 4, 8):
			raise ValueError('ring: the elevation_step of strata is more than 0 metres, and aspect_classes 0 or 1 (no '
			                 'aspect), 4 or 8')
		strata = {'elevation_step': step, 'aspect_classes': max(classes, 1)}
	out['strata'] = strata
	match = out['match'] if out['match'] is not None else ([] if strata else MATCH_DEFAULT)
	match = [match] if isinstance(match, str) else list(match or [])
	wrong = [m for m in match if str(m).upper() not in MATCH]
	if wrong:
		raise ValueError(f"ring: match takes {', '.join(MATCH)} (fixed layers of the Copernicus DEM), not "
		                 f"{', '.join(map(str, wrong))}; give other conditions in where")
	out['match'] = [str(m).upper() for m in match]
	return out


def zones(regions, opts, exclude=None, within=None):
	"""ee.FeatureCollection of two features, the affected area (the union of the features of REGIONS) and its control
	ring (see the module) with the options OPTS (check), named 'affected' and 'control'; EXCLUDE and WITHIN are the
	ee.FeatureCollection of those options, or None."""
	affected = regions.geometry().dissolve(MAX_ERROR)
	gap, width = opts['gap'], opts['width']
	outer = affected.buffer(gap + width, MAX_ERROR)
	inner = affected.buffer(gap, MAX_ERROR) if gap > 0 else affected
	ring = outer.difference(inner, MAX_ERROR)
	if exclude is not None:
		ring = ring.difference(exclude.geometry().buffer(gap, MAX_ERROR) if gap > 0 else exclude.geometry(), MAX_ERROR)
	if within is not None:
		ring = ring.intersection(within.geometry(), MAX_ERROR)
	return ee.FeatureCollection([ee.Feature(affected, {'name': NAMES[0]}), ee.Feature(ring, {'name': NAMES[1]})])


def pixels(rows):
	"""The pixels of the control with data in the series ROWS ([{region, n_pixels}]): those of its step with the most
	(the clouds of the others are of the coverage), 0 without any."""
	return int(max((r.get('n_pixels') or 0 for r in rows if r['region'] == NAMES[1]), default=0))


def pixels_text(n, scale, gap, width, better=None):
	"""The text about the N pixels of SCALE m of a control ring of GAP and WIDTH m, that of the error (0) or of the warning
	(fewer than MIN_PIXELS), or None. BETTER: {'gap', 'width', 'pixels'}, a ring tried that has enough of them; None: none
	of WIDTHS has; UNKNOWN: they could not all be tried."""
	if n >= MIN_PIXELS:
		return None
	what = f'the control ring ({width:g} m wide, {gap:g} m from the affected area) has '
	what += f'no pixel of {scale:g} m with data' if not n else \
		f"{n} pixel{'s' if n > 1 else ''} of {scale:g} m (fewer than {MIN_PIXELS})"
	why = ': there is no control to compare with; ' if not n else \
		': its series is that of a few places, not of the unburnt land around, and may change by chance; '
	if better and better != UNKNOWN:
		return (f"{what}{why}give a wider ring, e.g. gap {better['gap']:g} and width {better['width']:g} (about "
		        f"{better['pixels']} pixels)")
	if better == UNKNOWN:
		return (f'{what}{why}a wider ring with enough of them could not be looked for: try other widths, or use a variable of '
		        'finer pixels')
	return (f'{what}{why}no ring of up to {WIDTHS[-1]:g} m has {MIN_PIXELS} of them: use a variable of finer pixels, fewer '
	        'conditions of where, strata with a larger elevation_step or fewer aspect_classes, or a control area of your own')


def gap_warning(gap, scale):
	"""The text of the warning of a GAP (m) smaller than the pixel of SCALE m of the analysis, or None."""
	if not scale or gap >= scale:
		return None
	return (f'the gap of the control ring ({gap:g} m) is smaller than the pixel ({scale:g} m): the pixels at the edge mix '
	        'land of the affected area and of the control, which brings their series closer; give a gap of '
	        f'{scale:g} m or more')


def fires_text(found, excluded, exclude=None, when='of the period'):
	"""The text of the warning of the fires in the ring: FOUND ([{effis_id, firedate, area_ha}] of
	perimeters.find_burnt_areas), those inside it, or EXCLUDED, those left out of it by exclude 'effis'; None without
	any. EXCLUDE: the region left out of the ring as given: its ids go on in the exclude proposed. WHEN: the
	fires looked for, 'of the period' or 'of any year'."""
	fires = excluded or found
	if not fires:
		return None
	named = ', '.join(f"{f['effis_id']} ({f['firedate']}, {f['area_ha']:,.0f} ha)" for f in fires[:FIRES_NAMED])
	named += f' and {len(fires) - FIRES_NAMED} more' if len(fires) > FIRES_NAMED else ''
	n = f"{len(fires)} other fire{'s' if len(fires) > 1 else ''} of EFFIS"
	if excluded:
		return f'{n} {when} left out of the control ring: {named}'
	ids = [f['effis_id'] for f in fires]
	given = exclude.get('effis_id') if isinstance(exclude, dict) else None
	before = list(given) if isinstance(given, (list, tuple)) else [given] if given is not None else []
	add = 'leave them out with exclude ' if before or not exclude else 'leave them out too, with those of exclude: '
	return (f'{n} {when} inside the control ring: {named}; the control has land burnt too, or still recovering, which '
	        f'biases the difference; {add}{{"effis_id": {[int(i) for i in before] + ids}}}')


def effis_since_text(start, since=None):
	"""The text of the warning of a period that begins at START (YYYY-MM-DD, None: any year) before SINCE, the first year that
	the search of EFFIS had (by default EFFIS_SINCE, its first one), or None."""
	since = since or EFFIS_SINCE
	if start and int(str(start)[:4]) >= since:
		return None
	return (f'the search of the other fires in EFFIS only has the burnt areas since {since}: earlier fires inside the control ring '
	        'were not looked for; check them in another source')


def difference_rows(rows):
	"""The rows of the difference affected - control of the series ROWS (those of both, by region and date): a row
	per date with both values, region 'affected - control' and the value of their difference."""
	by = {}
	for r in rows:
		by.setdefault(r['date'], {})[r['region']] = r
	out = []
	for date in sorted(by):
		a, c = by[date].get(NAMES[0]), by[date].get(NAMES[1])
		if a and c and a.get('value') is not None and c.get('value') is not None:
			out.append({'region': f'{NAMES[0]} - {NAMES[1]}', 'date': date, 'value': a['value'] - c['value'],
			            'n_pixels': None, 'n_images': a.get('n_images'),
			            # the coverage of the difference: that of the area with fewer data
			            **({'coverage': min(a['coverage'], c['coverage'])}
			               if a.get('coverage') is not None and c.get('coverage') is not None else {}),
			            # an incomplete total; a step that sees less of either area than the others
			            **{k: 1 for k in ('partial', 'low_coverage') if a.get(k) or c.get(k)}})
	return out


def smd(mean_a, var_a, mean_c, var_c):
	"""The standardized mean difference (see the module) of a covariate of mean MEAN_A and variance VAR_A in the affected
	area and MEAN_C, VAR_C in the control: None without a value, 0 where both have no variance and the same mean."""
	if None in (mean_a, var_a, mean_c, var_c):
		return None
	pooled = ((var_a + var_c) / 2) ** 0.5
	if pooled == 0:
		return 0.0 if mean_a == mean_c else None
	return (mean_a - mean_c) / pooled


def balance(stats):
	"""{covariate: {'affected', 'control' (the means), 'smd'}} of STATS ({name of the area: {'<covariate>_mean',
	'<covariate>_variance'}}), the SMD rounded to 3 decimals, and the covariates whose |SMD| is above SMD_LIMIT."""
	out, off = {}, []
	a, c = stats.get(NAMES[0]) or {}, stats.get(NAMES[1]) or {}
	for name in BALANCE:
		ma, mc = a.get(f'{name}_mean'), c.get(f'{name}_mean')
		d = smd(ma, a.get(f'{name}_variance'), mc, c.get(f'{name}_variance'))
		out[name] = {'affected': ma, 'control': mc, 'smd': None if d is None else round(d, 3)}
		if d is not None and abs(d) > SMD_LIMIT:
			off.append(name)
	return out, off


def is_strata(condition):
	"""Whether CONDITION of where is that of the strata of a control ring (see strata_mask)."""
	return isinstance(condition, dict) and 'strata' in condition


def strata_codes(elevation, aspect, base, step, classes):
	"""ee.Image of the stratum of each pixel: its band of elevation from BASE (m) in steps of STEP, times CLASSES + 1,
	plus its sector of the aspect (CLASSES sectors centred on the north, the first; the last, CLASSES, the flat pixels,
	which have no aspect: they are a stratum of their own, not left out; 1: no aspect). ELEVATION and ASPECT (degrees
	from the north) are ee.Image."""
	band = elevation.subtract(base).divide(step).floor().max(0)
	if classes <= 1:
		return band.toInt().rename('stratum')
	width = 360.0 / classes
	sector = aspect.add(width / 2).mod(360).divide(width).floor().unmask(classes)
	return band.multiply(classes + 1).add(sector).toInt().rename('stratum')


def stratum_text(code, base, step, classes):
	"""The stratum CODE (see strata_codes) in words, e.g. '1500-1600 m, south'."""
	names = {4: ['north', 'east', 'south', 'west'],
	         8: ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west']}
	band, sector = divmod(int(code), classes + 1) if classes > 1 else (int(code), None)
	low = base + band * step
	text = f'{low:g}-{low + step:g} m'
	if sector == classes:
		return f'{text}, flat'
	return f'{text}, {names[classes][sector]}' if sector is not None and classes in names else text


def fractions(affected, control, max_drop=MAX_DROP):
	"""The fraction of the control pixels of each stratum to keep, so that the control has the shares of the strata of
	the affected area: AFFECTED and CONTROL are {stratum: pixels}. The strata are kept from the best supported (the
	least ratio of the share in the affected area to that in the control) while the affected pixels left out (those of
	the strata not kept) are at most MAX_DROP of them; the fraction of each stratum kept is its ratio divided by the
	greatest ratio kept. Returns ({stratum: fraction} of the strata kept, {'dropped_share': the share of the affected
	pixels left out, 'control_kept': the control pixels kept (expected), 'control_share': their share of the control,
	'strata': the strata kept, 'strata_affected': the strata of the affected area})."""
	na, nc = float(sum(affected.values())), float(sum(control.values()))
	if not na or not nc:
		return {}, {'dropped_share': 1.0, 'control_kept': 0.0, 'control_share': 0.0, 'strata': 0,
		            'strata_affected': len([k for k, v in affected.items() if v])}
	ratio = {k: (affected[k] / na) / (control.get(k, 0) / nc) for k in affected if affected[k] and control.get(k)}
	order = sorted(ratio, key=lambda k: (ratio[k], k))
	kept, covered = [], 0.0
	for k in order:  # the best supported first
		kept.append(k)
		covered += affected[k] / na
	# leave out the worst supported strata while the affected pixels left out stay within max_drop
	while len(kept) > 1 and 1 - (covered - affected[kept[-1]] / na) <= max_drop + 1e-12:
		covered -= affected[kept.pop()] / na
	top = max(ratio[k] for k in kept) if kept else 1.0
	out = {k: ratio[k] / top for k in kept}
	control_kept = sum(control[k] * f for k, f in out.items())
	return out, {'dropped_share': round(1 - covered, 4), 'control_kept': round(control_kept, 1),
	             'control_share': round(control_kept / nc, 4), 'strata': len(out),
	             'strata_affected': len([k for k, v in affected.items() if v])}


def strata_condition(region, base, step, classes, keep, seed=SEED):
	"""The condition of where of the strata (see strata_mask) of the affected area REGION (a region of the tools)."""
	return {'strata': {'elevation_from': base, 'elevation_step': step, 'aspect_classes': classes,
	                   'control': {str(k): round(float(f), 6) for k, f in sorted(keep.items())}, 'seed': seed},
	        'affected': region}


def strata_mask(condition, image, region_of):
	"""The mask (1) of the pixels kept by the CONDITION of the strata: those of the affected area (CONDITION['affected'],
	read with REGION_OF, e.g. monitoreo.areas.region) in a stratum kept, and those outside it (the control) in a stratum
	kept with the probability of its fraction (a random number of SEED on a grid of 30 m, so that a pixel is kept or
	not in every image and tool). IMAGE(name): the ee.Image of the fixed layer NAME (ELEVATION, ASPECT) of the
	Copernicus DEM."""
	st = condition['strata']
	classes = int(st.get('aspect_classes') or 1)
	codes = strata_codes(image('ELEVATION'), image('ASPECT') if classes > 1 else None, float(st['elevation_from']),
	                     float(st['elevation_step']), classes)
	keys = [int(k) for k in st['control']]
	frac = [float(v) for v in st['control'].values()]
	if not keys:
		return ee.Image(0).selfMask()
	supported = codes.remap(keys, [1] * len(keys), 0)
	share = codes.remap(keys, frac, 0)
	random = ee.Image.random(int(st.get('seed') or 0)).reproject(ee.Projection('EPSG:4326').atScale(30))
	inside = ee.Image(0).paint(region_of(condition['affected']), 1)
	return inside.multiply(supported).add(inside.Not().multiply(random.lt(share))).gt(0)


def strata_text(condition):
	"""The CONDITION of the strata in words, for the README and the reports."""
	st = condition['strata']
	classes = int(st.get('aspect_classes') or 1)
	aspect = f' and {classes} sectors of aspect' if classes > 1 else ''
	return (f"matched by strata of elevation of {st['elevation_step']:g} m (from {st['elevation_from']:g} m){aspect} "
	        f"(Copernicus DEM): the control pixels of each stratum kept at random (seed {st.get('seed', 0)}) in the "
	        f"share of the stratum in the affected area ({len(st['control'])} strata)")
