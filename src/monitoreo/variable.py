"""Earth Engine image of a variable described by a dictionary (a 'spec'), of one of three kinds:

catalog     a variable of MonitorEO: index (NDVI, LST, ...), sensor (Sentinel-2, Landsat, Modis) and, optionally,
            collection (when the catalog has several for that variable and sensor) or ref (ID of the entry).
collection  any other image collection of Earth Engine: collection and band (e.g. IDAHO_EPSCOR/TERRACLIMATE, pr),
            with optional scale and offset of the band and unit (of its values, in UDUNITS: 'mm', 'degC').
image       a fixed image (or a collection of tiles, mosaicked): image and band (e.g. COPERNICUS/DEM/GLO30_2024_1,
            DEM), with optional scale, offset, unit and terrain ('slope' or 'aspect' of the band, in degrees: its unit
            is then degree). Like the fixed layers of the catalog, it has no dates: maps and their statistics, no time
            series, trends or comparisons. With categorical: true, its values are class codes (a land cover map:
            ESA/WorldCover/v200, Map): never interpolated nor averaged, the majority class (mode) on bigger pixels,
            without scale, offset, unit, terrain or band_reducer (see CATEGORICAL_TEXT).

The band of a collection or an image is one ('pr') or several (a list, ['aet', 'def'], or a text with commas,
'aet, def') with band_reducer, 'sum' or 'mean' (see BAND_REDUCERS): each band times scale plus offset, then, on each
pixel where every band has data, their sum (e.g. 12 monthly bands into the annual total) or their mean (e.g. the
depth bands of a soil), on the pixels of the first band. The unit is that of every band, so of their sum or mean: a
sum of bands is not turned from a rate into a total (12 monthly bands in mm give mm; the temporal metric 'sum' still
turns 'mm month-1' into 'mm', see catalog.unit_of). No terrain with several bands.

The data of Earth Engine outside the catalog (any ID of the Earth Engine data catalog, of the GEE Community Catalog or
of a project the account can read: see monitoreo.assets) keep their own mask: the pixel filters of MonitorEO (quality)
are for the variables of the catalog.

The variables of the catalog and of other collections are aggregated in time with metric, temporal and
interannual over period and season (see composite). Other keys:
  above              a collection only: each image is 1 where its value (after scale and offset, and the bands
                     combined) is this number or more, in the unit of the band, and 0 below it, keeping its mask; so the
                     temporal metric sum counts the images at or above it (e.g. the days with 1 mm of rain or more of a
                     daily collection, ECMWF/ERA5_LAND/DAILY_AGGR, total_precipitation_sum, scale 1000, unit mm, above
                     1) and mean is their fraction; the result has the unit 1 (see ABOVE_TEXT)
  quality            pixel filters (clouds, water, snow, aerosols) and scene filter of the catalog variables
                     (see sensors.QUALITY; by default all the pixel filters of MonitorEO) and, with topographic: true,
                     the topographic correction SCS+C of the surface reflectance of Landsat (see
                     sensors.TOPOGRAPHIC; off by default); with snow_ndsi: a number (e.g. 0.4) and the snow filter
                     on, Sentinel-2 and Landsat also lose the pixels of each image whose NDSI (green, SWIR1) is that
                     number or more (see sensors.OPTIONS; off by default); harmonize: the surface reflectance of
                     Landsat 5 and 7 as that of Landsat 8 and 9 (see sensors.HARMONIZE), on by
                     default for the variables that can have it (see sensors.no_harmonize), false: off; with
                     landsat7: true, the images of Landsat 7 after 2003-05-31 too, with the gaps of its scan line
                     corrector, or 'fill', only those of the steps that Landsat 5, 8 and 9 see on less than 80 % of the
                     region or on few of their days (see filled; for the LST, until 2019), or 'gap', only those of 2011-11-18 to 2013-03-17, between Landsat 5 and 8 (see
                     sensors.LANDSAT7; off by default)
  resample           'auto' (bilinear when the output pixels are smaller than those of the data), 'nearest',
                     'bilinear' or 'bicubic'; a categorical layer (ECOREGION, BIOME: class codes), only 'auto' or
                     'nearest' (rasterized at the output pixel)
  aggregate          fixed images on pixels more than twice as big as theirs: 'auto' or 'mean' (mean of the
                     pixels of the data inside each output pixel) or 'none' (Earth Engine pyramids); a categorical
                     layer, 'auto' or 'mode' (the majority class of its pixels) or 'none' (see monitoreo.categorical)
  exclude_landcover  classes of ESA WorldCover 2021 (10 m) set to NoData, e.g. [40, 50, 80]: crops, built-up, water
  where              the pixels of the study area to keep: a list of conditions, all of them true, each a variable of
                     the catalog aggregated over the period and season of the spec (none for the fixed layers) with
                     min and/or max, e.g. [{"variable": "ELEVATION", "sensor": "Copernicus", "min": 1500},
                     {"variable": "PRECIP", "sensor": "TerraClimate", "metric": "sum", "temporal": "annual",
                     "max": 600}]; also metric, temporal, interannual, season and quality (see where_specs). A
                     condition can also leave out some land covers, or keep only some, after a land cover map of a year (see
                     monitoreo.landcover), e.g. {"landcover": "CORINE", "year": 2018, "exclude": ["water", "built"]},
                     and a condition on a categorical layer keeps some of its classes (classes) or leaves them out
                     (exclude), e.g. {"variable": "BIOME", "sensor": "RESOLVE", "classes": [12]} (see
                     monitoreo.categorical)
"""

import datetime as dt
import json
import math
import numbers
import re
import warnings

import ee

from . import catalog, categorical, composite, coverage, landcover, sensors

WORLDCOVER = 'ESA/WorldCover/v200'
SENSOR_ABBR = {'Sentinel-2': 'S2', 'Landsat': 'L', 'Modis': 'MODIS'}
KEYS = {'name', 'index', 'sensor', 'collection', 'ref', 'image', 'band', 'band_reducer', 'scale', 'offset', 'unit',
        'terrain', 'metric', 'metrics', 'temporal', 'interannual', 'period', 'season', 'quality', 'resample',
        'aggregate', 'exclude_landcover', 'where', 'categorical', 'above'}
DEFAULTS = {'temporal': 'period', 'interannual': 'mean', 'resample': 'auto', 'aggregate': 'auto', 'quality': {},
            'season': None, 'exclude_landcover': None, 'where': None}
WHERE_KEYS = {'variable', 'sensor', 'collection', 'ref', 'metric', 'temporal', 'interannual', 'season', 'quality',
              'period',
              'min', 'max', 'classes', 'exclude'}  # of a condition of where (classes, exclude: of a categorical layer)

# what the files and the results say of the topographic correction (see sensors.TOPOGRAPHIC)
TOPOGRAPHIC_TEXT = (f"SCS+C (Soenen et al. 2005) of the surface reflectance, with the slope and aspect of the SRTM "
                    f"({sensors.TOPOGRAPHIC['dem']}) and the sun of each scene, on slopes of at least "
                    f"{sensors.TOPOGRAPHIC['min_slope']} degrees lit by the sun; C of each band and scene fitted in the "
                    f"study area and {sensors.TOPOGRAPHIC['surroundings'] // 1000} km around it")
HARMONIZE_TEXT = ('the surface reflectance of Landsat 5 (TM) and 7 (ETM+) transformed to that of Landsat 8 and 9 '
                  f'(OLI) with the functions that MonitorEO fitted on Collection 2 Level-2 ({sensors.HARMONIZE_FIT}): '
                  + '; '.join(f'{sensor}: OLI = ' + ', '.join(f'{a:.4f} + {b:.4f} x {k}' for k, (b, a) in table.items())
                              for sensor, table in sensors.HARMONIZE.items()))
LANDSAT7_TEXT = (f"the images of Landsat 7 after the failure of its scan line corrector "
                 f"({sensors.LANDSAT7['slc_failure']}) too, with stripes without data (about 22 % of each scene)")
LANDSAT7_GAP_TEXT = (f"the images of Landsat 7 of {sensors.LANDSAT7['gap'][0]} to {sensors.LANDSAT7['gap'][1]}, between "
                     f"Landsat 5 and Landsat 8, too, after the failure of its scan line corrector "
                     f"({sensors.LANDSAT7['slc_failure']}), with stripes without data (about 22 % of each scene)")


def landsat7_text(quality, entry=None):
	"""What quality landsat7 of QUALITY adds (LANDSAT7_TEXT or LANDSAT7_GAP_TEXT) to the variable ENTRY, or None."""
	mode = sensors.landsat7_mode(quality)
	if mode == 'fill':
		steps = quality.get(sensors.LANDSAT7_STEPS)
		which = 'in the steps' if steps is None else 'in no step, as there is none' if not steps else 'in ' + ', '.join(
			f'{a} to {(dt.date.fromisoformat(b) - dt.timedelta(days=1)).isoformat()}'
			for a, b in sensors.filled_spans(steps, sensors.LANDSAT7['slc_failure'])) + ', the steps'
		if (entry or {}).get('index') == 'LST':  # coverage.fillable
			which = which.replace('step', f'step until {sensors.LANDSAT7_LST}', 1) if steps == [] else which
			end = f'; for the LST, none after {sensors.LANDSAT7_LST}, as Landsat 7 passes earlier since then'
		else:
			end = ''
		return (f'{LANDSAT7_TEXT}, only {which} that Landsat 5, 8 and 9 see on less than {sensors.LANDSAT7_FILL:.0%} of the '
		        f'region or on few of their days{end}')
	return LANDSAT7_GAP_TEXT if mode == 'gap' else LANDSAT7_TEXT if mode else None


# what an image of class codes given by its ID (categorical: true) is, in the errors and the files
CATEGORICAL_TEXT = ('class codes (categorical: true): nearest neighbour, never interpolated, and on pixels more than '
                    'twice as big as its own the majority class (mode) of its pixels; no scale, offset, unit, terrain '
                    'nor band_reducer')
CATEGORICAL_RESAMPLE = ('auto', 'nearest')
# what an image of a collection with above is, in the files (see the docstring)
ABOVE_TEXT = ('each image 1 where its value is {above} {unit}or more, 0 below (its mask kept): the metric sum counts '
              'those images (the days of a daily collection), mean is their fraction')
CATEGORICAL_AGGREGATE = ('auto', 'mode', 'none')
TERRAIN = ('slope', 'aspect')  # of the band of an image (ee.Terrain), in degrees whatever the unit of the band
# how several bands of the data of Earth Engine by their ID are combined on each pixel (band_reducer): their sum or
# their mean (ee.Reducer.sum and mean over the bands)
BAND_REDUCERS = ('sum', 'mean')
TERRAIN_BANDS = ('terrain is the slope or the aspect of one band (an elevation): give one band, without '
                 'band_reducer')
# Units given in other words, in UDUNITS: those of the STAC records (monitoreo.assets.UNITS: 'C', 'W/m^2', 'mm/d') too
UNIT_WORDS = {'°C': 'degC', '°F': 'degF', '°': 'degree', 'deg C': 'degC', 'deg F': 'degF'}
DIMENSIONLESS = ('unitless', 'dimensionless', 'fraction', 'index')  # in any case: '1'

_native = {}
_types = {}


def kind(spec):
	if spec.get('index'):
		return 'catalog'
	if spec.get('image'):
		return 'image'
	if spec.get('collection'):
		return 'collection'
	raise ValueError(f'variable {spec.get("name", spec)}: give index (and sensor), collection and band, or image')


def _metric_label(spec):
	m = str(spec['metric']).lower()
	if spec['temporal'] == 'period':
		return m
	return f"{spec['temporal']}-{m}_{str(spec['interannual']).lower()}"


def bands_of(spec):
	"""The bands of the data of Earth Engine of SPEC: its band, one ('pr'), a list (['aet', 'def']) or a text with
	commas ('aet, def'), as a list of names without blanks ([] if none)."""
	band = spec.get('band')
	if band is None:
		return []
	items = band if isinstance(band, (list, tuple)) else str(band).split(',')
	return [str(b).strip() for b in items if str(b).strip()]


def _reducer(spec):
	return str(spec.get('band_reducer') or '').strip().lower()


def band_text(spec):
	"""The bands of SPEC in titles: the band ('pr'), or the reducer of several ('sum of aet, def')."""
	bands = bands_of(spec)
	if len(bands) < 2:
		return bands[0] if bands else ''
	return f"{_reducer(spec) or '?'} of {', '.join(bands)}"


def band_words(spec):
	"""The bands of SPEC in sentences: 'band pr', or 'the sum of the bands aet and def'."""
	bands = bands_of(spec)
	if len(bands) < 2:
		return f"band {bands[0] if bands else '?'}"
	return f"the {_reducer(spec) or '?'} of the bands {', '.join(bands[:-1])} and {bands[-1]}"


def band_stem(spec):
	"""The bands of SPEC in file names: the band ('pr'), the reducer and the bands ('sum_aet_def') or, for more than 3,
	the reducer, how many and the first and the last ('sum12_jan-dec')."""
	bands = bands_of(spec)
	if len(bands) < 2:
		return bands[0] if bands else ''
	if len(bands) > 3:
		return f"{_reducer(spec)}{len(bands)}_{bands[0]}-{bands[-1]}"
	return '_'.join([_reducer(spec)] + bands)


def data_name(spec):
	"""The name of the data of Earth Engine of SPEC (kind 'collection' or 'image') in titles and records: its ID, its
	band (or the reducer of its bands, see band_text) and its terrain ('COPERNICUS/DEM/GLO30_2024_1 DEM slope',
	'IDAHO_EPSCOR/TERRACLIMATE sum of aet, def'), so that the slope of a DEM is not named as its elevation."""
	k = kind(spec)
	return ' '.join(str(x) for x in (_asset_id(spec.get(k)), band_text(spec), spec.get('terrain')) if x)


def _default_name(spec):
	k = kind(spec)
	if k == 'catalog':
		base = f"{spec['index']}_{SENSOR_ABBR.get(spec.get('sensor'), spec.get('sensor') or '')}".rstrip('_')
	else:
		base = f"{spec.get(k).split('/')[-1]}_{band_stem(spec)}".rstrip('_')
		if spec.get('terrain'):
			base += '_' + spec['terrain']
	return base


def check_bands(spec, asset):
	"""Check the bands of the data of Earth Engine ASSET of SPEC (kind 'collection' or 'image') and keep them as the
	specs do (SPEC is changed): one band as given (a text), several as a list with band_reducer ('sum' or 'mean'),
	required with two or more and refused with one, and never with terrain. ValueError, before Earth Engine, in the
	words of every tool (those of customEntry in gee/core.js too), in this order."""
	bands = bands_of(spec)
	if not bands:
		raise ValueError(f"variable {spec.get('name') or asset}: give the band of {asset} (one, or several with "
		                 'band_reducer; describe_asset lists them)')
	reducer = _reducer(spec)
	if reducer and reducer not in BAND_REDUCERS:
		raise ValueError(f"unknown band_reducer {spec['band_reducer']}: use {', '.join(BAND_REDUCERS)}")
	for i, b in enumerate(bands):
		if b in bands[:i]:
			raise ValueError(f'band {b} is given twice: give each band once')
	if len(bands) > 1 and spec.get('terrain'):  # the slope of a sum of bands is not that of an elevation
		raise ValueError(TERRAIN_BANDS)
	if len(bands) > 1 and not reducer:
		raise ValueError(f"{asset}: give band_reducer, 'sum' or 'mean', to combine its {len(bands)} bands "
		                 f"({', '.join(bands)}) into one value on each pixel")
	if len(bands) == 1 and reducer:
		raise ValueError('band_reducer combines several bands: give two or more in band (a list, or a text with '
		                 'commas)')
	spec.pop('band_reducer', None)  # not in the specs of one band: their records (recipe.spec_key) stay the same
	if len(bands) > 1:
		spec.update(band=bands, band_reducer=reducer)
	elif spec['band'] != bands[0]:  # a list of one, 'pr,' or ' pr ': its band, a text (as customEntry of the app)
		spec['band'] = bands[0]
	return spec


def specs(var, defaults=None, two_periods=False):
	"""Specs of a variable of a recipe: one per metric of 'metric' (a metric or a list of them), with the keys
	missing in VAR taken from DEFAULTS and DEFAULTS of this module, and 'name' (a name for files: letters,
	digits, '-' and '_'). The variables of the catalog that compare two periods (RBR) only with TWO_PERIODS (the
	periods of burn_severity)."""
	unknown = set(var) - KEYS
	if unknown:
		raise ValueError(f"variable {var.get('name', var)}: unknown keys {', '.join(sorted(unknown))}")
	base = {**DEFAULTS, **{k: v for k, v in (defaults or {}).items() if k in KEYS}, **var}
	# all the quality options, so that the record of a file changes when a default changes
	# (that of water off for a variable of the catalog that measures water: sensors.defaults)
	usual = sensors.defaults(entry_of(base)) if base.get('index') else sensors.QUALITY
	base['quality'] = {**usual, **((defaults or {}).get('quality') or {}), **(var.get('quality') or {})}
	unknown = set(base['quality']) - set(sensors.QUALITY) - set(sensors.OPTIONS)
	if unknown:
		raise ValueError(f"unknown quality options {', '.join(sorted(unknown))}: use "
		                 f"{', '.join(list(sensors.QUALITY) + list(sensors.OPTIONS))}")
	ndsi = sensors.snow_ndsi(base['quality'])  # a number, or None: off
	# the options on by default (harmonize): on for the variables that can have them unless given (false: off)
	unasked = [o for o, v in sensors.OPTIONS.items() if v is True and o not in base['quality']]
	for o in sensors.OPTIONS:  # off: not in the spec, so that the records of the files made before it stay the same
		v = base['quality'].get(o)
		if o == 'snow_ndsi':
			if ndsi is None:
				base['quality'].pop(o, None)
			else:
				base['quality'][o] = ndsi
			continue
		if o == 'view_zenith':  # a number of degrees, 'off' or None: kept as given until the entry is known (below)
			zenith = sensors.view_zenith(base['quality'])
			base['quality'].pop(o, None)
			continue
		if o == 'landsat7':  # true (as before: True in the spec), 'gap' (only its images of the gap of 2011-2013) or 'fill'
			mode = sensors.landsat7_mode({o: v})
			if mode is None:
				base['quality'].pop(o, None)
			else:
				base['quality'][o] = True if mode == 'all' else mode
			continue
		if v in (None, False, 0, '') or str(v).strip().lower() in ('false', 'no', 'off', '0'):
			base['quality'].pop(o, None)
		elif v is True or str(v).strip().lower() in ('true', 'yes', 'on', '1'):
			base['quality'][o] = True
		else:
			raise ValueError(f'quality {o}: give true or false, not {v!r}')
	k = kind(base)
	e = entry_of(base) if k == 'catalog' else {}
	check_categorical(base, k)
	if k == 'catalog' and not sensors.no_view_zenith(e):
		# the daily surface reflectance of MODIS: its largest view zenith angle, the default (40) unless given, false
		# when off (so that the spec says it: without it, the default)
		limit = sensors.view_zenith_of(e, {} if zenith is None else {'view_zenith': False if zenith == 'off' else zenith})
		base['quality']['view_zenith'] = limit if limit is not None else False
	elif zenith not in (None, 'off') and 'view_zenith' in (var.get('quality') or {}):
		raise ValueError(f"quality view_zenith (the largest view zenith angle) is for the daily surface reflectance of MODIS: "
		                 f"{sensors.no_view_zenith(e) if k == 'catalog' else 'not for the data of Earth Engine given by their ID'}")
	if 'harmonize' in unasked and k == 'catalog' and not sensors.no_harmonize(e):
		base['quality']['harmonize'] = True  # Landsat 5 and 7 as Landsat 8 and 9, by default where it applies
	if sensors.topographic(base['quality']):
		if k != 'catalog':
			raise ValueError('the topographic correction (quality topographic) is for the surface reflectance of '
			                 'Landsat of the catalog, not for the data of Earth Engine given by their ID')
		sensors.check_topographic(e, base['quality'])
	own_ndsi = 'snow_ndsi' in (var.get('quality') or {})
	if sensors.snow_ndsi(base['quality']) is not None and not own_ndsi and (
			k != 'catalog' or e.get('sensor') not in sensors.SNOW_NDSI):
		# from the options of the whole recipe (DEFAULTS): only for the variables that can have it, as a default
		base['quality'].pop('snow_ndsi', None)
	if sensors.snow_ndsi(base['quality']) is not None:
		if k != 'catalog':
			raise ValueError('quality snow_ndsi (snow by its NDSI) is for the variables of Sentinel-2 and Landsat of the '
			                 'catalog, not for the data of Earth Engine given by their ID')
		sensors.check_snow_ndsi(e, base['quality'])
	for o, check, applies in (('harmonize', sensors.check_harmonize, lambda: not sensors.no_harmonize(e)),
	                          ('landsat7', sensors.check_landsat7, lambda: e.get('sensor') == 'Landsat')):
		if not base['quality'].get(o):
			continue
		if o not in (var.get('quality') or {}) and (k != 'catalog' or not applies()):
			# from the options of the whole recipe (DEFAULTS): only for the variables that can have it, as a default
			base['quality'].pop(o, None)
			continue
		if k != 'catalog':
			raise ValueError(f'quality {o} is for the variables of Landsat of the catalog, not for the data of Earth '
			                 'Engine given by their ID')
		check(e, base['quality'])
	if base.get('unit') is not None and not str(base['unit']).strip():
		base.pop('unit')  # '' or blank: not given, as in services.make_spec and the app (not dimensionless)
	if k == 'catalog' and base.get('unit') is not None:
		raise ValueError(f"{e['index']} ({e['sensor']}) has its unit in the catalog ({e['unit']}): unit is for the "
		                 'data of Earth Engine outside it (collection or image)')
	if k == 'catalog' and base.get('band_reducer') not in (None, ''):  # a recipe does not go through make_spec
		raise ValueError('band_reducer: only for the data of Earth Engine given by their ID (collection or image, '
		                 f"instead of variable and sensor); {e['index']} is a variable of the catalog")
	if base.get('above') is not None:  # a recipe does not go through services.make_spec
		if k != 'collection' or base.get('categorical'):
			raise ValueError('above is for a collection of Earth Engine given by its ID (images with dates), not for '
			                 'an image or a variable of the catalog')
		if isinstance(base['above'], bool) or not isinstance(base['above'], numbers.Real) or not math.isfinite(
				base['above']):
			raise ValueError(f"above: give a number (in the unit of the band), not {base['above']!r}")
		base['above'] = float(base['above'])  # 1 and 1.0 (or a number of numpy) are the same file
	if k != 'catalog':
		base[k] = _asset_id(base[k])
		check_bands(base, base[k])
		if base.get('terrain') and k != 'image':  # a recipe does not go through services.make_spec
			raise ValueError('terrain is for an image (image=, e.g. a DEM), not for a collection')
		if base.get('terrain') and base['terrain'] not in TERRAIN:  # now, not when Earth Engine computes it
			raise ValueError(f"unknown terrain {base['terrain']}: use {', '.join(TERRAIN)}")
		base['unit'] = None if base.get('categorical') else given_unit(base.get('unit'), base[k], base.get('terrain'))
		if not base['unit']:
			base.pop('unit')
	if e.get('two_periods') and not two_periods:
		raise ValueError(f"{e['index']} ({e['sensor']}) compares a period before and a period after a fire: compute "
		                 f"it with burn_severity and index '{e['index']}'")
	if categorical.is_categorical(e):  # class codes: never interpolated nor averaged
		categorical.check_options(e, base.get('resample'), base.get('aggregate'))
	if k == 'image' or e.get('static'):  # a fixed image (elevation, slope): no metric, period or season
		metrics = [None]
	else:
		metrics = base.pop('metrics', None) or base.get('metric')
		if metrics is None:
			raise ValueError(f"variable {base.get('name') or _default_name(base)}: give metric (e.g. median or [p5, p95])")
		metrics = metrics if isinstance(metrics, list) else [metrics]
		for m in metrics + ([base['interannual']] if base['temporal'] != 'period' else []):
			composite.check_metric(m)
		only = e.get('metric')  # the only metric of a variable (the SCF, a frequency, is the mean of its images); count,
		# the valid observations of its images, is for every variable (image_count)
		if only and any(str(m).strip().lower() not in (only, 'count') for m in metrics):
			why = e.get('notes', {}).get('metric')
			raise ValueError(f"{e['index']} ({e['sensor']}) only takes the metric '{only}'{f': {why}' if why else ''}. "
			                 f"Use metric '{only}' (the metric between years, interannual, can be any)")
		for special, what_is in composite.ONLY.items():  # see composite.days and composite.melt
			if only != special and any(str(m).strip().lower() == special for m in metrics):
				what = f"{e['index']} ({e['sensor']})" if e else (base.get('name') or _default_name(base))
				raise ValueError(f"the metric '{special}' is {what_is}: {what} does not take it")
		if base['temporal'] != 'period' and composite.is_only(base['interannual']):
			raise ValueError(f"the metric '{str(base['interannual']).strip().lower()}' is not a metric between the "
			                 f"years (interannual): use mean, median, min, max...")
		if base['temporal'] not in composite.TEMPORAL:
			raise ValueError(f"unknown temporal {base['temporal']}: use {', '.join(composite.TEMPORAL)}")
		if any(composite.is_melt(m) for m in metrics):  # one per season of each year (see composite.melt)
			composite.check_step(composite.MELT, base['temporal'])
			base['season'] = base['season'] or list(composite.MELT_SEASON)
		composite.check_step(None, base['temporal'], e if k == 'catalog' else None)  # one image per year (GPP, NPP)
		if not base.get('period'):
			raise ValueError(f'variable {base.get("name") or _default_name(base)}: give period [first day, last day]')
		composite.windows(base['period'], base['season'])
		# a period without images of the data is an error; one with days without them, a warning (in the answer)
		coverage.check(dict(base, metrics=metrics), e if k == 'catalog' else None)  # all of them (see sensors_warning)
	if base.get('where'):
		where_specs(base)  # check its conditions now, without Earth Engine
		landcover_conditions(base)
		class_conditions(base)
	out = []
	for m in metrics:
		s = dict(base, metric=m)
		s.pop('metrics', None)
		name = var.get('name') or _default_name(s)
		if m is not None and (len(metrics) > 1 or not var.get('name')):
			name = f'{name}_{_metric_label(s)}'
		s['name'] = re.sub(r'[^A-Za-z0-9_-]', '_', str(name))
		out.append(s)
	return out


def truthy(v, name='categorical'):
	"""Whether V (a flag of a recipe, a tool or the command line) is on: True, 'true', 'yes', 'on', 1."""
	if v in (None, False, 0, ''):
		return False
	if v is True or str(v).strip().lower() in ('true', 'yes', 'on', '1'):
		return True
	if str(v).strip().lower() in ('false', 'no', 'off', '0'):
		return False
	raise ValueError(f'{name}: give true or false, not {v!r}')


def check_categorical(spec, k=None):
	"""Check categorical of SPEC (in place): only for an image given by its ID (kind 'image') of one band, without
	scale, offset, unit, terrain nor band_reducer, and only resample auto or nearest and aggregate auto, mode or none.
	Off, the key is left out, so that the records of the files made before it stay the same."""
	if not truthy(spec.get('categorical')):
		spec.pop('categorical', None)
		return
	spec['categorical'] = True
	k = k or kind(spec)
	if k == 'catalog':
		e = entry_of(spec)
		raise ValueError(f"categorical is for an image of class codes given by its ID (image=); {e['index']} is a "
		                 'variable of the catalog, which knows its categorical layers (ECOREGION, BIOME)')
	if k != 'image':
		raise ValueError('categorical is for a fixed image of class codes (image=, e.g. ESA/WorldCover/v200), not for '
		                 'a collection of images with dates: give the image of one date')
	bands = bands_of(spec)
	extra = [x for x, v in (('band_reducer', spec.get('band_reducer')), ('scale', spec.get('scale')),
	                        ('offset', spec.get('offset')), ('unit', spec.get('unit')),
	                        ('terrain', spec.get('terrain'))) if v not in (None, '')]
	if len(bands) > 1:
		extra.insert(0, 'several bands')
	if extra:
		raise ValueError(f"{', '.join(extra)}: not for {CATEGORICAL_TEXT.split(' (')[0]}; categorical takes one band, "
		                 'as stored')
	r, a = str(spec.get('resample') or 'auto').lower(), str(spec.get('aggregate') or 'auto').lower()
	if r not in CATEGORICAL_RESAMPLE:
		raise ValueError(f"resample {r}: class codes are never interpolated (categorical); use "
		                 f"{' or '.join(CATEGORICAL_RESAMPLE)}")
	if a not in CATEGORICAL_AGGREGATE:
		raise ValueError(f"aggregate {a}: class codes are never averaged (categorical); use "
		                 f"{', '.join(CATEGORICAL_AGGREGATE)} (the majority class)")


def has_classes(spec):
	"""Whether the values of SPEC are class codes: a categorical layer of the catalog (is_categorical) or an image
	given by its ID with categorical: true. Their statistic is the majority class, and they have no profile."""
	return is_categorical(spec) or (kind(spec) == 'image' and bool(spec.get('categorical')))


def pin_where(where, start, end):
	"""The conditions WHERE (see where_specs) with the period START to END for those that have no period of their own:
	the same pixels for a result of another period (the other period of a comparison, a map of a step of a series).
	Those of the fixed layers do not use it."""
	if not where or not start:
		return where
	conditions = [where] if isinstance(where, dict) else where
	from .control import is_strata
	return [dict(c, period=c.get('period') or [str(start), str(end or dt.date.today().isoformat())])
	        if isinstance(c, dict) and not landcover.is_landcover(c) and not is_strata(c) else c
	        for c in conditions]  # a map has its year; the strata of a control ring are fixed layers


def _condition_label(entry):
	"""How the warnings and the errors of a condition of where on ENTRY begin."""
	return f"where, the condition on {entry['index']} ({entry['sensor']}): "


def where_specs(spec):
	"""[(spec of its variable, min, max)] of each condition of SPEC['where']: the variable of the catalog aggregated
	over the period and season of SPEC (or over the period of the condition, [start, end], if it has one), with the
	metric, temporal, interannual and quality of the condition (by default the mean, or the only metric of the
	variable, of the whole period). The fixed layers (elevation, slope, TWI, WorldClim) have no period, so they can
	filter any result; a variable with dates needs a period, of the result or of the condition. The land cover
	conditions (see landcover_conditions) are not variables, and those on a categorical layer (classes or exclude: see
	class_conditions) are not values between min and max: they are left out here (those, checked)."""
	from .control import is_strata
	out = []
	for c in _conditions(spec):
		if landcover.is_landcover(c) or is_strata(c) or is_zone(c):  # the strata of a control ring: strata_conditions
			continue
		if not isinstance(c, dict) or not c.get('variable'):
			raise ValueError('each condition of where is a dictionary with variable (and sensor), and min and/or max (or, '
			                 'for a categorical layer, classes or exclude), or with landcover, year and exclude (the land '
			                 'covers to leave out) or classes (those to keep)')
		unknown = set(c) - WHERE_KEYS
		if unknown:
			raise ValueError(f"a condition of where has unknown keys {', '.join(sorted(unknown))}: use "
			                 f"{', '.join(sorted(WHERE_KEYS))}")
		e = catalog.find(c['variable'], c.get('sensor'), c.get('collection'), c.get('ref'))
		if categorical.is_categorical(e) or c.get('classes') is not None or c.get('exclude') is not None:
			categorical.condition(c, e)  # checked (an error on a variable with values): see class_conditions
			continue
		if c.get('min') is None and c.get('max') is None:
			raise ValueError(f"the condition on {c['variable']} of where needs min, max or both")
		var = {'index': e['index'], 'sensor': e['sensor'], 'collection': c.get('collection'), 'ref': c.get('ref'),
		       'quality': c.get('quality') or {}, 'temporal': c.get('temporal') or 'period',
		       'interannual': c.get('interannual') or 'mean', 'season': c.get('season', spec.get('season'))}
		if not e.get('static'):
			period = c.get('period') or spec.get('period')
			if not period:
				raise ValueError(f"the condition on {e['index']} ({e['sensor']}) needs a period: this result has none "
				                 '(a fixed layer without dates), so give the condition its own, "period": [start, end], '
				                 'or filter by other fixed layers '
				                 '(ELEVATION, SLOPE, TWI, the BIO variables of WorldClim)')
			if not isinstance(period, (list, tuple)) or len(period) != 2:
				raise ValueError(f'the period of the condition on {e["index"]} is [start, end]')
			var.update(period=[str(d) for d in period], metric=c.get('metric') or e.get('metric') or 'mean')
		label = _condition_label(e)
		try:
			with coverage.labelled(label):  # its warnings, named as its errors: they are not about the result
				cs = specs({k: v for k, v in var.items() if v is not None})[0]
				coverage.filters_warning(e, cs.get('quality'), condition=True)  # e.g. the snow filter of the NDSI
		except ValueError as err:  # e.g. a period without images of the variable of the condition
			raise ValueError(f'{label}{err}') from None
		out.append((cs, c.get('min'), c.get('max')))
	return out


def _conditions(spec):
	conditions = spec.get('where') or []
	return [conditions] if isinstance(conditions, dict) else conditions


def landcover_conditions(spec):
	"""The land cover conditions of SPEC['where'] (see monitoreo.landcover), checked (ValueError if one is wrong)."""
	out = [c for c in _conditions(spec) if landcover.is_landcover(c)]
	for c in out:
		landcover.check(c)
	return out


def class_conditions(spec):
	"""[(entry, codes, keep)] of the conditions of SPEC['where'] on a categorical layer (see
	monitoreo.categorical.condition: keep True, only the pixels of those classes; False, without them), checked
	(ValueError if one is wrong)."""
	out = []
	for c in _conditions(spec):
		if landcover.is_landcover(c) or not isinstance(c, dict) or not c.get('variable'):
			continue
		e = catalog.find(c['variable'], c.get('sensor'), c.get('collection'), c.get('ref'))
		if categorical.is_categorical(e):
			out.append(categorical.condition(c, e))
	return out


def is_zone(condition):
	"""Whether CONDITION of where is a zone of trend_table (services._zone_mask): {'zone_mask': a function of the region
	and the pixel (m) that gives its image, 1 in the zone}. Only inside a computation, never in a call or a file."""
	return isinstance(condition, dict) and callable(condition.get('zone_mask'))


def strata_conditions(spec):
	"""The conditions of SPEC['where'] of the strata of a control ring (monitoreo.control.strata_mask), checked."""
	from .control import is_strata
	out = [c for c in _conditions(spec) if is_strata(c)]
	for c in out:
		st = c.get('strata')
		if not isinstance(st, dict) or not {'elevation_from', 'elevation_step', 'control'} <= set(st) or \
				not c.get('affected'):
			raise ValueError('a condition of the strata of a control ring has strata (elevation_from, elevation_step, '
			                 'aspect_classes, control, seed) and affected (the affected area): give the where that '
			                 'control_ring answers, as it is')
	return out


def mask(spec, region, res):
	"""The image (1) of the pixels of SPEC that pass its conditions (where) and are not of the land covers it
	excludes (exclude_landcover, and the land cover conditions of where), masked elsewhere; None without conditions. A
	pixel where a condition has no data is left out; the conditions on a categorical layer keep the pixels where the
	classes kept cover half of them or more (see monitoreo.categorical.keep)."""
	masks = [landcover.keep(c, region, res) for c in landcover_conditions(spec)]
	masks += [categorical.keep(e, codes, kept, res) for e, codes, kept in class_conditions(spec)]
	strata = strata_conditions(spec)
	if strata:
		from . import areas, control
		for c in strata:
			masks.append(control.strata_mask(c, lambda name: image(specs({'index': name, 'sensor': 'Copernicus'})[0],
			                                                       region, res), areas.region))
	masks += [c['zone_mask'](region, res) for c in _conditions(spec) if is_zone(c)]
	for cs, lo, hi in where_specs(spec):
		with coverage.labelled(_condition_label(entry_of(cs))):  # e.g. the steps that Landsat 7 fills
			value = image(cs, region, res)
		m = ee.Image(1).updateMask(value.mask())
		if across_zero(entry_of(cs), lo, hi):  # an angle from min to 360 and from 0 to max (e.g. the north: 315 to 45)
			m = m.And(value.gte(float(lo)).Or(value.lte(float(hi))))
		else:
			if lo is not None:
				m = m.And(value.gte(float(lo)))
			if hi is not None:
				m = m.And(value.lte(float(hi)))
		masks.append(m)
	classes = spec.get('exclude_landcover')
	if classes:
		wc = ee.ImageCollection(WORLDCOVER).first()
		masks.append(wc.remap(list(classes), [0] * len(classes), 1))
	if not masks:
		return None
	out = masks[0]
	for m in masks[1:]:
		out = out.And(m)
	return out.selfMask()


def across_zero(entry, lo, hi):
	"""Whether a condition of where on the variable of ENTRY between LO and HI is a range of angles across 0 (the north):
	a circular variable (ASPECT, field circular of the catalog) with a min greater than its max, e.g. 315 and 45 (the
	slopes that face north), which keeps the values from min to 360 and from 0 to max."""
	return bool(entry and entry.get('circular')) and lo is not None and hi is not None and float(lo) > float(hi)


def entry_of(spec):
	return catalog.find(spec['index'], spec.get('sensor'), spec.get('collection'), spec.get('ref'))


def _asset_id(asset):
	from . import assets
	return assets.normalize(asset)


def _udunits_text(unit, asset):
	"""UNIT of data of Earth Engine outside the catalog, as given (in UDUNITS: 'mm', 'degC', 'kg m-2', '1' if
	dimensionless), with the words of the STAC records translated ('C' and '°C' are degC, 'W/m^2' is W m-2, 'unitless'
	or 'Fraction' is 1: see monitoreo.assets.UNITS); ValueError if it cannot be one, as the code of a variable of the
	catalog ('NDVI': a name, not a unit). Empty: not given (see given_unit)."""
	from . import assets
	text = ' '.join(str(unit).replace('º', '°').split())
	if text.lower() in DIMENSIONLESS:
		return '1'
	text = UNIT_WORDS.get(text) or assets.UNITS.get(text) or text  # 'C' alone is coulomb in UDUNITS: here degC
	if not catalog.UDUNITS_TEXT.fullmatch(text) or text.upper() in _codes():
		raise ValueError(f"the unit of {asset} is written in UDUNITS (the units of the CF conventions), e.g. 'mm', "
		                 f"'degC', 'kg m-2', 'mm day-1' or '1' (dimensionless), not {unit!r}")
	return text


def _codes():
	"""The codes of the variables of the catalog, in capitals (NDVI, LST, ...)."""
	return {str(e['index']).upper() for e in catalog.variables()}


def given_unit(unit, asset, terrain=None):
	"""The unit in UDUNITS of the data of Earth Engine ASSET outside the catalog with UNIT given by the user (see
	_udunits_text), or '' if none was given (None, '' or blank); with TERRAIN (the slope or the aspect of the band of
	an image), 'degree', whatever the unit of the band: ValueError if another one is given. Several bands combined
	(band_reducer) have the unit of every band: their sum is not turned from a rate into a total, as the temporal
	metric 'sum' is (catalog.unit_of)."""
	text = _udunits_text(unit, asset) if unit is not None and str(unit).strip() else ''
	if terrain:
		if text not in ('', 'degree'):
			raise ValueError(f"the {terrain} of {asset} is in degrees: give no unit, or 'degree' (not {unit!r}, the "
			                 'unit of its band)')
		return 'degree'
	return text


def is_categorical(spec):
	"""Whether SPEC is a categorical layer of the catalog (ECOREGION, BIOME: its values are class codes, see
	monitoreo.categorical); also a fixed layer (is_static)."""
	return kind(spec) == 'catalog' and categorical.is_categorical(entry_of(spec))


def is_static(spec):
	"""Whether SPEC is a fixed layer without dates: a variable of the catalog without them (elevation, slope) or an
	image of Earth Engine (kind 'image'), with maps and their statistics but no time series, trends or
	comparisons."""
	k = kind(spec)
	return k == 'image' or (k == 'catalog' and bool(entry_of(spec).get('static')))


def check_step(spec, step, metric=None):
	"""Error if STEP is shorter than a year and SPEC (with METRIC, by default its own) has one value per year: the snow
	melt-out day, or a variable of the catalog with one image per year, the GPP and the NPP (composite.check_step)."""
	composite.check_step(metric or spec.get('metric'), step, entry_of(spec) if spec.get('index') else None)


def check_dates(spec, what='time series, trends or comparisons'):
	"""Error if SPEC is a fixed layer without dates, for WHAT needs them."""
	if kind(spec) == 'image':
		raise ValueError(f"{spec['image']} ({band_words(spec)}) is given as a fixed image, without dates "
		                 f"(image=): it has maps, GeoTIFFs and statistics of the region (map_layer, download_image, "
		                 f"region_stats), but no {what}. A collection of images with dates is given as collection=")
	if is_static(spec):
		e = entry_of(spec)
		raise ValueError(f"{e['index']} ({e['sensor']}) is a fixed layer, without dates: it has maps, GeoTIFFs and "
		                 f"statistics of the region (map_layer, download_image, region_stats), but no {what}")


def _static_spec(spec):
	"""The spec of kind 'image' of the fixed layer of the catalog SPEC (its collection, band, terrain, scale and
	offset, and its formula: see sensors.parse_formula; the TWI, from two bands)."""
	e = entry_of(spec)
	if e.get('image_asset'):  # known to be an image (WorldClim, MERIT Hydro): no need to ask Earth Engine
		_types[e['col']] = 'IMAGE'
	return dict(spec, image=e['col'], band=e['band'], terrain=e.get('terrain'), scale=e.get('scale'),
	            offset=e.get('offset'),  # e.g. the temperatures of WorldClim are in tenths of a degree
	            formula=sensors.parse_formula(e))


def _span(spec):
	wins = composite.windows(spec['period'], spec['season'])
	return wins[0][1].isoformat(), wins[-1][2].isoformat()


def check_asset(spec):
	"""Error if the data of Earth Engine of SPEC (kind 'collection' or 'image') cannot be computed as given: an ID that
	this account cannot read, a table or a folder, an image given as a collection, or a collection of images without
	dates (tiles, e.g. a DEM) given as a collection, which the period would leave empty (see monitoreo.assets). The
	words are those of every tool (no argument of Python): the command line and R read them too."""
	from . import assets
	k = kind(spec)
	if k == 'catalog':
		return
	t = assets.asset_type(spec[k])
	_types[spec[k]] = 'IMAGE' if t == 'image' else 'IMAGE_COLLECTION'
	if k == 'collection' and t == 'image':
		raise ValueError(f'{spec[k]} is an image, not a collection of images: give it as an image (a fixed layer, '
		                 'without dates: maps, GeoTIFFs and statistics of the region)')
	if k == 'collection' and not assets.first_date(spec[k]):  # Earth Engine filters out the images without a date
		raise ValueError(f'{spec[k]} is a collection of images without dates (tiles): give it as an image (their '
		                 'mosaic, a fixed layer, without dates)')


def native_scale(spec):
	"""Pixel size (m) of the data of SPEC."""
	k = kind(spec)
	if k == 'catalog':
		return float(entry_of(spec)['m'])
	# every time, not only the first (its answers are cached in monitoreo.assets): the same ID given as an image and
	# then as a collection shares the pixel size, but not what can be computed with it
	check_asset(spec)
	band = spec.get('band')
	key = (spec.get(k), tuple(band) if isinstance(band, (list, tuple)) else band)
	if key not in _native:  # several bands: the pixels of the first (those of the result, see _combine)
		src = ee.Image(spec['image']) if k == 'image' and _is_image(spec['image']) else \
			_with_band(ee.ImageCollection(spec.get(k)), band).first()
		_native[key] = src.select(bands_of(spec)[0]).projection().nominalScale().getInfo()
	return _native[key]


def _with_band(col, band):
	"""The images of the collection COL that have BAND (or all the bands of a list of them): some collections change
	their bands from image to image (Sentinel-1: VV and VH, or HH and HV), and select would fail on those without
	it."""
	for b in band if isinstance(band, (list, tuple)) else [band]:
		col = col.filter(ee.Filter.listContains('system:band_names', b))
	return col


def _projection(img, bands):
	"""The projection of IMG, that of the first of its BANDS if several: projection() of an image whose bands have
	different projections fails."""
	return img.select(bands[0]).projection() if len(bands) > 1 else img.projection()


def _combine(img, reducer, proj):
	"""The bands of IMG combined on each pixel with REDUCER ('sum' or 'mean', see BAND_REDUCERS) into one band, only
	where every band has data (reduce would leave out the bands without data, and a sum would be smaller there), with
	the projection PROJ, that of the first band (reduce does not keep that of the bands)."""
	img = img.updateMask(img.mask().reduce(ee.Reducer.min()))
	return img.reduce(getattr(ee.Reducer, reducer)()).setDefaultProjection(proj)


def _is_image(asset):
	if asset not in _types:
		from . import assets
		_types[asset] = 'IMAGE' if assets.asset_type(asset) == 'image' else 'IMAGE_COLLECTION'
	return _types[asset] == 'IMAGE'


def _resample(spec, res, native):
	# (a categorical layer never comes here: categorical.image rasterizes it at the output pixel, the mode on big ones)
	method = str(spec.get('resample') or 'auto').lower()
	if spec.get('categorical'):  # class codes: never interpolated
		return None
	if method == 'auto':
		return 'bilinear' if res < native else None
	return None if method == 'nearest' else method


def _twi(image_id, elv_band, area_band):
	"""The topographic wetness index (TWI) of the image IMAGE_ID (MERIT Hydro, see sensors.TWI): ln(a / tan β), with a
	the upstream drainage area of AREA_BAND (km²) per metre of contour (at least the area of the pixel, divided by the
	square root of its area: in m) and β the slope of the elevation ELV_BAND (ee.Terrain.slope, in degrees), tan β at
	least sensors.TWI['min_tan_slope'] (the flats). On the grid of the elevation, so that the bilinear interpolation
	and the mean of the bigger pixels (_fixed) are those of the TWI, not of the upstream area. The same calls of Earth
	Engine, in the same order, as twiImage of gee/core.js (tests/test_themes.py compares them)."""
	src = ee.Image(image_id)
	elv = src.select(elv_band)
	px = ee.Image.pixelArea()
	a = src.select(area_band).multiply(sensors.TWI['area_scale']).max(px).divide(px.sqrt())
	tan = ee.Terrain.slope(elv).multiply(math.pi / 180).tan().max(sensors.TWI['min_tan_slope'])
	return a.divide(tan).log().setDefaultProjection(elv.projection())


def _fixed(spec, res):
	"""Image of a spec of kind 'image' (also those of the fixed layers of the catalog, see _static_spec; several bands:
	combined on each pixel, see _combine)."""
	formula, twi_bands = spec.get('formula') or ('static', None)
	if formula == 'twi':  # the topographic wetness index, from two bands: no scale, offset or terrain
		img = _twi(spec['image'], *twi_bands)
		native = native_scale(spec)
	else:
		bands, proj = bands_of(spec), None
		if _is_image(spec['image']):
			img = ee.Image(spec['image']).select(spec['band'])
			if len(bands) > 1:
				proj = _projection(img, bands)
		else:
			col = ee.ImageCollection(spec['image'])
			if kind(spec) != 'catalog':  # data by its ID: only the tiles with the band (those of the catalog all have it)
				col = _with_band(col, spec['band'])
			col = col.select(spec['band'])
			img = col.mosaic()
			proj = _projection(col.first(), bands)
			img = img.setDefaultProjection(proj)
		native = native_scale(spec)
		if not spec.get('categorical'):  # class codes as stored (integers): no scale nor offset
			img = img.multiply(float(spec.get('scale') or 1)).add(float(spec.get('offset') or 0))  # each band, before
		if len(bands) > 1:
			img = _combine(img, spec['band_reducer'], proj)
	method = _resample(spec, res, native)
	if formula == 'twi' and not method and res <= 2 * native and str(spec.get('resample') or 'auto').lower() == 'auto':
		# also on pixels as big as those of MERIT Hydro (the default) or up to twice: interpolated from the TWI of its
		# grid (its default projection), not computed on the output pixels with the slope and the area of their own
		method = 'bilinear'
	if method:
		img = img.resample(method)
	terrain = spec.get('terrain')
	if terrain:
		if terrain not in TERRAIN:
			raise ValueError(f"unknown terrain {terrain}: use {', '.join(TERRAIN)}")
		dem = img
		img = getattr(ee.Terrain, terrain)(dem)
		if terrain == 'aspect':  # flat pixels have no aspect (ee.Terrain gives them 0, the north): no data
			img = img.updateMask(ee.Terrain.slope(dem).gt(0))
	agg = str(spec.get('aggregate') or 'auto').lower()
	if spec.get('categorical'):  # class codes: the majority class of its pixels on bigger ones, as categorical.image
		if agg in ('auto', 'mode') and res > 2 * native:
			img = img.reduceResolution(ee.Reducer.mode(), False, 65535)
		return img.toInt().rename('value')
	if agg in ('auto', 'mean') and res > 2 * native:
		img = _circular_mean(img) if terrain == 'aspect' else img.reduceResolution(ee.Reducer.mean(), True, 65535)
	return img.toFloat().rename('value')


def _circular_mean(img):
	"""The circular mean of the angles IMG (degrees from the north, 0 to 360: the aspect) on bigger pixels: the angle
	of the mean of the sines and cosines of its pixels, from 0 to 360, so that the mean of 350 and 10 is 0 (the north),
	not 180. The same calls of Earth Engine, in the same order, as circularMean of gee/core.js."""
	rad = img.multiply(math.pi / 180)
	sc = ee.Image.cat([rad.sin(), rad.cos()]).reduceResolution(ee.Reducer.mean(), True, 65535)
	# Image.atan2 of Earth Engine: x.atan2(y) is the angle of the vector [x, y], atan2(y, x): here [cos, sin]
	return sc.select(1).atan2(sc.select(0)).multiply(180 / math.pi).add(360).mod(360)


def _from_collection(spec, region, res):
	"""Collection of single band images ('value') of a spec of kind 'collection' (several bands: combined on each pixel
	of each image, see _combine; only the images with all of them)."""
	start, end = _span(spec)
	scale, offset = float(spec.get('scale') or 1), float(spec.get('offset') or 0)
	method = _resample(spec, res, native_scale(spec))
	bands = bands_of(spec)
	above = None if spec.get('above') is None else float(spec['above'])

	def prep(img):
		img = ee.Image(img)
		out = img.select(spec['band']).multiply(scale).add(offset)  # each band, before they are combined
		if len(bands) > 1:
			out = _combine(out, spec['band_reducer'], _projection(img, bands))
		if method:
			out = out.resample(method)
		if above is not None:  # 1 at or above it, 0 below, its mask kept (gte keeps it)
			out = out.gte(above)
		return out.toFloat().rename('value').copyProperties(img, ['system:time_start'])

	if str(spec['collection']) == sensors.AEROSOLS_COL:  # each granule once, as the ARSL of the catalog
		col = sensors.aerosols_collection(region, start, end)
	else:
		col = ee.ImageCollection(spec['collection']).filterBounds(region).filterDate(start, end)
	return _with_band(col, spec['band']).map(prep)


def check_rgb(spec):
	"""Raise ValueError, without Earth Engine, if SPEC has no true colour (see sensors.RGB): other sources than the
	catalog, fixed layers, variables whose images have no red, green and blue bands, and the metrics that do not give
	colours (see composite.check_rgb_metric)."""
	if kind(spec) != 'catalog':
		raise ValueError('only the variables of the catalog of MonitorEO have a true colour (of Sentinel-2, Landsat '
		                 'and the cloud frequency of MODIS)')
	e = entry_of(spec)
	if e.get('static'):
		raise ValueError(f"{e['index']} ({e['sensor']}) is a fixed layer, without dates: it has no images, nor true "
		                 'colour')
	if sensors.rgb_of(e) is None:
		raise sensors._no_rgb(e)
	composite.check_rgb_metric(spec['metric'])
	if spec.get('temporal', 'period') != 'period':
		composite.check_rgb_metric(spec['interannual'])


def collection(spec, region, res, rgb=False):
	"""Collection of single band images ('value') of a spec of kind 'catalog' or 'collection', before the temporal
	aggregation (with RGB, also the bands red, green and blue of their true colour: see sensors.collection)."""
	if rgb:
		check_rgb(spec)
	filled(spec, region)  # quality landsat7 'fill': the steps that take the images of Landsat 7, if not known yet
	if kind(spec) == 'collection':
		col = _from_collection(spec, region, res)
	else:
		check_dates(spec)
		entry = entry_of(spec)
		start, end = _span(spec)
		shared = sum_days(spec)
		if shared:  # the image that begins before the first day and has some of its days in the period
			start = (dt.date.fromisoformat(start) - dt.timedelta(days=shared - 1)).isoformat()
		col = sensors.collection(entry, region, start, end, spec['quality'], _resample(spec, res, float(entry['m'])),
		                         rgb)
		if shared:
			col = composite.per_day(col, *sensors.image_days(entry))
	m = mask(spec, region, res)  # the pixels of the study area to keep, in every image (n_pixels and count too)
	return col if m is None else col.map(lambda i: ee.Image(i).updateMask(m))


_filled = {}  # {what filled asked Earth Engine: its answer}


def filled(spec, region, steps=None, step=None):
	"""With quality landsat7 'fill', the steps of SPEC ([[first day, day after the last]]) that take the images of Landsat 7
	after the failure of its scan line corrector, noted in the quality of SPEC (sensors.LANDSAT7_STEPS, once: its copies
	share it) with their warning; None without it. They are those of STEPS ([(first day, day after the last)], of STEP;
	default those of the aggregation of SPEC, or its years or seasons for a map of the period and a daily series) that Landsat
	5, 8 and 9 see, after the pixel filters and on the pixels of where, on less than sensors.LANDSAT7_FILL of what the best
	step sees (a single step: of the whole) of REGION (an ee.FeatureCollection: of any of its features; or an ee.Geometry), or with images on less than
	that fraction of their days (between Landsat 5 and 8), or with data on few of the days of a year or a season
	(coverage.days_in_part, so none where no step has half of its days), and of which Landsat 7 sees more. It asks Earth Engine for the
	coverage of the steps after 2003 without Landsat 7, and with it only of those that lack some. For the LST, only the steps until
	2019 (coverage.fillable): Landsat 7 passes earlier since then."""
	quality = spec.get('quality') or {}
	if sensors.landsat7_mode(quality) != 'fill' or kind(spec) != 'catalog' or is_static(spec):
		return None
	if sensors.LANDSAT7_STEPS in quality:
		return quality[sensors.LANDSAT7_STEPS]
	from . import timeseries
	entry = entry_of(spec)
	if steps is None or step == 'daily':
		step = spec.get('temporal') if spec.get('temporal') in ('annual', 'monthly', '16-day') else 'annual'
		steps = timeseries.bins(spec, step)
	alone = len(steps) == 1  # nothing to compare it with: the whole region
	asked, steps = steps, coverage.fillable(entry, steps)
	regions = region if isinstance(region, ee.FeatureCollection) else ee.FeatureCollection(
		[ee.Feature(ee.Geometry(region), {'name': 'region'})])
	bare = dict(spec, metric='count', quality={k: v for k, v in quality.items() if k != 'landsat7'})
	key = json.dumps([regions.serialize(), steps, alone, bare], default=str, sort_keys=True)
	if key not in _filled:
		found = {}
		with coverage.collect() as notes, warnings.catch_warnings():  # the call gives the warnings of its own result
			warnings.simplefilter('ignore')

			def seen(s, of):
				"""({first day: [coverage of each feature]}, {first day: images}, {first day: [coverage.days_share of each feature
				or None]}) of the steps OF."""
				rows, _ = timeseries.series(s, regions, step, 'count', 'mean', steps=of, coverage=True, days=spec.get('metric') or 'mean')
				got, images, days, end = {}, {}, {}, dict(of)
				for i, r in enumerate(rows):  # (in the order of the features in every step)
					got.setdefault(r['date'], []).append(r.get('coverage') or 0)
					images[r['date']] = max(images.get(r['date'], 0), r.get('n_images') or 0)
					days.setdefault(r['date'], []).append(coverage.days_share(r['seen'], (r['date'], end[r['date']])) if r.get('seen') else None)
				return got, images, days
			without, images, days = seen(bare, steps) if steps else ({}, {}, {})
			gaps = coverage.thin(dict(bare, metric=spec.get('metric')), steps, images)
			share = sensors.LANDSAT7_FILL
			few = set()  # (first day, feature) with data on few of their days (coverage.days_in_part)
			for k in range(max(map(len, days.values()), default=0)):
				mine = {d: v[k][2] for d, v in days.items() if v[k]}
				few |= {(d, k) for d in coverage.short_spans(mine)[0]}
			lacking = [s for s in steps if s in gaps or min(without.get(s[0]) or [0]) < share or any(d == s[0] for d, _ in few)]
			if lacking:
				more, _, longer = seen(dict(bare, quality=dict(bare['quality'], landsat7=True)), lacking)
				every = list(without.values()) + list(more.values())
				best = [max(c) for c in zip(*every)]  # of each feature
				for s in lacking:
					a, z = without.get(s[0]) or [0] * len(best), more.get(s[0]) or [0] * len(best)
					low = [(x, y) for x, y, b in zip(a, z, best) if y > x + 0.005 and x < share * (1 if alone else b)]
					if low:
						found[s] = min(low)
					elif s in gaps and any(z):
						found[s] = gaps[s]
					else:
						most = [(days[d][k], longer[d][k]) for d, k in few if d == s[0] and longer.get(d) and longer[d][k]]
						most = [(x, y) for x, y in most if y[0] > x[0]]
						if most:
							(n, of, _), (m, _, _) = min(most)
							found[s] = f'{n} to {m} of its {of} days'
			unseen = [w for w in notes.warnings if w.startswith(coverage.DAYS_NOT_SEEN)]  # told below in its words
			notes.warnings = [w for w in notes.warnings if w not in unseen]
		if unseen:
			coverage.days_not_seen_warning(spec, fill=True)  # not kept: the next time it may answer
		else:
			_filled[key] = found
	else:
		found = _filled[key]
	if spec.get('quality') is None:
		return []
	spec['quality'][sensors.LANDSAT7_STEPS] = [list(s) for s in sorted(found)]
	coverage.used(spec, entry)
	coverage.filled_warning(spec, found, step)
	coverage.unfilled_warning(entry, asked)
	return spec['quality'][sensors.LANDSAT7_STEPS]


def satellites(spec, region, steps):
	"""[{satellite: its images}] of each of STEPS ([(feature, first day, day after the last)]) of SPEC over that feature of
	REGION (its property name, an ee.FeatureCollection), before the pixel filters, e.g. [{'Landsat 5': 1}]; None for the data
	that are not of Landsat or Sentinel-2, or if Earth Engine does not answer."""
	entry = entry_of(spec) if kind(spec) == 'catalog' else {}
	prop = {'Landsat': 'SPACECRAFT_ID', 'Sentinel-2': 'SPACECRAFT_NAME'}.get(entry.get('sensor'))
	if not prop or not steps or is_static(spec):
		return None
	first, last = min(a for _, a, _ in steps), max(b for _, _, b in steps)
	out = {}
	named = region.map(lambda f: f.set('name', ee.Algorithms.String(f.get('name'))))  # as the rows of a series
	for name in dict.fromkeys(n for n, _, _ in steps):
		mine = named.filter(ee.Filter.eq('name', name)).geometry()
		col = sensors.raw_collection(entry, mine, first, last, spec['quality'])
		out.update({(name, a, b): col.filterDate(a, b).aggregate_histogram(prop) for n, a, b in steps if n == name})
	try:
		got = ee.List([out[s] for s in steps]).getInfo()
	except ee.EEException:  # the answer is still there without them
		return None
	return [{str(k).replace('LANDSAT_', 'Landsat '): int(v) for k, v in (g or {}).items()} for g in got]


def sum_days(spec):
	"""The days of each image of SPEC when its metric is their sum and each covers several (sensors.image_days: 8, the ET and
	the LE of MODIS), whose collection is then that of composite.per_day; None if not."""
	if str(spec.get('metric')).strip().lower() != 'sum' or kind(spec) != 'catalog':
		return None
	days = sensors.image_days(entry_of(spec))
	return days[0] if days else None


def with_metric(spec, metric):
	"""SPEC with METRIC, on which its collection depends (sum_days)."""
	return spec if spec.get('metric') == metric else dict(spec, metric=metric)


def filtered_sum(spec):
	"""The pixel filters ([names]) that take images out of the sum of SPEC, which is then lower than the total; [] for the
	other metrics and the data without pixel filters."""
	if str(spec.get('metric')).strip().lower() != 'sum' or kind(spec) != 'catalog' or is_static(spec):
		return []
	entry, quality = entry_of(spec), spec.get('quality')
	on = [f for f, v in sensors.filters(entry, quality).items()
	      if v and not (f == 'water' and sensors.permanent_water_of(entry, quality))]
	if sensors.snow_ndsi_of(entry, quality) is not None and 'snow' not in on:
		on.append('snow')
	if sensors.view_zenith_of(entry, quality) is not None:
		on.append('view_zenith')
	scene = (quality or {}).get('scene_clouds')
	if entry['sensor'] in sensors.SCENE_CLOUDS and sensors.fixed_filters(entry) is None and scene is not None and \
			float(scene) < 100:  # whole scenes
		on.append('scene_clouds')
	return on


def unfiltered(spec, region, res):
	"""The collection of SPEC without its pixel filters, to count the images of each pixel (composite.share), or None if they
	take none out of its sum (filtered_sum)."""
	if not filtered_sum(spec):
		return None
	off = dict(spec.get('quality') or {}, **{f: False for f in sensors.FILTERS}, snow_ndsi=None, scene_clouds=None,
	           view_zenith='off')
	if sensors.no_view_zenith(entry_of(spec)):
		off.pop('view_zenith')
	return collection(dict(spec, quality=off, where=None, exclude_landcover=None), region, res)


def step_image(spec, col, start, end, every=None, gaps=False):
	"""Image ('value') of the metric of SPEC of the images of COL (its collection) between START and END (END excluded):
	composite.reduce_span. With EVERY (unfiltered), masked where the pixel filters leave less than coverage.WHOLE_SUM of
	the images of its sum; with GAPS, without any value if the collection has a gap (coverage.least_of_map)."""
	days = sum_days(spec)
	img = composite.reduce_span(col, spec['metric'], start, end, **({'days': days} if days else {}))
	img = composite.whole(img, col, every, start, end, days)
	return composite.enough(img, col, start, end, coverage.least_of_map(spec, start, end), days) if gaps else img


def step_sizes(spec, region, steps):
	"""ee.List of the number of images of SPEC over REGION (ee.Geometry, also that of a feature inside a map of Earth Engine)
	in each of STEPS ([(first day, day after the last)]), as the n_images of a series: with the filters of whole scenes, before
	those of the pixels. In their own collection, that of REGION: the collection of several regions together has the images of
	all of them. From the dates of its images, asked once: a filter of the collection for each step and region took 104 s for 100
	regions and 40 months of Sentinel-2, and the dates 4 s."""
	if not steps:  # e.g. the years of a period that cuts all of them
		return ee.List([])
	days = sum_days(spec)
	first = min(a for a, _ in steps)
	if days:  # images of several days: from those that begin before the step (composite.sharing)
		first = (dt.date.fromisoformat(first) - dt.timedelta(days=days - 1)).isoformat()
	col = collection(dict(spec, resample='nearest', where=None, exclude_landcover=None), region, 1e9).filterDate(
		first, max(b for _, b in steps))

	def times(name):  # (one more, before every step: Earth Engine has no empty arrays)
		return ee.Array(ee.List([NO_TIME]).cat(col.aggregate_array(name)))
	start = times('system:time_start')
	end = times('until') if days else None

	def size(a, b):
		a, b = (ee.Date(d).millis() for d in (a, b))
		inside = end.gt(a) if days else start.gte(a)
		return inside.And(start.lt(b)).reduce(ee.Reducer.sum(), [0]).get([0]).toInt()
	return ee.List([size(a, b) for a, b in steps])


NO_TIME = -1e15  # milliseconds since 1970, long before every image


def step_counts(spec, region, steps):
	"""{first day: the images of SPEC over REGION (ee.Geometry or ee.FeatureCollection, its features together) in each of STEPS
	([(first day, day after the last)])} (step_sizes, a request to Earth Engine)."""
	return dict(zip([a for a, _ in steps], step_sizes(spec, region, steps).getInfo())) if steps else {}


def region_counts(spec, regions, steps):
	"""step_counts of each feature of REGIONS (an ee.FeatureCollection) apart, in their order, in one request."""
	from . import timeseries
	found = timeseries.get_info(regions.map(
		lambda f: ee.Feature(None, {'n': step_sizes(spec, ee.Feature(f).geometry(), steps)})))['features']
	return [dict(zip([a for a, _ in steps], f['properties']['n'])) for f in found]


def image(spec, region, res, rgb=False):
	"""Image ('value') of the variable SPEC over REGION (ee.Geometry) for output pixels of RES metres; with RGB, the
	true colour of its images instead (bands red, green and blue: surface reflectance), on the same pixels and with the
	same metric (see composite)."""
	if rgb:
		check_rgb(spec)
		col = collection(spec, region, res, rgb=True)
		bands = ['value'] + sensors.RGB_BANDS
		return composite.composite(col, spec['metric'], spec['temporal'], spec['interannual'], spec['period'],
		                           spec['season'], bands).select(sensors.RGB_BANDS)
	if kind(spec) == 'image':
		img = _fixed(spec, res)
	elif is_categorical(spec):  # before is_static: polygons (a collection of features) rasterized, never interpolated
		img = categorical.image(entry_of(spec), res, spec.get('aggregate'))
	elif is_static(spec):
		img = _fixed(_static_spec(spec), res)
	else:  # its collection is masked already (see collection)
		more, days = {}, sum_days(spec)
		if days:
			more['days'] = days
		if spec.get('whole') and filtered_sum(spec):  # a comparison: without the years of each pixel with images missing
			more['every'] = unfiltered(spec, region, res)
		if spec.get('whole'):  # nor those with a gap of the collection
			more['least'] = lambda a, b: coverage.least_of_map(spec, a, b)
		coverage.filtered_warning(spec, bool(more.get('every')))
		return composite.composite(collection(spec, region, res), spec['metric'], spec['temporal'],
		                           spec['interannual'], spec['period'], spec['season'], **more)
	m = mask(spec, region, res)
	return img if m is None else img.updateMask(m)


def n_images(spec, region):
	"""Number of images of the period (and season) of SPEC over REGION (None for a fixed image)."""
	if kind(spec) == 'image' or is_static(spec):
		return None
	wins = composite.windows(spec['period'], spec['season'])
	col = collection(dict(spec, resample='nearest', where=None, exclude_landcover=None), region, 1e9)  # no mask
	return col.filter(composite.date_filter(wins)).size().getInfo()


def describe(spec, rgb=False):
	"""What SPEC computes, for the record of the downloaded files: its source and, if given, its period, season and
	temporal metric and aggregation; with RGB, of its true colour (see image)."""
	k = kind(spec)
	d = {'kind': k}
	fixed = k == 'image' or is_static(spec)  # no period, season or temporal metric: they do not apply
	for key in ('period', 'season', 'metric', 'temporal', 'interannual') if not fixed else ():
		if spec.get(key) is not None and not (key == 'interannual' and spec.get('temporal', 'period') == 'period'):
			d[key] = spec[key]
	if k != 'catalog':  # the data of Earth Engine as given, without the pixel filters of MonitorEO
		d.update({'variable': data_name(spec), k: spec[k], 'band': spec.get('band'),
		          'band_reducer': spec.get('band_reducer'), 'scale': spec.get('scale'), 'offset': spec.get('offset'),
		          'terrain': spec.get('terrain'), 'pixel_filters': {}})
		if spec.get('categorical'):
			d.update({'categorical': True, 'classes': CATEGORICAL_TEXT})
		if spec.get('above') is not None:  # 0 or 1 in each image: a number of images, or a fraction (unit 1)
			unit = catalog.unit_of(catalog.custom_unit('1'), d.get('metric'), d.get('interannual'))
			given = catalog.custom_unit(spec.get('unit'))
			d.update({'above': spec['above'], 'indicator': ABOVE_TEXT.format(above=f"{spec['above']:g}",
			                                                                 unit=f'{given} ' if given else ''),
			          'unit': unit, 'udunits': catalog.udunits(unit)})
		elif spec.get('unit') or catalog.is_cv(d.get('metric'), d.get('interannual')):
			unit = catalog.unit_of(catalog.custom_unit(spec.get('unit')), d.get('metric'), d.get('interannual'))
			d.update({'unit': unit, 'udunits': catalog.udunits(unit)})
		d = {key: v for key, v in d.items() if v is not None}
	if k == 'catalog':
		e = entry_of(spec)
		d.update({'monitoreo_ref': e['ref'], 'variable': e['vname_en'], 'collection': e['col'],
		          'formula': e['ft'], 'scale': e.get('scale'), 'offset': e.get('offset'),
		          'unit': catalog.unit_of(e['unit'], d.get('metric'), d.get('interannual')),
		          'udunits': catalog.udunits(catalog.unit_of(e['unit'], d.get('metric'), d.get('interannual'))),
		          'native_resolution': e['m'], 'pixel_filters': sensors.filters(e, spec['quality'])})
		if sensors.topographic(spec['quality']):
			d['topographic_correction'] = TOPOGRAPHIC_TEXT
		if sensors.snow_ndsi_of(e, spec['quality']) is not None:
			d['snow_ndsi'] = sensors.snow_ndsi_of(e, spec['quality'])
		if sensors.view_zenith_of(e, spec['quality']) is not None:  # the daily surface reflectance of MODIS
			d['view_zenith_max'] = sensors.view_zenith_of(e, spec['quality'])
		if sensors.harmonize(spec['quality']) and not sensors.no_harmonize(e):
			d['harmonization'] = HARMONIZE_TEXT
		if sensors.landsat7(spec['quality']) and e.get('sensor') == 'Landsat':
			d['landsat7'] = landsat7_text(spec['quality'], e)
		if sensors.permanent_water_of(e, spec['quality']):
			w = sensors.PERMANENT_WATER
			d['water_filter'] = (f"permanent water of the JRC Global Surface Water ({w['image']}, band {w['band']} >= "
			                     f"{w['min']} %), not the water flagged in each image")
		elif sensors.flagged_water_of(e, spec['quality']):
			d['water_filter'] = (f"the class of land and water of the product, with the water of the JRC Global Surface Water "
			                     f"({sensors.PERMANENT_WATER['image']}): without the deep water, the land and the shores with water in "
			                     f'{sensors.WATER_SEEN} % or more of the observations, and the shallow water in {sensors.WATER_DOUBTFUL} % or more')
		if e['ref'] in catalog.FIXES:
			d['fixed'] = catalog.FIXES[e['ref']]
		if e.get('notes', {}).get('ft'):
			d['note'] = e['notes']['ft']
		if categorical.is_categorical(e):  # class codes, without a unit: the table that says what each one is
			t = categorical.of(e)
			d.update({'categorical': True, 'classes': e['classes'], 'classes_table': t['name'],
			          'property': t['property']})
	if spec.get('where'):
		d['where'] = spec['where']  # the pixels of the study area kept
	if rgb:
		bands, scale, offset = sensors.rgb_of(entry_of(spec))
		d['true_colour'] = {'bands': dict(zip(sensors.RGB_BANDS, bands)), 'scale': scale, 'offset': offset,
		                    'pixels': 'those of the variable', 'unit': 'surface reflectance', 'udunits': '1'}
		d['unit'], d['udunits'] = catalog.RGB_UNIT, '1'
	return d
