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

The balance of the matched pixels (balance): the standardized mean difference (SMD) of each covariate of BALANCE
(elevation, slope and northness, the cosine of the aspect) between both areas, after every condition of where, as the
matching of observational studies checks it (Austin 2009, doi 10.1002/sim.3697; Stuart 2010, doi 10.1214/09-STS313):
(mean of the affected area - mean of the control) / sqrt((variance of one + variance of the other) / 2), with no unit,
so that covariates of any unit compare. An |SMD| above SMD_LIMIT (0.25: Stuart 2010, after Rubin 2001) is an imbalance
that the difference affected - control may carry: a warning (coverage.ControlBalanceWarning). The percentiles of
MATCH trim the tails of the elevation, but not its distribution inside them, nor the other covariates.
"""

import ee

DEFAULTS = {'gap': 150.0, 'width': 1500.0, 'exclude': None, 'within': None, 'match': ['ELEVATION']}
MATCH = {'ELEVATION': 'Copernicus', 'SLOPE': 'Copernicus'}  # the fixed layers that can match the pixels
PERCENTILES = (5, 95)
BALANCE = {'ELEVATION': 'Copernicus', 'SLOPE': 'Copernicus', 'NORTHNESS': 'Copernicus'}  # NORTHNESS: cos(ASPECT)
SMD_LIMIT = 0.25
MAX_ERROR = 10  # metres, of the buffers of the ring
NAMES = ('affected', 'control')


def check(ring):
	"""The options of RING (True, or a dictionary of DEFAULTS' keys) with their defaults, checked before Earth Engine:
	ValueError for an unknown key, a gap below 0, a width of 0 or less, or a variable of match that cannot match."""
	if ring is True or ring == {}:
		return dict(DEFAULTS)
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
	match = out['match']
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
			            'n_pixels': None, 'n_images': a.get('n_images')})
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
