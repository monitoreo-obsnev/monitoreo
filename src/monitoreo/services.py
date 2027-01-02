"""The functions of MonitorEO for the tools that use it (QGIS plugin, MCP server, R package, command line).

They take plain values (text, numbers, lists, dictionaries) and return plain values or files, so every tool
computes exactly the same. A variable is given by its name in the catalog of MonitorEO (variable='NDVI',
sensor='Sentinel-2'; see list_variables) or by an Earth Engine source (collection= and band=, or image= and band=;
several bands, band=['aet', 'def'], are combined on each pixel with band_reducer='sum' or 'mean': see make_spec).
A region is a dictionary (see areas.region): {'wdpa_id': 555513}, {'ecoregion_id': 793}, {'biome_id': 12} (a biome of
RESOLVE Ecoregions 2017), {'bbox': [w, s, e, n], 'name': 'Casa de Campo'} (or several, {'boxes': {name: [w, s, e, n]}}), {'point': [lon, lat], 'buffer': 1000}, {'geojson': ...} or {'file':
'area.gpkg'}; with within, only its part inside another region: {'biome_at': [lon, lat], 'within': {'country': 'ESP'}}.

Besides time series, maps and statistics, the variables are downloaded as GeoTIFFs: one map (download_image, or
export_image to Google Drive), the true colour of the same images (rgb_map and download_rgb: the red, green and blue
reflectance of the images of a variable of Sentinel-2 or Landsat, or of the cloud frequency of MODIS, with the same
dates, pixel filters and metric; see has_rgb) or a recipe of several variables on aligned grids over a study area and its ecoregions
(download_variables, see monitoreo.recipe). The seasonal trends (Mann-Kendall, with or without a correction for the
autocorrelation, and Sen: trend_table, trend_map, download_trend) and the comparison of a reference period with another (compare_series, compare_map,
download_comparison) are described in monitoreo.trends. The results of an analysis are published
for anyone in the static web viewer of results with publish_report (see monitoreo.publish).

The categorical layers (ECOREGION and BIOME, sensor RESOLVE: the ecoregions and biomes of RESOLVE Ecoregions 2017; see
monitoreo.categorical) are fixed layers whose values are class codes: their maps have a legend of the classes in the
region ('classes'), their statistic over a region is the majority class (region_stats: 'mode'), area_by_class gives the
area of each class, they give zones by class (region_stats with zones) and conditions of where with classes or exclude,
and list_classes lists their classes (code, name, colour), without Earth Engine.

Call init() first. With a project (init(project) or the variable EE_PROJECT) it computes with the Google account of
`earthengine authenticate` and the quota of that project; with init(shared=True) (the tools of MonitorEO: also without
a project), with the shared account of MonitorEO, whose research EECUs (the compute of Earth Engine of each month: the
same for each user, who is the anonymous ID of each installation) are only for research; who has spent theirs gets no
token until the next month. The shared account is only for the tools of MonitorEO and their users, not for other
applications built on this package (TERMS). When Earth Engine puts the project in restricted mode (it has spent its noncommercial compute quota: computations are slow
and may fail with too many requests), the tools tell it too, with the shared account that the user can compute with
their own Google Cloud project (see quota_warning).

The periods are checked against the dates of the images of the data before computing (see monitoreo.coverage): a period
that ends before the first image, falls in a gap between the collections or begins after today is an error, and one
that begins before the first image (or ends, or even begins, after the last one of data that ended in the copy of the
Earth Engine data catalog) gives a warning, as a Python warning (coverage.DataDatesWarning) and in 'warnings' of the
answer ([texts]); those of a condition of where begin with 'where, the condition on ...'. So does a variable of
Landsat that is not harmonized whose values in the call come from Landsat 5 or 7 and from Landsat 8 or 9, in a period
that crosses 2013 or in two periods of a comparison (coverage.LandsatSensorsWarning, see coverage.sensors_warning), and
a period of Landsat with days whose scenes of Landsat 5 are left out (coverage.FaultyScenesWarning). The
answers say which data their values come from, 'data_source' (e.g. 'COPERNICUS/S2_SR_HARMONIZED (Harmonized
Sentinel-2 MSI, Level-2A (SR))'), and their charts in a line «Data: ...».

Every result says what to cite with it (see monitoreo.references): 'references', the articles of the formula or
algorithm of the variable and of the method, the Earth Engine datasets (cited as their pages of the Earth Engine catalog
suggest), Google Earth Engine and MonitorEO, each {'id', 'citation', 'doi', 'url', 'text'}; and 'credits', the lines
that the terms of use of the data ask for. The files of a result explain themselves (see monitoreo.readme): a README
next to them ('readme' in the answer) and, in the metadata of the GeoTIFFs, the call, the version of MonitorEO, when
it was computed, the references and the name and unit of each band.
"""

import datetime as dt
import functools
import inspect
import json
import math
import os
import re
import threading
import time
import warnings

import ee

from . import accuracy, animation, anomalies as anomaly, areas, breaks, catalog, categorical, charts, classes, composite, control, coverage, drive, figures, fire, landcover, maps, recovery, references, sensors, tides, timeseries, trends
from . import recipe as recipes
from . import variable as variables
from .grid import NODATA, Grid, download

# Broker of the shared account of MonitorEO (broker/ in the repository): tokens of one hour of a service account that
# only computes in Earth Engine with the quota of the project of MonitorEO, and its language model. They are only for
# the tools of MonitorEO and their users (TERMS): an application built on this package that is not MonitorEO computes
# with its own Earth Engine project and model, or with a broker of its own (MONITOREO_BROKER replaces this one).
BROKER = 'https://monitoreo-broker-872770286973.europe-west1.run.app'
TERMS = 'https://github.com/monitoreo-obsnev/monitoreo/wiki/Concepts#terms-of-use-of-the-shared-account'
# the tools of MonitorEO that compute with the shared account when they have no project (see set_app); python is the
# package itself, with init(shared=True); ecoser is the app of ecosystem services of the team (monitoreo-obsnev/ecoser),
# which downloads its data with this package
APPS = ('qgis', 'cli', 'mcp', 'assistant', 'r', 'python', 'ecoser')

_project = None
_shared = False
_app = None


def set_app(name):
	"""Say which tool of MonitorEO (one of APPS) uses this package. A tool of MonitorEO computes with the shared account
	of MonitorEO when it has no project (see init), and tells its broker its name. Only the tools of MonitorEO call
	it: another application built on this package gives its own project (TERMS)."""
	global _app
	if name not in APPS:
		raise ValueError(f'unknown tool of MonitorEO: {name!r} (one of {", ".join(APPS)})')
	_app = name


def app():
	"""The tool of MonitorEO that uses this package (see set_app), or 'python' (the package itself)."""
	return _app or 'python'


def only_metric(variable, sensor=None, collection=None):
	"""The only metric of VARIABLE of the catalog (and SENSOR, COLLECTION), the one it takes (the snow cover and the
	cloud frequency, SCF and CF: mean; the snow cover days, SCD: days; the snow melt-out day, SMOD: melt; the burned
	area: min), or None (any metric; also the data of Earth Engine by their ID and a variable not in the catalog)."""
	if not variable or '/' in str(variable):
		return None
	try:
		e = catalog.find(variable, sensor, collection)
	except (KeyError, ValueError):
		return None
	return None if e.get('static') else e.get('metric')


def is_yearly(variable, sensor=None, collection=None):
	"""Whether VARIABLE of the catalog (and SENSOR, COLLECTION) has one image per year (composite.is_yearly: GPP, NPP)."""
	if not variable or '/' in str(variable):
		return False
	try:
		return composite.is_yearly(catalog.find(variable, sensor, collection))
	except (KeyError, ValueError):
		return False


def with_defaults(sig, args, kwargs, defaults=None):
	"""ARGS and KWARGS of a call to a function of signature SIG (with variable and metric) with the metric and the step
	not given, or given as None, chosen: those of a variable with an only metric (only_metric: SCF mean, SCD days, SMOD
	melt...) and, for the snow melt-out day and the variables with one image per year (is_yearly: GPP, NPP), the step
	annual (not that of area_by_class without trend, whose step None is the whole period); else, where given as None, DEFAULTS (a
	dictionary, default those of SIG). So the default metric and step of a tool never refuse such a variable."""
	params = sig.parameters
	if 'metric' not in params or 'variable' not in params:
		return args, kwargs
	defaults = defaults or {k: p.default for k, p in params.items()}
	call = sig.bind_partial(*args, **kwargs)
	a = call.arguments
	step = 'step' in params and a.get('step') is None
	if a.get('metric') is not None and not step:
		return args, kwargs
	source = a.get('source') or {}
	only = only_metric(a.get('variable'), a.get('sensor'), a.get('collection') or source.get('collection'))
	if a.get('metric') is None and (only or 'metric' in a):
		a['metric'] = only or defaults.get('metric')
	if 'breaks' in params and not a.get('trend'):  # area_by_class: without a step, the classes of the whole period
		step = False
	yearly = step and (composite.is_melt(a.get('metric')) or is_yearly(
		a.get('variable'), a.get('sensor'), a.get('collection') or source.get('collection')))
	if yearly or step and 'step' in a:
		a['step'] = 'annual' if yearly else defaults.get('step')
	return call.args, call.kwargs


def with_sensor(sig, args, kwargs):
	"""ARGS and KWARGS of a call to a function of signature SIG with the sensor not given of its variable, and of that of the
	right axis (other_variable), when the catalog has only one (catalog.only_sensor: SPEI12 is of SPEIbase) or the
	collection given is of one (CF of MODIS/061/MYD09GA is of Modis), so that the files, the titles and the references
	name it."""
	a = None
	for name, sensor, collection in (('variable', 'sensor', 'collection'), ('other_variable', 'other_sensor', 'other_collection')):
		if name not in sig.parameters or sensor not in sig.parameters:
			continue
		a = a or sig.bind_partial(*args, **kwargs)
		if a.arguments.get(name) and not a.arguments.get(sensor):
			# collection: an argument of its own (the MCP server) or one of **source (the services)
			given = a.arguments.get(collection) or (a.arguments.get('source') or {}).get(collection)
			only = catalog.only_sensor(a.arguments[name], given)
			if only:
				a.arguments[sensor] = only
	return (a.args, a.kwargs) if a else (args, kwargs)


def with_tide(sig, args, kwargs):
	"""ARGS and KWARGS of a call to a function of signature SIG with its tide, if it is asked, as tides.check gives it ('m2') and, where
	the water filter is on and in its default state, that of the permanent water (quality water 'permanent'), one mask for all
	the images: the water flagged in each image is the tide itself, and leaves out most of the images of a marsh."""
	if 'tide' not in sig.parameters:
		return args, kwargs
	call = sig.bind_partial(*args, **kwargs)
	a = call.arguments
	if a.get('tide') is None:
		return args, kwargs
	a['tide'] = tides.check(a['tide'])
	source, quality = a.get('source') or {}, a.get('quality')
	if a['tide'] and (quality is None or isinstance(quality, dict)):
		entry = references._entry(a.get('variable'), a.get('sensor'), source.get('collection'), source.get('ref')) \
			if a.get('variable') or source.get('ref') else None
		if entry and sensors.filters(entry, quality)['water'] and str((quality or {}).get('water', True)).lower() in ('true', 'auto', 'none'):
			a['quality'] = dict(quality or {}, water='permanent')
	return call.args, call.kwargs


def _defaulted(fn):
	"""FN with the sensor, the metric and the step not given chosen (with_sensor, with_defaults)."""
	sig = inspect.signature(fn)

	@functools.wraps(fn)
	def wrapped(*args, **kwargs):
		args, kwargs = with_defaults(sig, *with_sensor(sig, args, kwargs))
		return fn(*args, **kwargs)
	return wrapped


def _cited(fn):
	"""FN with the references of what it computed (monitoreo.references.cite) in its answer, 'references' and
	'credits', the sections of the wiki that explain its variables ('manual', see monitoreo.wiki.variable_links), and
	its files documented (monitoreo.readme): the metadata of its GeoTIFF (the call, the version, when
	and the references) and a README next to them, whose path is in the answer ('readme'), with the parameters of the
	call as JSON (monitoreo.parameters), whose path is in the answer too ('parameters'). Its answer also has, when
	there are any, the warnings of its periods ('warnings': the days without images of its data, or its values of
	Landsat 5 or 7 and of Landsat 8 or 9 not harmonized, see
	monitoreo.coverage), in order of importance (coverage.in_order: the first 'main_warnings' may change what is concluded), and the data
	its values come from ('data_source')."""
	sig = inspect.signature(fn)

	@functools.wraps(fn)
	def wrapped(*args, **kwargs):
		# the only sensor and the only metric of a variable, when none is given
		args, kwargs = with_tide(sig, *with_defaults(sig, *with_sensor(sig, args, kwargs)))
		with coverage.collect() as notes:
			out = fn(*args, **kwargs)
		if isinstance(out, dict):
			if notes.warnings and not out.get('warnings'):
				out['warnings'] = list(notes.warnings)
			kinds, outer = dict(notes.kinds), coverage.running()

			def add(text, category):
				"""Into the answer, and as the warnings of the periods, so that the command line and the console show it."""
				if not text or text in (out.get('warnings') or []):
					return False
				out['warnings'] = list(out.get('warnings') or []) + [text]
				kinds[text] = category
				if outer is not None:  # a call inside another one, which may give this answer as its own
					outer.kinds.setdefault(text, category)
				warnings.warn(text, category, stacklevel=3)
				return True
			source = notes.source()
			if source and not out.get('data_source'):
				out['data_source'] = source
			call = sig.bind(*args, **kwargs)
			given = dict(call.arguments)
			given.update(given.pop('source', None) or {})
			call.apply_defaults()
			a = dict(call.arguments)
			a.update(a.pop('source', None) or {})
			add(sea_warning(a), coverage.DataDatesWarning)
			# (the true colour has no values of the variable)
			for text in () if fn.__name__ in ('rgb_map', 'download_rgb') else valid_area_warnings(a):
				add(text, coverage.ValidAreaWarning)
			for d in (given, a):  # a reference given as two years, by its days
				if fn.__name__ == 'anomalies' and d.get('reference') and out.get('reference'):
					d['reference'] = list(out['reference'])
			a['_methods'] = out.pop('_methods', None)  # the methods that only the result knows (e.g. the regional test)
			drift = drift_warning(fn.__name__, a)
			landsat = 'Landsat' in (drift or '')
			if add(drift, coverage.LandsatHourWarning if landsat else coverage.OrbitDriftWarning):
				a['_methods'] = (a['_methods'] or []) + ['landsat_hour' if landsat else 'orbit_drift_clouds' if 'sees the clouds' in drift
				                                        else 'orbit_drift']
			add(open_water_warning(fn.__name__, a), coverage.OpenWaterMeanWarning)
			add(land_warning(fn.__name__, a), coverage.LandInRegionWarning)
			if add(tide_warning(fn.__name__, a), coverage.TideWarning):
				a['_methods'] = (a['_methods'] or []) + ['tidal_land']
			if isinstance(out.get('warnings'), list):
				out['warnings'], main = coverage.in_order(out['warnings'], {**(outer.kinds if outer is not None else {}), **kinds})
				out.pop('main_warnings', None)
				if main:
					out['main_warnings'] = main
			out.update(references.cite(fn.__name__, a))
			# the sections of the manual (the wiki) that explain its variables, to give next to the results
			from . import wiki
			links = wiki.variable_links(dict(a, index=a.get('index') or 'dNBR') if fn.__name__ == 'burn_severity'
			                              else a)
			if links and not out.get('manual'):
				out['manual'] = links
			try:  # a file that cannot be documented is still the result
				from . import readme
				path = readme.document(fn.__name__, given, out)
				if path:
					out['readme'] = path
			except Exception as e:
				warnings.warn(f'MonitorEO could not document the files of {fn.__name__}: {e}')
		return out
	return wrapped


def drift_warning(tool, args):
	"""The warning of the change of the hour of MODIS or of Landsat (coverage.drift_warning) for the call of TOOL with the arguments
	ARGS, if its result is a change between years (coverage.CHANGES, and area_by_class of a trend or in steps) of a land surface
	temperature of them or of the cloud frequency of MODIS, of the catalog or by its ID (collection and band); else None."""
	if tool not in coverage.CHANGES and not (
			tool == 'area_by_class' and (args.get('trend') or args.get('breaks') is not None and args.get('step'))):
		return None
	var = args.get('variable')
	entry = references._entry(var, args.get('sensor'), args.get('collection'), args.get('ref')) \
		if var or args.get('ref') else None
	collection, name = (entry['col'], entry['index']) if entry else (args.get('collection'), args.get('band'))
	if tool == 'anomalies' and args.get('reference') and args.get('start'):  # the series begins with its reference
		args = dict(args, start=min(str(args['start']), str(args['reference'][0])))
	periods = [[str(a), str(b or dt.date.today())] for a, b in ((args.get('start'), args.get('end')),
	           (args.get('other_start'), args.get('other_end'))) if a]
	return coverage.drift_warning(collection, name, periods, args.get('season'), args.get('quality')) if periods else None


# the tools whose values are a statistic of the pixels of the region (stat) in each step
OF_THE_REGION = ('time_series', 'time_series_to_drive', 'trend_table', 'compare_series', 'anomalies', 'recovery_metrics')


def open_water_warning(tool, args):
	"""The warning that the mean or the median of the open-water NDWI over a region is not the surface of its water
	(coverage.open_water_warning) for the call of TOOL with the arguments ARGS, if its values are of the region
	(OF_THE_REGION): of its variable or, in a series, that of the right axis; None for a point, a single pixel."""
	region = args.get('region')
	if isinstance(region, dict) and not region.get('buffer') and (
			'point' in region or isinstance(region.get('geojson'), dict) and region['geojson'].get('type') == 'Point'):
		return None
	if tool not in OF_THE_REGION:
		return None
	for name, sensor, collection, ref, metric in (
			(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref'), args.get('metric')),
			(args.get('other_variable'), args.get('other_sensor') or args.get('sensor'), args.get('other_collection'), None,
			 args.get('other_metric') or args.get('metric'))):
		entry = references._entry(name, sensor, collection, ref) if name or ref else None
		text = coverage.open_water_warning(entry, args.get('stat'), metric)
		if text:
			return text
	return None


# the tools whose values, areas or changes are those of every pixel of the region
OVER_THE_REGION = OF_THE_REGION + ('region_stats', 'area_by_class', 'trend_map', 'compare_map')
LAND_PIXELS = 20_000  # the pixels, at most, on which the water of a region is measured (bigger ones in a bigger region)


def land_warning(tool, args):
	"""The warning that the region of the call of TOOL with the arguments ARGS has land, which the NDCI counts (coverage.land_warning), if
	its values are those of every pixel of the region (OVER_THE_REGION); None when its conditions already keep the
	water. It asks Earth Engine for the fraction of the region with water (_water_share), only for that variable."""
	if tool not in OVER_THE_REGION or args.get('landcover') or args.get('image') or coverage.keeps_water(args.get('where')):
		return None
	for name, sensor, collection, ref, metric in (
			(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref'), args.get('metric')),
			(args.get('other_variable'), args.get('other_sensor') or args.get('sensor'), args.get('other_collection'), None,
			 args.get('other_metric') or args.get('metric'))):
		entry = references._entry(name, sensor, collection, ref) if name or ref else None
		if not coverage.land_counts(entry, metric):
			continue
		try:
			water = _water_share(args)
			if water is None:  # no pixel with data
				return None
		except Exception:  # the warning is the safe side
			water = None
		return coverage.land_warning(entry, water)
	return None


def _water_share(args):
	"""The fraction of the pixels of the region of the arguments ARGS of a call (those of its where) that the condition
	coverage.KEEP_WATER keeps in its period and season, on LAND_PIXELS pixels at most; None without any pixel with data."""
	with coverage.collect(), warnings.catch_warnings():  # the warnings of this NDWI are not about the result
		warnings.simplefilter('ignore')
		spec = {'period': [str(args['start']), str(args.get('end') or dt.date.today())], 'season': args.get('season')}
		[(ndwi, least, _)] = variables.where_specs(dict(spec, where=[coverage.KEEP_WATER]))
		geom = areas.region(args['region']).geometry()
		water = variables.image(ndwi, geom, 10).select(0).gte(least).rename('water')
		if args.get('where') or args.get('exclude_landcover'):
			water = water.updateMask(variables.mask(dict(spec, where=args.get('where'), exclude_landcover=args.get('exclude_landcover')),
			                                        geom, 10))
		return water.reduceRegion(ee.Reducer.mean(), geom, 10, maxPixels=LAND_PIXELS, bestEffort=True, tileScale=4).get('water').getInfo()


def tide_warning(tool, args):
	"""The warning that part of the region of the call of TOOL with the arguments ARGS is land that the tide covers
	(coverage.tide_warning), if its result is compared between steps or years (OF_THE_REGION, coverage.CHANGES, and area_by_class of a
	trend or in steps) and is of Sentinel-2 or Landsat (coverage.tide_counts); None when its tide is asked (tides says then what was
	done), and when Earth Engine cannot tell. It is one more request (_tidal_share), only for those variables."""
	if args.get('tide') or args.get('landcover') or args.get('image') or tool not in OF_THE_REGION + coverage.CHANGES and not (
			tool == 'area_by_class' and (args.get('trend') or args.get('step'))):
		return None
	for name, sensor, collection, ref, metric in (
			(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref'), args.get('metric')),
			(args.get('other_variable'), args.get('other_sensor') or args.get('sensor'), args.get('other_collection'), None,
			 args.get('other_metric') or args.get('metric'))):
		entry = references._entry(name, sensor, collection, ref) if name or ref else None
		if coverage.tide_counts(entry, metric):
			try:
				return coverage.tide_warning(_tidal_share(args))
			except Exception:  # most regions have no tide: without the map, nothing is said
				return None
	return None


def _tidal_share(args):
	"""The fraction of the pixels of the region of the arguments ARGS of a call (those of its where) that are tidal land
	(coverage.TIDAL_LAND), on LAND_PIXELS pixels at most; None without any pixel."""
	with coverage.collect(), warnings.catch_warnings():  # the warnings of its masks are already given
		warnings.simplefilter('ignore')
		geom = areas.region(args['region']).geometry()
		tidal = ee.Image(coverage.TIDAL_LAND['image']).select(coverage.TIDAL_LAND['band']).unmask(0).gte(coverage.TIDAL_LAND['min']).rename('tidal')
		if args.get('where') or args.get('exclude_landcover'):
			spec = {'period': [str(args['start']), str(args.get('end') or dt.date.today())], 'season': args.get('season')}
			tidal = tidal.updateMask(variables.mask(dict(spec, where=args.get('where'), exclude_landcover=args.get('exclude_landcover')),
			                                        geom, 30))
		return tidal.reduceRegion(ee.Reducer.mean(), geom, 30, maxPixels=LAND_PIXELS, bestEffort=True, tileScale=4).get('tidal').getInfo()


def _tide_rows(spec, regions, stat, scale, progress, left_out=False):
	"""The yearly values of SPEC over REGIONS without the tide (tides.years), from its daily values: (rows, as those of the annual series
	with value_images, partial_steps, scale, the tide of each region). LEFT_OUT: without the value of the years and seasons cut by
	the period or not over (the trends), which are else marked partial."""
	wins = composite.windows(spec['period'], spec['season'])
	steps = [(a.isoformat(), b.isoformat()) for _, a, b in wins]
	daily, used = timeseries.series(spec, regions, 'daily', 'mean', stat, scale, progress, coverage=True)
	names = coverage._names_of(daily)
	rows, found = tides.years([dict(r, region=names[id(r)]) for r in daily], wins, tides.MIN_R2[variables.entry_of(spec)['sensor']],
	                          () if daily else regions.aggregate_array('name').getInfo())
	named = []
	left = {a for a, _ in coverage.partial_sums(spec, steps, 'mean', step='annual', **({'left_out': True} if left_out else {'named': named}))}
	left |= {a for a, _ in named}
	if left_out:
		rows = [dict(r, value=None, value_images=None, partial=1) if r['date'] in left else r for r in rows]
	else:
		rows = [dict(r, partial=1) if r['date'] in left else r for r in rows]
	long = {a for a, _ in coverage.long_steps(steps)} if coverage.sees_days(spec, steps) else set()
	rows = [r if r['date'] in long else {k: v for k, v in r.items() if k != 'seen'} for r in rows]
	rows, part = coverage.days_in_part(spec, rows, steps, 'annual', left_out)
	coverage._tell(_tide_not_taken, found=found, rows=rows)
	return rows, part, used, found


def _tide_not_taken(each, zones):
	"""The warning of tides.warning, of a series or of those of EACH of the ZONES (coverage.by_zones)."""
	found, rows = ([dict(r, region=zones[r['region']]) for x in each for r in x[k] if r['region'] in zones] if zones else each[0][k]
	               for k in ('found', 'rows'))
	text = tides.warning(found, rows)
	if text:
		coverage._warn(text, coverage.TideWarning)


def sea_warning(args):
	"""The warning of a variable of the catalog without data over the open sea (without sea in the catalog: the NDVI of
	MODIS, the land surface temperature...) computed over a sea (the region sea or sea_at, or within one), from the
	arguments ARGS of a call (region, variable, sensor, collection); else None (also for the data of Earth Engine given
	by their ID, which MonitorEO does not know)."""
	region, var = args.get('region'), args.get('variable')
	if not areas.is_sea(region) or not var or args.get('image'):
		return None
	entry = references._entry(var, args.get('sensor'), args.get('collection'))
	if entry is None or entry.get('sea'):
		return None
	marine = sorted({f"{e['index']} ({e['sensor']})" for e in catalog.variables() if e.get('sea')})
	if sensors.measures('water', entry) and entry['sensor'] in ('Sentinel-2', 'Landsat'):  # they do see the water
		return (f"{entry['index']} of {entry['sensor']} may cover a sea only in part: its images are of the land and the "
		        'coastal waters (those of Sentinel-2, up to 20 km from the shore, but the whole Mediterranean and the closed seas). '
		        f"Look at the coverage of the result. For the whole of a sea, use {', '.join(marine)}.")
	return (f"{entry['index']} of {entry['sensor']} has no data over the open sea: its data are of the land "
	        f"(Sentinel-2 and Landsat see the coastal waters only). Over a sea, use {', '.join(marine)}.")


def valid_area_warning(entry, inside):
	"""The warning of the variable of the catalog ENTRY when its formula is calibrated only for some waters (valid_area:
	the Chl-a of Sentinel-2, the lakes of Sierra Nevada; sensors.open_sea_only: that of MODIS, the open sea) and the region is
	not INSIDE them; else None."""
	if inside or not entry:
		return None
	if sensors.open_sea_only(entry):
		return (f"{entry['index']} of {entry['sensor']} is made for the open sea: in lakes, coastal lagoons and waters within about "
		        f'{sensors.OPEN_SEA_KM} km of the land its values are not reliable (its pixels of 4.6 km mix water and land, and the sediments, '
		        'the dissolved organic matter and the bottom can pass for chlorophyll). In turbid or productive waters, NDCI '
		        '(Sentinel-2, since 2017) is an alternative: an index, not a concentration, that a shallow bottom also changes.')
	if not entry.get('valid_area'):
		return None
	return (f"{entry['index']} of {entry['sensor']} is calibrated only for the {entry['valid_area']['name']}: elsewhere its "
	        'values are not chlorophyll. In the open sea, use Chl-a (Modis); in other lakes, reservoirs and lagoons, NDCI (Sentinel-2), '
	        'an index and not a concentration.')


def valid_area_warnings(args):
	"""The warnings (valid_area_warning) of the variables of a call with the arguments ARGS: variable (or ref),
	other_variable, those of the zones and, with the condition named, those of where. Only for a variable with a
	valid_area, or made for the open sea (sensors.open_sea_only), is Earth Engine asked whether the region (the line, in a transect)
	is inside it; if that fails, or without a region, the warning is given."""
	zones = args.get('zones') if isinstance(args.get('zones'), dict) else {}
	where = args.get('where') or []
	found = [(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref'), ''),
	         (args.get('other_variable'), args.get('other_sensor'), args.get('other_collection'), None, ''),
	         (zones.get('variable') or zones.get('index'), zones.get('sensor'), zones.get('collection'), zones.get('ref'), '')]
	found += [(c.get('variable'), c.get('sensor'), c.get('collection'), c.get('ref'), 'where')
	          for c in ([where] if isinstance(where, dict) else where) if isinstance(c, dict)]
	out, inside = [], {}
	for k, (name, sensor, collection, ref, label) in enumerate(found):
		entry = references._entry(name, sensor, collection, ref) if name or ref else None
		if not _for_some_waters(entry) or (k == 0 and args.get('image')):
			continue
		if entry['ref'] not in inside:
			inside[entry['ref']] = _in_its_waters(entry, _place(args))
		text = valid_area_warning(entry, inside[entry['ref']])
		if text and label:
			text = f"where, the condition on {entry['index']} ({entry['sensor']}): {text}"
		if text and text not in out:
			out.append(text)
	return out


def warn_valid_area(**args):
	"""Give the warnings of valid_area_warnings, for the functions whose answer cannot carry them (composite_image,
	thumbnail, monitoreo.notebook): noted for those who collect them (coverage.noted: mo_image of R)."""
	for text in valid_area_warnings(args):
		coverage._warn(text, coverage.ValidAreaWarning)


def _place(args):
	"""Where a call with the arguments ARGS computes: its region or, in a transect, its line."""
	if args.get('line') is not None:
		return ee.Geometry.LineString(transect_line(args['line']))
	return args.get('region')


def _recipe_warnings(p):
	"""The warnings (valid_area_warning) of the variables of the catalog of the plan P of a recipe, over its study area
	(not inside, when it also downloads its ecoregions)."""
	out = []
	for spec in p.specs:
		entry = variables.entry_of(spec) if variables.kind(spec) == 'catalog' else None
		if not _for_some_waters(entry):
			continue
		inside = 'ecoregion' not in p.grids and _in_its_waters(entry, p.geometry)
		text = valid_area_warning(entry, inside)
		if text and text not in out:
			out.append(coverage._warn(text, coverage.ValidAreaWarning))  # to 'warnings' of the answer (_cited)
	return out


def _inside(region, ring):
	"""Whether REGION (as the tools take it, or an ee.Geometry) is inside the polygon of RING ([[lon, lat], ...]), with
	geometries computed within 100 m: a request to Earth Engine. False if it cannot be known."""
	if region is None:
		return False
	try:
		geom = region if isinstance(region, ee.Geometry) else areas.region(region).geometry(100)
		return bool(ee.Geometry.Polygon([ring], None, False).contains(geom, 100).getInfo())
	except Exception:  # the warning is the safe side
		return False


def _for_some_waters(entry):
	"""Whether the variable of the catalog ENTRY (or None) is valid only in some waters (see valid_area_warning)."""
	return bool(entry) and (bool(entry.get('valid_area')) or sensors.open_sea_only(entry))


def _in_its_waters(entry, region):
	"""Whether REGION is in the waters for which the variable of ENTRY (_for_some_waters) is made."""
	return open_sea(region) if sensors.open_sea_only(entry) else _inside(region, entry['valid_area']['polygon'])


def open_sea(region):
	"""Whether most of the water of REGION (as the tools take it, or an ee.Geometry) is open sea: sea of the Copernicus DEM (its water
	body mask, sensors.OCEAN) with nothing but sea within sensors.OPEN_SEA_KM. That mask also calls sea the coastal lagoons (the Mar
	Menor, Venice), which that distance leaves out, except the middle of the widest ones (Patos, Maracaibo). A sea chosen as the region
	(whole, not a part of it with within) is, without asking Earth Engine; else, a request. It only says how far the land is: in the
	Baltic or the sea of Azov the algorithm fails offshore too. False if it cannot be known."""
	if region is None:
		return False
	if isinstance(region, dict) and region.get('within') is None and (region.get('sea') is not None or region.get('sea_at') is not None):
		return True
	try:
		geom = region if isinstance(region, ee.Geometry) else areas.region(region).geometry(100)
		cover = ee.ImageCollection(sensors.OCEAN['image']).select(sensors.OCEAN['band']).mosaic().unmask(sensors.OCEAN['value'])
		sea = cover.neq(sensors.OCEAN['value']).focalMax(1000 * sensors.OPEN_SEA_KM, 'circle', 'meters').Not()
		# pixels of 300 m to 2 km, about 20,000 in the region
		scale = geom.area(1000).divide(2e4).sqrt().max(300).min(2000)
		found = ee.Image.cat([sea.rename('sea'), cover.neq(0).rename('water')]).reduceRegion(
			ee.Reducer.sum(), geom, scale, bestEffort=True, tileScale=4)
		return bool(ee.Number(found.get('sea')).multiply(2).gt(ee.Number(found.get('water'))).getInfo())
	except Exception:  # the warning is the safe side
		return False


def tag_references(path, cited):
	"""Write the references and credits of CITED (see monitoreo.references.cite) to the metadata of the GeoTIFF PATH
	(item 'references', a line each)."""
	from osgeo import gdal
	gdal.UseExceptions()
	ds = gdal.Open(path, gdal.GA_Update)
	ds.SetMetadataItem('references', '\n'.join(references.texts(cited)))
	ds = None


def init(project=None, shared=False, warn=True):
	"""Connect to Earth Engine and return the project whose quota is used. With a PROJECT (default: the variable
	EE_PROJECT), with the credentials of `earthengine authenticate` (the Google account of the user) and that Google
	Cloud project registered in Earth Engine. With SHARED (whatever EE_PROJECT says: a field of project left empty), or
	without a project in a tool of MonitorEO (see set_app), with the shared account of MonitorEO: a token of one hour
	from its broker, renewed by itself, and the project of MonitorEO; it cannot export to Google Drive (see
	need_own_account), and each user has research EECUs for each month: who has spent theirs gets no token until the
	next month. The shared account is only for the tools of MonitorEO and their users (TERMS): without a project nor
	SHARED, the package alone stops and asks for a project, so that an application built on it does not compute with
	the shared account unawares. It notes the warnings of Earth Engine of its restricted mode (see watch_quota and
	quota_warning). The PROJECT may also be written projects/<ID>, as the Google Cloud console gives it. WARN is kept
	for the callers of before: it does nothing (MonitorEO no longer tells the EECUs spent, whose count was not that of
	Earth Engine)."""
	global _project, _shared
	watch_quota()
	given = bool(project)
	project = None if shared else project or os.environ.get('EE_PROJECT') or os.environ.get('GOOGLE_CLOUD_PROJECT')
	project = re.sub(r'^projects/', '', (project or '').strip()).strip('/')  # also as the Cloud console writes it
	if not project:
		if not shared and not _app:
			raise RuntimeError(NO_PROJECT)
		return _init_shared()
	if project == _project and not _shared:
		return project
	try:
		ee.Initialize(project=project)
	except Exception as e:
		raise RuntimeError(f'cannot connect to Earth Engine with the project {project}: {_sentence(e)}. Run '
		                   '`earthengine authenticate` once and check that the project is registered in Earth Engine '
		                   '(https://developers.google.com/earth-engine/guides/access). ' + _no_sign_in(given)) from e
	if _shared:  # the computations of the user's own account are not tagged with their ID of the shared account
		ee.data.resetWorkloadTag(True)
	_project, _shared = project, False
	return project


def _sentence(error):
	"""The text of ERROR in one line and without its full stop, to go on with another sentence."""
	return ' '.join(str(error).split()).rstrip('.')


# how the user of a tool gives no project, where it is not that of the variables of the environment (_no_sign_in)
NO_PROJECT_IN = {'assistant': 'leave the project empty in Settings', 'qgis': 'leave the field Project empty',
                 'mcp': 'call the tool connect with no project', 'r': 'mo_init("")'}


def _no_sign_in(given):
	"""How to compute with the shared account of MonitorEO instead of with a project that failed: GIVEN by the user, or
	that of the variables of the environment."""
	if not _app:  # the package alone
		return ('The shared account of MonitorEO needs no sign-in: as a user of MonitorEO, init(shared=True). It is only '
		        'for MonitorEO and its users, not for other applications built on this package: ' + TERMS)
	how = NO_PROJECT_IN.get(_app)
	if not how:
		names = [k for k in ('EE_PROJECT', 'GOOGLE_CLOUD_PROJECT') if os.environ.get(k)]
		how = ' and '.join((['give no project'] if given else []) +
		                   ([f"unset the variable{'s' if len(names) > 1 else ''} {' and '.join(names)}"] if names else []))
	return f'The shared account of MonitorEO needs no sign-in: to compute with it, {how}'


class BrokerError(RuntimeError):
	"""An answer of the broker of the shared account that is not a success: its CODE ('spent': the user has spent their
	research EECUs of the month; 'project': the users of the shared account have spent all those of the project but its
	reserve; 'user': a version without the ID of its user; 'app': a version that does not say its tool of MonitorEO;
	'blocked': an installation or address that may not use the shared account; 'scope': a request to the language model
	that is not of an assistant of MonitorEO; 'all': the language model has answered all it can today, to everyone) and
	its DETAILS."""

	def __init__(self, message, code=None, details=None):
		super().__init__(message)
		self.code, self.details = code, details or {}


def _broker(path, body=None, timeout=30, **params):
	"""The answer (JSON) of PATH of the broker of the shared account of MonitorEO, with PARAMS in its query (and BODY,
	posted as JSON), and the tool of MonitorEO that asks (app, see set_app) and the version of this package (version)."""
	import urllib.parse

	import requests  # a dependency of earthengine-api, with the certificates of certifi (also in QGIS)
	from . import __version__
	url = os.environ.get('MONITOREO_BROKER', BROKER).rstrip('/') + path
	url += '?' + urllib.parse.urlencode({**params, 'app': app(), 'version': __version__})
	headers = {'User-Agent': 'monitoreo'}
	if body is None:
		r = requests.get(url, timeout=timeout, headers=headers)
	else:
		r = requests.post(url, json=body, timeout=timeout, headers=headers)
	if r.status_code != 200:
		if 'json' not in r.headers.get('Content-Type', ''):
			raise BrokerError(str(r.status_code))
		d = r.json()
		raise BrokerError(d.get('error') or str(r.status_code), d.get('code'), d)
	return r.json()


USER_FILE = os.path.join('~', '.config', 'monitoreo', 'user_id')
_user = None


def user_id():
	"""The anonymous ID of this installation for the shared account of MonitorEO (mo- and 16 hexadecimal digits), made
	at random the first time and kept in USER_FILE: it tags the computations of the user in Earth Engine (its workload
	tag), so that the broker knows the research EECUs that each one spends. It says nothing about the user."""
	global _user
	if _user:
		return _user
	path = os.path.expanduser(USER_FILE)
	try:
		with open(path, encoding='utf-8') as f:
			found = f.read().strip()
		if re.fullmatch(r'mo-[0-9a-f]{16}', found):
			_user = found
			return _user
	except OSError:
		pass
	import secrets
	_user = 'mo-' + secrets.token_hex(8)
	try:
		os.makedirs(os.path.dirname(path), exist_ok=True)
		with open(path, 'w', encoding='utf-8') as f:
			f.write(_user + '\n')
	except OSError:  # a folder without permission to write: an ID for this session only
		pass
	return _user


def _shared_token():
	"""(token, expiry as a naive UTC datetime, project) of the shared account of MonitorEO, from its broker."""
	d = _broker('/token', user=user_id())
	expiry = dt.datetime.fromtimestamp(d['expires_at'], dt.timezone.utc).replace(tzinfo=None)
	return d['access_token'], expiry, d['project']


OWN_ACCOUNT = ('use your own account: run `earthengine authenticate` once and give your Google Cloud project '
               '(init(project=...) or the variable EE_PROJECT)')
NO_PROJECT = ('no Earth Engine project: run `earthengine authenticate` once and give your Google Cloud project '
              'registered in Earth Engine (init(project=...) or the variable EE_PROJECT; own_projects() lists yours). '
              'To compute with the shared account of MonitorEO instead, as a user of MonitorEO: init(shared=True). It '
              'is only for MonitorEO and its users, not for other applications built on this package: ' + TERMS)


def _init_shared():
	global _project, _shared
	if _shared:
		return _project
	import google.oauth2.credentials
	try:
		token, expiry, project = _shared_token()
		credentials = google.oauth2.credentials.Credentials(
			token, expiry=expiry, refresh_handler=lambda request, scopes=None: _shared_token()[:2])
		ee.Initialize(credentials=credentials, project=project)
		ee.data.setDefaultWorkloadTag(user_id())  # what this user computes: their research EECUs
	except BrokerError as e:
		if e.code in ('spent', 'project'):  # the user, or all the users, have spent the research EECUs of the month
			raise RuntimeError(f'{_sentence(e)}. Meanwhile, {OWN_ACCOUNT}') from e
		if e.code in ('app', 'blocked'):  # the error says what to do: trying again later would not help
			raise RuntimeError(f'cannot connect to Earth Engine with the shared account of MonitorEO: {e}') from e
		raise RuntimeError(f'cannot connect to Earth Engine with the shared account of MonitorEO: {_sentence(e)}. Try again later '
		                   f'or {OWN_ACCOUNT}') from e
	except Exception as e:
		raise RuntimeError(f'cannot connect to Earth Engine with the shared account of MonitorEO: {_sentence(e)}. Try again later '
		                   f'or {OWN_ACCOUNT}') from e
	_project, _shared = project, True
	return project


def project():
	return _project


def shared():
	"""Whether Earth Engine is used with the shared account of MonitorEO (and not with the user's own)."""
	return _shared


def need_own_account(what='Exporting to Google Drive'):
	"""Stop with a clear message when WHAT cannot be done with the shared account of MonitorEO."""
	if _shared:
		raise RuntimeError(f'{what} needs your own Earth Engine account (the files go to the Google Drive of the '
		                   'account that computes): run `earthengine authenticate` once and give your Google Cloud '
		                   'project (init(project=...) or the variable EE_PROJECT). With the shared account of '
		                   'MonitorEO, download_image and download_variables save the GeoTIFFs on this computer.')


TIERS_URL = 'https://developers.google.com/earth-engine/guides/noncommercial_tiers'


# The projects of the user's own account --------------------------------------------------------------------------

REGISTER_URL = 'https://code.earthengine.google.com/register'  # where a Google Cloud project is registered in EE
PROJECTS_MAX = 60  # candidates asked to Earth Engine at most (one request each, at the same time)
PROJECTS_TIMEOUT = 15  # seconds of each request


def _project_id(text):
	"""TEXT if it can be the ID of a Google Cloud project (6 to 30 lowercase letters, digits or hyphens, beginning
	with a letter, or an ID of a domain, example.com:name; also written projects/<ID>, as the Google Cloud console gives
	it), else None."""
	text = re.sub(r'^projects/', '', str(text or '').strip()).strip('/')
	return text if re.fullmatch(r'([a-z0-9.-]+:)?[a-z][a-z0-9-]{4,28}[a-z0-9]', text) else None


def _gcloud_projects():
	"""The projects that the Google Cloud CLI of this computer has as its own (core/project of its active
	configuration, and the quota project of its application default credentials), without running it."""
	import configparser
	root = os.environ.get('CLOUDSDK_CONFIG') or (os.path.join(os.environ['APPDATA'], 'gcloud') if os.name == 'nt' and
	                                             os.environ.get('APPDATA') else os.path.expanduser('~/.config/gcloud'))
	out = []
	try:
		with open(os.path.join(root, 'active_config'), encoding='utf-8') as f:
			name = f.read().strip() or 'default'
		config = configparser.ConfigParser()
		config.read(os.path.join(root, 'configurations', 'config_' + name), encoding='utf-8')
		out.append(config.get('core', 'project', fallback=None))
	except (OSError, configparser.Error):
		pass
	try:
		with open(os.path.join(root, 'application_default_credentials.json'), encoding='utf-8') as f:
			out.append(json.load(f).get('quota_project_id'))
	except (OSError, ValueError):
		pass
	return out


def own_projects(known=()):
	"""The Google Cloud projects of the Google account of `earthengine authenticate` (on this computer) that are
	registered in Earth Engine, to choose one: {'account' (its e-mail, or None), 'projects': [{'project', 'name'
	(None if not known), 'registration' ('noncommercial' or 'commercial')}], 'register' (where to register one)}.
	Google does not let the account of Earth Engine list all the projects of the user (its OAuth client has not the
	Resource Manager API), so the candidates are those found: KNOWN (e.g. the project used before), EE_PROJECT, the
	project of `earthengine set_project`, those of the Google Cloud CLI, ee-<user> (the one that the registration of
	Earth Engine creates), those of BigQuery and, when a project already found has the Resource Manager API enabled,
	all those of the account. Each one is asked to Earth Engine (its configuration: nothing is computed) and only those
	registered are given; the user can still write another one. Raises RuntimeError when nobody has signed in."""
	import concurrent.futures
	import google.auth.transport.requests
	path = ee.oauth.get_credentials_path()
	if not os.path.exists(path):
		raise RuntimeError('sign in with your Google account first (`earthengine authenticate`)')
	try:
		with open(path, encoding='utf-8') as f:
			stored = json.load(f).get('project')
	except (OSError, ValueError):
		stored = None
	session = google.auth.transport.requests.AuthorizedSession(ee.data.get_persistent_credentials())

	def get(url, project=None, **params):
		try:
			r = session.get(url, params=params, timeout=PROJECTS_TIMEOUT,
			                headers={'x-goog-user-project': project} if project else None)
			return r.json() if r.status_code == 200 else None
		except Exception:  # no network, a token refused: that source gives nothing
			return None

	names, candidates = {}, []

	def add(project, name=None):
		project = _project_id(project)
		if project and project not in candidates:
			candidates.append(project)
		if project and name and not names.get(project):
			names[project] = name

	for p in [*known, os.environ.get('EE_PROJECT'), os.environ.get('GOOGLE_CLOUD_PROJECT'), stored,
	          *_gcloud_projects()]:
		add(p)
	about_ = get('https://www.googleapis.com/drive/v3/about', fields='user(emailAddress)') or {}
	account = (about_.get('user') or {}).get('emailAddress')
	if account:
		user = re.sub(r'[^a-z0-9-]', '', account.split('@')[0].lower())
		add(('ee-' + user)[:30].rstrip('-'))
	for p in (get('https://bigquery.googleapis.com/bigquery/v2/projects', maxResults=1000) or {}).get('projects', []):
		add(p.get('id') or (p.get('projectReference') or {}).get('projectId'), p.get('friendlyName'))

	def config(project):
		d = get(f'https://earthengine.googleapis.com/v1/projects/{project}/config', project)
		state = (d or {}).get('registrationState', '')
		return project, 'commercial' if state == 'REGISTERED_COMMERCIALLY' else \
			'noncommercial' if state.startswith('REGISTERED') else None

	def check(projects):
		with concurrent.futures.ThreadPoolExecutor(8) as pool:
			return {p: r for p, r in pool.map(config, projects[:PROJECTS_MAX]) if r}

	registered, asked = check(candidates), set(candidates[:PROJECTS_MAX])
	for project in list(registered):  # all the projects of the account, through one that has Resource Manager
		d = get('https://cloudresourcemanager.googleapis.com/v1/projects', project, filter='lifecycleState:ACTIVE',
		        pageSize=500)
		if d is not None:
			for p in d.get('projects', []):
				add(p.get('projectId'), p.get('name'))
			registered.update(check([p for p in candidates if p not in asked]))
			break
	return {'account': account, 'register': REGISTER_URL,
	        'projects': [{'project': p, 'name': names.get(p), 'registration': registered[p]}
	                     for p in candidates if p in registered]}


# Restricted mode: Earth Engine slows down a project that has spent its noncommercial compute quota -----------------

QUOTA_MESSAGE = 'Your project has exceeded its noncommercial compute quota'  # the warning of earthengine-api begins so
QUOTA_TTL = 1800  # seconds after the last warning of restricted mode that the tools still tell it
QUOTA_EVERY = 300  # seconds between two warnings of restricted mode on stderr
QUOTA_PROBE = 600  # seconds between two questions of probe_quota to Earth Engine
_quota_probed = {}  # (project, shared): when probe_quota asked Earth Engine
_restricted = None  # the last warning of restricted mode: {time, since (the first of those in a row), project, shared}
_quota_printed = 0.0  # when stderr got a warning of restricted mode
_quota_given = set()  # (project, since) of the restricted modes whose text quota_warning has given
_quota_passing = threading.local()  # a warning of restricted mode on its way to stderr, in this thread

_QUOTA_TEXT = {
	'shared': 'The shared account of MonitorEO has spent the noncommercial compute quota of its Earth Engine project '
	          'for now, and Earth Engine has put it in restricted mode: computations are slow (fewer at the same time) '
	          'and may fail with too many requests (HTTP 429). To compute without waiting, use your own Google Cloud '
	          'project registered in Earth Engine (https://developers.google.com/earth-engine/guides/access); in Python, '
	          'after `earthengine authenticate`: init(project=...) or the variable EE_PROJECT.',
	'own': 'Your Earth Engine project {project} has exceeded its noncommercial compute quota, and Earth Engine has put it '
	       'in restricted mode: computations are slow (fewer at the same time) and may fail with too many requests '
	       '(HTTP 429); see ' + TIERS_URL + '#restricted_mode. For more quota, raise the tier of the project: '
	       'https://console.cloud.google.com/earth-engine/configuration?project={project}',
}


def watch_quota():
	"""Note the warnings of restricted mode of earthengine-api (see quota_warning): a hook of warnings.showwarning over
	the one there, which passes every warning on to it but those of restricted mode, at most one every QUOTA_EVERY
	seconds (Earth Engine warns with each answer), and a filter that lets each of them reach it (Python would show only
	the first one of each place). At the import of the services, and again in init if another hook has replaced it; it
	only sets values, so the threads of the QGIS plugin can warn at the same time."""
	if not getattr(warnings.showwarning, 'monitoreo_quota', False):
		warnings.showwarning = _quota_hook(warnings.showwarning)
	pattern = re.escape(QUOTA_MESSAGE)
	if not any(f[0] == 'always' and getattr(f[1], 'pattern', None) == pattern for f in warnings.filters):
		warnings.filterwarnings('always', message=pattern, category=UserWarning)


def _quota_hook(shown):
	"""warnings.showwarning that notes the warnings of restricted mode (see watch_quota) and passes them on to SHOWN,
	the previous hook, at most one every QUOTA_EVERY seconds, and every other warning always."""
	def show(message, category, filename, lineno, file=None, line=None):
		if getattr(_quota_passing, 'on', False) or not (isinstance(category, type) and
		                                                issubclass(category, UserWarning) and
		                                                str(message).startswith(QUOTA_MESSAGE)):
			return shown(message, category, filename, lineno, file, line)
		if not _note_restricted():
			return None
		_quota_passing.on = True  # through the hooks below this one, which may be this one again (see watch_quota)
		try:
			return shown(message, category, filename, lineno, file, line)
		finally:
			_quota_passing.on = False
	show.monitoreo_quota = True
	return show


def _note_restricted():
	"""Note a warning of restricted mode of Earth Engine for the project connected; whether it goes on to stderr (none
	did in the last QUOTA_EVERY seconds)."""
	global _restricted, _quota_printed
	now, seen = time.time(), _restricted
	same = bool(seen) and (seen['project'], seen['shared']) == (_project, _shared) and now - seen['time'] <= QUOTA_TTL
	_restricted = {'time': now, 'since': seen['since'] if same else now, 'project': _project, 'shared': _shared}
	if now - _quota_printed < QUOTA_EVERY:
		return False
	_quota_printed = now
	return True


def probe_quota():
	"""Ask Earth Engine for a number (ee.Number(1), nothing to compute), at most once every QUOTA_PROBE seconds for the
	project connected, so that its answer says whether the project is in restricted mode (see watch_quota): the tools
	can then warn of it before computing, as when the assistant opens. It never fails."""
	if not _project:
		return
	key = (_project, _shared)
	if time.time() - _quota_probed.get(key, 0) < QUOTA_PROBE:
		return
	_quota_probed[key] = time.time()
	try:
		watch_quota()
		ee.Number(1).getInfo()
	except Exception:  # no network, a token refused: the computations will say it
		return


def quota_warning(once=False):
	"""Why Earth Engine computes slowly, or None: the text of its restricted mode when earthengine-api has warned of it
	(see watch_quota) for the project connected in the last QUOTA_TTL seconds. Earth Engine puts a project that has
	spent its noncommercial compute quota in restricted mode: fewer requests at the same time, many answered «too many
	requests» (HTTP 429, which earthengine-api tries again), so computations are slow or fail. With the shared account of
	MonitorEO, the text says to use the user's own Google Cloud project; with theirs, that it has spent its quota. With
	ONCE, only the first time of each restricted mode (one more begins when Earth Engine warns again after QUOTA_TTL
	seconds without warnings). It never fails, and asks nothing to Earth Engine: the tools call it after computing."""
	seen = _restricted
	if not seen or not _project or (seen['project'], seen['shared']) != (_project, _shared) or \
			time.time() - seen['time'] > QUOTA_TTL:
		return None
	key = (seen['project'], seen['since'])
	if once and key in _quota_given:
		return None
	_quota_given.add(key)
	return _QUOTA_TEXT['shared' if seen['shared'] else 'own'].format(project=seen['project'])


watch_quota()


def about(lang='en'):
	"""What MonitorEO-OBSNEV is, who funds it and how to cite it: {'name', 'description', 'acknowledgements',
	'citation', 'doi', 'earth_engine' (the citation of Google Earth Engine, where MonitorEO computes), 'disclaimer',
	'limitations' (its section of the manual), 'logos' (image files), 'manual', 'repository'} in LANG ('en' or 'es')."""
	from . import about as about_
	return about_.about(lang)


# Catalog -----------------------------------------------------------------------------------------------------------

def _name(e, lang, field):
	return e.get(f'{field}_{lang}') or e[field] if lang != 'es' else e[field]


def list_variables(sensor=None, text=None, lang='en', theme=None):
	"""Variables of the catalog of MonitorEO: [{ref, variable, sensor, collection, name, theme (its theme in the menus
	of the tools, see themes), group (its class of ecosystem functioning), resolution_m, dates, unit}] (and
	two_periods, RBR, or metric, the only metric of the SCF, and rgb when its images have a true colour, see has_rgb;
	topographic when it can have the topographic correction, see sensors.TOPOGRAPHIC, and harmonize when it can have the
	harmonization of Landsat 5 and 7, see sensors.HARMONIZE;
	categorical and n_classes for a layer of class codes, see list_classes; circular for an angle, ASPECT, whose
	conditions of where with min greater than max go across the north), optionally of one SENSOR (compared as
	catalog.find does: 'merit hydro' and 'MERITHydro' are 'MERIT Hydro'), of one THEME (its key or its name) or with
	TEXT in their variable, their name (in English or in Spanish, whatever LANG is) or their other names (other_names:
	the NDMI and the NDII are the LSWI)."""
	out = []
	wanted = _theme(theme) if theme else None
	for e in catalog.variables():
		if sensor and catalog.name_key(e['sensor']) != catalog.name_key(sensor):
			continue
		if wanted and e.get('theme') != wanted['key']:
			continue
		t = catalog.theme_of(e['index']) or {}
		row = {'ref': e['ref'], 'variable': e['index'], 'sensor': e['sensor'], 'collection': e['col'],
		       'name': _name(e, lang, 'vname'), 'theme': t.get(lang) or t.get('en'), 'group': _name(e, lang, 'type'),
		       'resolution_m': e['m'], 'dates': e['dr'], 'unit': e['unit']}
		if e['col'] in sensors.GAP_FILLED:  # its images come from two datasets (ET, LE of MODIS: MOD16A2GF, MOD16A2)
			row['datasets'] = references.datasets(e['col'])
		if e.get('two_periods'):
			row['two_periods'] = True  # RBR: only burn_severity computes it
		if e.get('metric'):
			row['metric'] = e['metric']  # its only metric (SCF: the mean)
		if sensors.fixed_filters(e) is not None:
			row['fixed_filters'] = sensors.fixed_filters(e)  # always on, whatever the quality (SCF: clouds, water)
		if e.get('static'):
			row['static'] = True  # elevation, slope, TWI, WorldClim: without dates, only maps and their statistics
		if e.get('circular'):
			row['circular'] = True  # an angle (ASPECT): where with min greater than max, across the north
		if categorical.is_categorical(e):  # its values are class codes (the ecoregions, the biomes): see list_classes
			row['categorical'] = True
			row['n_classes'] = len(categorical.codes(e))
		if sensors.rgb_of(e):
			row['rgb'] = True  # its images have a true colour (rgb_map, download_rgb)
		if not sensors.no_topographic(e):
			row['topographic'] = True  # a surface reflectance of Landsat: quality {'topographic': True}
		if not sensors.no_harmonize(e):
			row['harmonize'] = True  # Landsat 5 and 7 as Landsat 8 and 9: on by default, quality {'harmonize': False} off
		if not sensors.no_view_zenith(e):  # the daily surface reflectance of MODIS: its default largest view zenith
			row['view_zenith'] = sensors.VIEW_ZENITH_DEFAULT  # angle, quality {'view_zenith': 30} or false (off)
		others = catalog.other_names(e['index'])
		if others:
			row['other_names'] = others  # the same formula under another name (LSWI: NDMI, NDII)
		if text and str(text).lower() not in ' '.join([row['variable'], e['vname'], e.get('vname_en', ''), *others]).lower() \
				and catalog._named(text) != e['index']:
			continue
		out.append(row)
	return out


def themes(lang='en'):
	"""The themes of the menus of the tools (see catalog.THEMES): [{key, name, variables (their codes), analyses (those
	of the theme besides maps, series, trends, comparisons and exports)}], in LANG ('en' or 'es'); then those of the
	data of Earth Engine outside the catalog (catalog.OTHER_THEMES), with 'data': 'earth_engine' (any image or
	collection by its ID, see describe_asset) or 'community' (the GEE Community Catalog, see community_datasets)."""
	return [{'key': t['key'], 'name': t.get(lang) or t['en'], 'variables': list(t['indices']),
	         'analyses': list(t.get('analyses') or [])} for t in catalog.THEMES] + \
		[{'key': t['key'], 'name': t.get(lang) or t['en'], 'variables': [], 'analyses': [], 'data': t['key']}
		 for t in catalog.OTHER_THEMES]


def landcover_maps(lang='en'):
	"""The land cover maps of the land cover masks (a condition of where that leaves out some land covers, e.g. water
	bodies and built-up areas: {"landcover": "CORINE", "year": 2018, "exclude": ["water", "built"]}), with their years,
	pixel size and coverage, and the broad land covers common to all of them, with the classes of each map that are
	each one (the table of correspondences; see monitoreo.landcover), in LANG ('en' or 'es'): {'classes': [{key, name,
	help}], 'maps': [{key, name, resolution_m, coverage, years, default_year, dataset, how, crosswalk, classes}],
	'rule', 'caution' (check the changes of bare dark surfaces with the NDVI or the true colour), 'references',
	'credits'}."""
	out = landcover.describe(lang)
	ids, credits = references.of_datasets([d for m in landcover.maps() for d in landcover.all_datasets(m)])
	ids += [r for m in landcover.maps() for r in m.get('crosswalk_references') or []]
	out['references'] = [references.get(i) for i in dict.fromkeys(ids)]
	out['credits'] = credits
	return out


def list_classes(variable, sensor=None, text=None, limit=None, lang='en'):
	"""The classes of a categorical layer of the catalog (VARIABLE and SENSOR: ECOREGION or BIOME, sensor RESOLVE; see
	monitoreo.categorical): [{code (for classes and exclude of a condition of where, or the classes of zones), name (in
	LANG 'es', the Spanish name of the biomes), colour (hex, without #) and, for the ecoregions, group and group_name
	(their biome)}], from the lowest code; with TEXT, those with its words at the start of a word of their code, name or
	biome (in any case, with or without accents), at most LIMIT. Without Earth Engine."""
	e = catalog.find(variable, sensor)
	if not categorical.is_categorical(e):
		raise ValueError(f"{e['index']} ({e['sensor']}) is not a categorical layer: list_classes is for the layers of "
		                 'class codes, ECOREGION and BIOME (sensor RESOLVE)')
	return categorical.find(e, text, limit, lang)


def _check_code_stats(image, stats):
	"""ValueError, without Earth Engine, for a statistic over a region of the image of class codes IMAGE (categorical)
	that is not the majority class (mode) or the count of its pixels."""
	for s in stats:
		if str(s).strip().lower() not in categorical.STATS:
			raise ValueError(f'{image} has class codes (categorical): its statistic over a region is the majority class '
			                 f'(mode) or count, not {s}')


def _categorical(variable, sensor=None, source=None):
	"""The entry of the catalog of VARIABLE and SENSOR when it is a categorical layer (see monitoreo.categorical), else
	None (also for the data of Earth Engine outside the catalog, and for a variable not in it, which make_spec refuses):
	without Earth Engine."""
	ref = (source or {}).get('ref')
	if not variable and ref is None:  # a variable of the catalog is given by its name, or by its ref alone
		return None
	try:
		e = catalog.find(variable, sensor, (source or {}).get('collection'), ref)
	except (KeyError, ValueError, TypeError):
		return None
	return e if categorical.is_categorical(e) else None


def _class_map(spec, regions):
	"""(vis, legend) of the map of the categorical layer SPEC over REGIONS (see monitoreo.categorical): the colour of
	each class, and the legend of the classes in the region (all of them if it has none)."""
	entry = variables.entry_of(spec)
	present = categorical.present(entry, regions.geometry())
	return categorical.vis(entry, present), categorical.legend(entry, present)


def _theme(theme):
	low = str(theme).strip().lower()
	for t in catalog.THEMES:
		if low in (t['key'], t['en'].lower(), t['es'].lower()):
			return t
	for t in catalog.OTHER_THEMES:
		if low in (t['key'], t['en'].lower(), t['es'].lower()):
			raise ValueError(f"{t['en']} has no variables of the catalog: {t['help']}")
	raise ValueError(f"unknown theme {theme}: use {', '.join(t['key'] for t in catalog.THEMES)}")


def describe_variable(variable_name, sensor=None, collection=None, ref=None, lang='en'):
	"""Everything about a variable of the catalog: formula, collection, scale, unit, pixel filters, notes, ... and what
	to cite with its data: 'references' (the articles of its formula or algorithm, its Earth Engine datasets as their
	catalog pages suggest and the pixel filters) and 'credits' (see monitoreo.references). A categorical layer (class
	codes) has categorical, n_classes, classes_table and its classes, if they are at most categorical.DESCRIBE_MAX
	(else classes_note: list_classes gives them). data_dates: the first and last day of its images ({'start', 'end'},
	end None if they go on; None for a fixed layer), as the Earth Engine data catalog said on data_dates_checked (see
	monitoreo.coverage: the tools refuse a period that ends before them, falls in a gap between their collections or
	begins after today, and warn of the days without them); data_source:
	its Earth Engine datasets and their title, with their product level."""
	e = catalog.find(variable_name, sensor, collection, ref)
	out = {k: e.get(k) for k in ('ref', 'index', 'sensor', 'col', 'm', 'tr', 'dr', 'unit', 'ft', 'scale', 'offset')}
	out['name'] = _name(e, lang, 'vname')
	t = catalog.theme_of(e['index']) or {}
	out['theme'] = t.get(lang) or t.get('en')
	out['group'] = _name(e, lang, 'type')
	out['pixel_filters'] = sensors.filters(e)
	if e['col'] in sensors.GAP_FILLED:  # its images come from two datasets, each in its dates (references.datasets)
		out['datasets'] = references.datasets(e['col'])
	out['measures'] = [f for f, idx in sensors.MEASURES.items() if e['index'] in idx]
	out['conflicts'] = sensors.conflicts(e)  # the filters, on by default, that remove what it measures
	out['notes'] = e.get('notes', {})
	if e.get('hours'):  # only the images of these local solar hours (the night of ECOSTRESS: sensors.solar_hours)
		out['hours'] = list(e['hours'])
	if e.get('metric'):
		out['metric'] = e['metric']  # its only metric (SCF: the mean)
	if sensors.fixed_filters(e) is not None:
		out['fixed_filters'] = sensors.fixed_filters(e)  # always on, whatever the quality (SCF: clouds, water)
	if e.get('static'):
		out['static'] = True  # elevation, slope, TWI, WorldClim: without dates, only maps and their statistics
	if e.get('circular'):
		out['circular'] = True  # an angle (ASPECT): where with min greater than max, across the north
	if categorical.is_categorical(e):  # class codes: its classes (or how to list them, when they are many)
		out.update(categorical.describe(e, lang))
	out['rgb'] = sensors.rgb_of(e) is not None  # its images have a true colour (rgb_map, download_rgb)
	if e['ref'] in catalog.FIXES:
		out['fixed'] = catalog.FIXES[e['ref']]
	out['alternatives'] = [a['col'] for a in catalog.alternatives(e)]
	data = coverage.of_entry(e)
	out['data_source'] = data['text']
	out['data_dates'] = None if e.get('static') else {'start': data['start'], 'end': data['end']}
	out['data_dates_checked'] = coverage.checked()
	out.update(references.of_entry(e))  # references (formula, Earth Engine datasets, pixel filters) and credits
	return out


# Data of Earth Engine outside the catalog --------------------------------------------------------------------------

def describe_asset(asset):
	"""Everything about an image or a collection of images of Earth Engine given by its ID (ASSET, e.g.
	'IDAHO_EPSCOR/TERRACLIMATE' or 'projects/sat-io/open-datasets/FABDEM'), to compute it with the tools instead of a
	variable of the catalog: {'asset', 'type' (image or image_collection), 'use' (the argument that takes it: collection
	or image), 'how', 'title', 'source', 'page', 'provider', 'licence', 'dates', 'bands': [{'band', 'description',
	'units', 'unit' (in UDUNITS), 'band_scale', 'band_offset', 'resolution_m', 'classes'}], 'arguments' (to compute its
	first band, e.g. {'collection': ..., 'band': ..., 'band_scale': ..., 'unit': ...}; several bands are combined with
	band=[...] and band_reducer='sum' or 'mean'), 'notes', 'references', 'credits'}. It reads the metadata of the
	asset in Earth Engine (without computing) and, for the Earth Engine data catalog, its STAC record (see
	monitoreo.assets)."""
	from . import assets
	return assets.describe(asset)


def community_themes(lang='en'):
	"""The themes of the GEE Community Catalog with images or collections of images: [{'theme' (its name in the
	catalog), 'name' (in LANG, 'en' or 'es'), 'datasets' (how many)}] (see monitoreo.community)."""
	from . import community
	return community.themes(lang)


def find_datasets(text=None, start=None, end=None, bbox=None, kind=None, limit=20):
	"""The images and collections of images of the Earth Engine data catalog, from the copy of its index in MonitorEO
	(see monitoreo.eecatalog), as the dataset search of geemap: those with the words of TEXT (in English; at least half
	of them) in their title, ID, keywords, provider or description, the collections with data between START and END
	(the images, fixed layers without dates, whatever their dates), over BBOX ([w, s, e, n], degrees), of one KIND
	('image' or 'image_collection'), at most LIMIT (100): [{'id', 'title', 'type', 'start', 'end' (none: it goes on),
	'bbox', 'provider', 'keywords', 'gsd' (m), 'description', 'page'}], those with most words first. describe_asset
	gives the bands of one; then compute it with collection= or image= and band= (several with band_reducer=). Without
	Earth Engine."""
	from . import eecatalog
	return eecatalog.search(text, start, end, bbox, kind, limit)


def community_datasets(theme=None, text=None, kind=None, limit=None):
	"""The images and collections of images of the GEE Community Catalog (https://gee-community-catalog.org), from the
	copy of its index in MonitorEO: [{'id' (the ID of its Earth Engine asset, for collection or image), 'title',
	'type' (image or image_collection), 'theme', 'provider', 'license', 'tags', 'docs' (its page, with its bands and
	how to cite it)}], of one THEME (see community_themes; its name in English or Spanish), with TEXT in their title,
	ID, provider or tags, of one KIND ('image' or 'image_collection'), at most LIMIT. describe_asset gives the bands of
	one; then compute it with collection= or image= and band= (several with band_reducer=)."""
	from . import community
	return community.datasets(theme, text, kind, limit)


def find_protected_areas(text, limit=20, designation=None):
	"""Protected areas of WDPA whose name contains TEXT, in any case and with or without accents: [{SITE_ID (WDPA ID),
	NAME, DESIG, IUCN_CAT, ISO3, COUNTRY, REP_AREA, VERTICES, ...}]; with DESIGNATION 'ramsar', only the Ramsar sites (Wetlands
	of International Importance). VERTICES are those of its outline, and COARSE_OUTLINE: true marks those with very few for
	their size: maybe an approximate outline (for a lake, choose one that follows the shore). When no name contains TEXT, those with the closest names (a typo), each with closest:
	true: suggestions, to check."""
	return areas.find_protected_areas(text, limit, designation)


def find_seas(text, limit=20):
	"""The oceans and seas (the sea areas of the IHO, of Marine Regions) whose name contains TEXT, in any case and with
	or without accents (or whose MRGID begins with it), without Earth Engine: [{MRGID, NAME, AREA_KM2, BOUNDS}], the
	very name first; the whole Mediterranean Sea (1905) is its 10 sea areas as one region, with their MRGIDs (PARTS).
	Use the MRGID or the name as {"sea": 3324} or {"sea": "Alboran Sea"}; {"sea_at": [lon, lat]} is the sea at a point.
	They are large areas: see areas.LARGE_AREA_KM2."""
	return areas.find_seas(text, limit)


def find_admin_units(text, level=1, country=None, limit=20):
	"""Administrative units of FAO GAUL 2025 whose name contains TEXT, in any case and with or without accents: of LEVEL 1
	(regions, states, provinces...) or 2 (provinces, districts, municipalities...), in COUNTRY (ISO3 code) if given: [{GAUL1_CODE or GAUL2_CODE, the names,
	ISO3_CODE, DISP_EN, level}]; LEVEL 3, the municipalities of Spain, of the Instituto Geográfico Nacional (or a code of
	the INE): [{ADMIN3_CODE, NAME, PROVINCE, REGION, ISO3_CODE, DISP_EN, level}]. Use the code as
	{"admin1": ...}, {"admin2": ...} or {"admin3": "18134"}, and a country as {"country": "ESP"}. When no
	name contains TEXT, the closest names (a typo), each with closest: true: suggestions, to check."""
	return areas.find_admin_units(text, level, country, limit)


def level_hint(rows, text, level=1, country=None, island=None):
	"""What to add to a search of find_admin_units (TEXT, LEVEL, COUNTRY) whose answer, ROWS, has no unit with TEXT in its
	name (none, or only the closest names): that there is a municipality of Spain with it, at level 3, with its code, and
	that a whole island (La Gomera) is another region: {"island_at": [lon, lat]}, or ISLAND, how a tool writes it. None
	if there is none, or if ROWS have TEXT. Without Earth Engine (see monitoreo.municipalities.level_hint)."""
	if rows and not rows[0].get('closest'):
		return None
	from . import municipalities
	return municipalities.level_hint(text, level, country, island or municipalities.ISLAND)


def island_hint(rows, text, island=None):
	"""What to add to a search of find_admin_units whose answer, ROWS, has no unit with TEXT in its name, at any level: that
	a whole island (Lanzarote, which no municipality names) is the region {"island_at": [lon, lat]}, or ISLAND, how a tool
	writes it. None if ROWS have TEXT, or if it is a code. level_hint says it too, with the municipality."""
	if (rows and not rows[0].get('closest')) or str(text).strip().isdigit():
		return None
	from . import municipalities
	return municipalities.island_hint(island or municipalities.ISLAND)


def find_burnt_areas(region=None, country=None, start=None, end=None, min_area_ha=None, limit=50):
	"""The burnt areas of the European Forest Fire Information System (EFFIS) that touch REGION (any region, see
	areas.region: its bounding box is asked to EFFIS, then the burnt areas that touch it are kept) or that are in COUNTRY
	(its two-letter code, e.g. "ES" or "PT"), from 2000, which
	began between START and END (YYYY-MM-DD) and burnt at least MIN_AREA_HA hectares, the largest first, at most LIMIT:
	[{effis_id, firedate, finaldate, area_ha, country, province, commune, lastupdate, region}]. A REGION that is only a
	country, {"country": "ESP"}, is the same as COUNTRY: the burnt areas that EFFIS records in it, without Earth Engine.
	Use the region of each, {"effis_id": ID}, as the region of the other tools; {"ems": "EMSR375"} is the perimeter of
	an activation of Copernicus EMS (monitoreo.perimeters). EFFIS serves by place only the years from 2016: the earlier ones are
	asked by country, which takes some seconds more. A coverage.BurntAreasWarning says which years could not be searched."""
	from . import perimeters
	notes = []
	rows = _burnt_areas(region, country, start, end, min_area_ha, limit, notes)
	for text in [n['text'] for n in notes]:
		coverage._warn(text, coverage.BurntAreasWarning)
	return rows


def _burnt_areas(region, country, start, end, min_area_ha, limit, notes):
	"""The rows of find_burnt_areas; NOTES gets what could not be searched (perimeters.find_burnt_areas)."""
	from . import perimeters
	if region is None and not country:
		raise ValueError('find_burnt_areas takes a region or a country (its two-letter code, e.g. "ES")')
	for date in (start, end):
		if date and not re.match(r'^\d{4}-\d{2}-\d{2}$', str(date)):
			raise ValueError(f'start and end are dates YYYY-MM-DD, not {date!r}')
	if min_area_ha is not None and not math.isfinite(float(min_area_ha)):
		raise ValueError(f'min_area_ha is a number of hectares, not {min_area_ha!r}')
	if region is None:
		return perimeters.find_burnt_areas(country=country, start=start, end=end, min_area_ha=min_area_ha, limit=limit,
		                                   notes=notes)
	areas.check(region)
	countries = perimeters.effis_countries(region)
	if countries:
		return perimeters.find_burnt_areas(country=countries, start=start, end=end, min_area_ha=min_area_ha, limit=limit,
		                                   notes=notes)
	if isinstance(region, dict) and region.get('bbox') is not None and region.get('within') is None:
		return perimeters.find_burnt_areas(region['bbox'], None, None, start, end, min_area_ha, limit, notes)
	areas.need_gdal('Finding the burnt areas that touch a region that is not a bbox nor a country',
	                ', or give the region as a bbox or a country')  # before Earth Engine and EFFIS
	geom = areas.region(region).geometry(100)
	info = ee.Dictionary({'bounds': geom.bounds(100).coordinates(), 'geometry': geom}).getInfo()
	lons, lats = zip(*info['bounds'][0])
	return perimeters.find_burnt_areas([min(lons), min(lats), max(lons), max(lats)], info['geometry'], None, start,
	                                   end, min_area_ha, limit, notes)


# Variables ---------------------------------------------------------------------------------------------------------

@_defaulted
def make_spec(variable=None, sensor=None, start=None, end=None, metric='mean', temporal='period', interannual='mean',
              season=None, quality=None, collection=None, band=None, image=None, ref=None, band_scale=None,
              band_offset=None, terrain=None, exclude_landcover=None, where=None, two_periods=False, unit=None,
              band_reducer=None, categorical=None):
	"""Spec of a variable (see monitoreo.variable) from the arguments of the services (TWO_PERIODS: also the
	variables that compare two periods, RBR, for burn_severity). WHERE: the pixels of the study area to keep, a list of
	conditions on variables (see variable.where_specs), e.g. [{'variable': 'ELEVATION', 'sensor': 'Copernicus',
	'min': 1500}], or land covers to leave out (or, with classes, to keep) after a land cover map of a year (see landcover_maps), e.g.
	{'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}; every tool that takes a region takes it.
	Instead of VARIABLE and SENSOR, any data of Earth Engine by its ID (see monitoreo.assets and describe_asset):
	COLLECTION (images with dates) or IMAGE (a fixed image, or the mosaic of a collection of tiles), with BAND (one,
	or several: a list, or a text with commas, with BAND_REDUCER 'sum' or 'mean', which combines them into one value
	on each pixel where all of them have data) and optionally BAND_SCALE and BAND_OFFSET (of its stored values, of each
	band before they are combined), UNIT (of the values, in UDUNITS: 'mm', 'degC'; '' is none; that of every band, so
	of their sum or mean) and, for an image of one band, TERRAIN ('slope' or 'aspect' of the band of an image, in
	degrees: its unit is then degree). CATEGORICAL true: the IMAGE has class codes (a land cover map, e.g.
	ESA/WorldCover/v200, band Map), never interpolated nor averaged (see variable.CATEGORICAL_TEXT). An ID of Earth
	Engine given as VARIABLE is an error that says how to give it."""
	if variable and '/' in str(variable):  # no variable of the catalog has '/': an ID of Earth Engine, whatever SENSOR
		raise ValueError(f'{variable} is not a variable of the catalog: give an ID of Earth Engine as a collection or '
		                 'an image (describe_asset says which), with its band, instead of the variable')
	var = {'metric': metric, 'temporal': temporal, 'interannual': interannual, 'season': season,
	       'quality': quality or {}, 'exclude_landcover': exclude_landcover, 'where': where}
	if start or end:
		var['period'] = [str(start), str(end or dt.date.today().isoformat())]
	if variable or ref is not None:
		var.update({'index': variable, 'sensor': sensor, 'collection': collection, 'ref': ref})
		if ref is not None and not variable:
			var['index'] = catalog.find(None, ref=ref)['index']
	elif image:
		var.update({'image': image, 'band': band, 'terrain': terrain, 'band_reducer': band_reducer,
		            'categorical': categorical})
		var.pop('metric')
	elif collection:
		var.update({'collection': collection, 'band': band, 'band_reducer': band_reducer})
	if band_scale is not None:
		var['scale'] = band_scale
	if band_offset is not None:
		var['offset'] = band_offset
	if unit is not None and str(unit).strip() != '':
		var['unit'] = unit
	if variable or ref is not None:  # a variable of the catalog has its own band, scale, offset and unit
		extra = [k for k, v in (('image', image), ('band', band), ('band_reducer', band_reducer),
		                        ('band_scale', band_scale), ('band_offset', band_offset), ('terrain', terrain),
		                        ('categorical', categorical if variables.truthy(categorical) else None))
		         if v not in (None, '')]
		if extra:
			raise ValueError(f"{', '.join(extra)}: only for the data of Earth Engine given by their ID (collection or "
			                 f"image, instead of variable and sensor); {variable or ref} is a variable of the catalog")
	elif image and collection:
		raise ValueError('give collection (images with dates) or image (a fixed image), not both')
	elif terrain and not image:
		raise ValueError('terrain is for an image (image=, e.g. a DEM), not for a collection')
	elif variables.truthy(categorical) and not image:
		raise ValueError('categorical is for a fixed image of class codes (image=, e.g. ESA/WorldCover/v200), not for '
		                 'a collection of images with dates: give the image of one date')
	var = {k: v for k, v in var.items() if v is not None}
	spec = variable_specs(var, two_periods)[0]
	entry = variables.entry_of(spec) if variables.kind(spec) == 'catalog' else None
	coverage.used(spec, entry)  # for its charts
	if entry:  # a filter that removes what the variable measures (the snow filter of the NDSI), said with the result
		coverage.filters_warning(entry, spec.get('quality'))
	return spec


def variable_specs(var, two_periods=False):
	return variables.specs(var, two_periods=two_periods)


def _series_name(spec):
	"""The name of the variable of SPEC in titles and tables: its index and sensor ('NDVI Sentinel-2'), or the ID, band
	and terrain of the data of Earth Engine (the slope of a DEM is not named as its elevation)."""
	if variables.kind(spec) == 'catalog':
		e = variables.entry_of(spec)
		return f"{e['index']} {e['sensor']}"
	return variables.data_name(spec)


def _season_text(spec):
	"""The season of SPEC in a title (' (season 05-09 to 06-25)'), or ''."""
	season = spec.get('season')
	return f' (season {season[0]} to {season[1]})' if season and len(season) == 2 else ''


def _own_season(spec):
	"""{'season': that of SPEC} in the answer of a series, so that its charts and tables name its steps (composite.step_name:
	'2022-23' in a season that crosses the new year); {} without one."""
	return {'season': list(spec['season'])} if spec.get('season') else {}


def _filtered(spec, name=None):
	"""NAME (by default the variable of SPEC, _series_name) with the pixels kept (where, exclude_landcover) of SPEC in a
	few words: 'LST Modis (only built-up, CORINE 2018; ELEVATION 540 to 760 m)', so that two results that differ only in
	them have different titles."""
	from .report import short_where
	text = short_where(spec.get('where'), spec.get('exclude_landcover'))
	return (name or _series_name(spec)) + (f' ({text})' if text else '')


def _kept(where):
	"""The pixels kept by the conditions WHERE in a few words, after a title: ' (ELEVATION from 800 m)', or ''."""
	from .report import short_where
	text = short_where(where)
	return f' ({text})' if text else ''


def _title(spec, step=None, metric=None, stat=None, name=None):
	name = _filtered(spec, name)
	period = f"{spec['period'][0]} / {spec['period'][1]}" if spec.get('period') and not variables.is_static(spec) else ''
	parts = [name, period + _season_text(spec) if period else period]
	if step:
		parts.append(f'{step} {metric}, spatial {stat}')
	return ' | '.join(p for p in parts if p)


def _named(spec, metric):
	"""Name of a map of SPEC: its title and METRIC (not for the fixed layers, elevation and slope)."""
	return _title(spec) + ('' if variables.is_static(spec) else f' ({metric})')


def _between(spec):
	"""The metric between the years of SPEC, if its images are aggregated by years (None for the whole period and the
	fixed layers, which have no images)."""
	if spec.get('temporal', 'period') == 'period' or variables.kind(spec) == 'image' or variables.is_static(spec):
		return None
	return spec.get('interannual')


def _unit(spec, stat=None, interannual=None):
	"""The unit of the values of SPEC (that of the catalog, or a total for the sums, or % for the coefficient of
	variation, of the images or between the years: see catalog.unit_of; for the data of Earth Engine outside the
	catalog, the unit given, in UDUNITS, see catalog.custom_unit; '' if none was given), and of their statistic STAT
	over a region (% for the coefficient of variation), and of the metric between the years INTERANNUAL of a profile
	by day of the year (see time_series)."""
	unit = variables.entry_of(spec)['unit'] if variables.kind(spec) == 'catalog' else \
		catalog.custom_unit(spec.get('unit'))
	return catalog.unit_of(unit, spec.get('metric'), interannual or _between(spec), stat)


def _source_name(variable, source):
	"""What a table says of the variable of a result: the variable of the catalog, or the ID (as the tools take it:
	ee.ImageCollection("X") is X), band and terrain of the data of Earth Engine (e.g. 'IDAHO_EPSCOR/TERRACLIMATE pr'),
	as the titles (see variable.data_name)."""
	if variable:
		return variable
	if not (source.get('collection') or source.get('image')):
		return ''
	return variables.data_name({k: source.get(k) for k in ('collection', 'image', 'band', 'band_reducer', 'terrain')})


def _ylabel(spec, stat=None, interannual=None):
	"""Title of the y axis of the charts of SPEC (and of the statistic STAT of the regions, and of the metric between the
	years INTERANNUAL of a profile by day of the year): the name of the variable (_axis_name) and its unit, if it has one
	('NDVI', 'LST [°C]', 'Snow Cover Frequency (SCF) [%]'); of a coefficient of variation, its name; of a
	count, that of the valid observations."""
	unit = _unit(spec, stat, interannual)
	if variables.kind(spec) != 'catalog':  # in UDUNITS, without brackets: shown as those of the catalog
		unit = f'[{unit}]' if unit and not unit.startswith('[') else unit
	if catalog.is_cv(spec.get('metric'), interannual or _between(spec), stat):
		return f'Coefficient of variation {unit}'
	if spec.get('metric') == 'count':  # of images with a value, not of the variable
		return 'Valid observations'
	name = _axis_name(spec)
	return name if unit in ('', '[unitless]', '[1]') else f'{name} {unit}'.strip()


def _axis_name(spec):
	"""The name of the variable of SPEC on the axis of a chart: the axis title of the catalog if it has one, else its
	index ('NDVI'), or the band of the data of Earth Engine by their ID (their title has the ID)."""
	if variables.kind(spec) != 'catalog':
		return ' '.join(str(x) for x in (variables.band_text(spec), spec.get('terrain')) if x)
	e = variables.entry_of(spec)
	return e.get('axis') or e['index']


def _slug(text):
	return re.sub(r'[^A-Za-z0-9_-]+', '_', str(text)).strip('_')[:80]


# Time series -------------------------------------------------------------------------------------------------------

# the options of the chart by day of the year (time_series with doy): the seasonal profile, its other variable and axes
DOY_OPTIONS = ('interannual', 'other_variable', 'other_sensor', 'other_metric', 'ylim', 'other_ylim', 'other_collection')


def check_tide(tide, variable, sensor, step, metric, source, period=None, season=None, quality=None, **others):
	"""TIDE of a call ('m2' or None; tides.check_call), or ValueError when the rest of the call does not allow it, before Earth Engine
	(with Landsat, also when its hour changed in PERIOD, with SEASON and QUALITY: tides.check_hours)."""
	if not tides.check(tide):
		return None
	entry = references._entry(variable, sensor, source.get('collection'), source.get('ref')) if variable or source.get('ref') else None
	if entry and not coverage.tide_counts(entry) and entry['sensor'] in tides.SENSORS:
		raise ValueError(f"tide: not for {entry['index']}, whose values are not of the land that the tide covers")
	tide = tides.check_call(tide, entry and entry['sensor'], step, metric, **others)
	if entry['sensor'] == 'Landsat' and period and all(period):
		tides.check_hours(coverage.landsat_hours(coverage.LANDSAT, [str(d) for d in period], season, quality), coverage.HOUR_OF_PERIODS)
	return tide


def check_stat(stat):
	"""Error before Earth Engine if STAT is not a statistic of the pixels of a region (a metric of composite.reducer:
	mean, median, mode, min, max, sum, std, cv, count or a percentile pN)."""
	if stat is None:
		return
	m = str(stat).strip().lower()
	try:
		composite.check_metric(stat)
		if m in composite.ONLY:  # the snow cover days and melt-out day: metrics of images, not of pixels
			raise ValueError
	except ValueError:
		raise ValueError(f"unknown statistic of the region stat={stat!r}: use mean, median, mode, min, max, sum, std "
		                 "(standard deviation), cv (coefficient of variation, %), count or pN (percentile N, e.g. "
		                 "p95)") from None


def check_ylim(ylim, name='ylim'):
	"""(min, max) of a y axis given as YLIM (two numbers, or a text 'min, max'), or None if it is not given; ValueError
	(about the argument NAME) if it is not two numbers, the first smaller."""
	if ylim is None or (isinstance(ylim, (str, list, tuple)) and not str(ylim).strip('[]() ')):
		return None
	parts = re.split(r'[,;\s]+', ylim.strip().strip('[]()').strip()) if isinstance(ylim, str) else ylim
	try:
		if isinstance(parts, (str, bytes, dict)) or any(isinstance(x, bool) for x in parts):
			raise TypeError
		lo, hi = (float(x) for x in parts)
	except (TypeError, ValueError):
		raise ValueError(f'{name}: give two numbers, the lowest and the highest value of the y axis (e.g. [-1, 1]), '
		                 f'not {ylim!r}') from None
	if not (math.isfinite(lo) and math.isfinite(hi)) or lo >= hi:
		raise ValueError(f'{name}: the first number of the y axis ({lo:g}) must be smaller than the second ({hi:g})')
	return lo, hi


def _other_spec(variable, sensor, start, end, metric, season, quality, source, collection=None):
	"""The spec of the other variable of a profile by day of the year (the right axis): a variable of the catalog with
	dates, with the period, season, metric, pixel filters (never that of what it measures, as the snow filter of the
	NDSI) and pixels of the region (where, exclude_landcover) of the
	first one (its topographic correction and its harmonization of Landsat 5 and 7 only if it is a surface reflectance
	of Landsat, Landsat 7 after 2003 only for Landsat, its snow by the NDSI only for Sentinel-2 and Landsat), and its own
	rules (the SCF and the CF only take the metric mean); ValueError otherwise. COLLECTION: that of the variable, when
	several have it (the NDWI of MODIS of Terra or of Aqua; default that of catalog.find)."""
	if '/' in str(variable):
		raise ValueError(f'other_variable {variable}: the variable of the right axis is a variable of the catalog of '
		                 'MonitorEO (e.g. NDVI, see list_variables), not data of Earth Engine by its ID')
	if not sensor:
		raise ValueError(f'other_variable {variable}: give its sensor (other_sensor), e.g. Sentinel-2')
	try:
		e = catalog.find(variable, sensor, collection or None)
		if sensors.topographic(quality) and sensors.no_topographic(e):  # as 'auto': the correction of the first one
			quality = {k: v for k, v in quality.items() if k != 'topographic'}  # only for the reflectances
		if sensors.snow_ndsi(quality) is not None and e['sensor'] not in sensors.SNOW_NDSI:  # only Sentinel-2, Landsat
			quality = {k: v for k, v in quality.items() if k != 'snow_ndsi'}
		if sensors.harmonize(quality) and sensors.no_harmonize(e):  # Landsat 5 and 7 as 8 and 9: only its reflectances
			quality = {k: v for k, v in quality.items() if k != 'harmonize'}
		if sensors.landsat7(quality) and e['sensor'] != 'Landsat':  # Landsat 7 after 2003: only Landsat
			quality = {k: v for k, v in quality.items() if k != 'landsat7'}
		if quality and sensors.no_view_zenith(e):  # the view zenith angle: only the daily surface reflectance of MODIS
			quality = {k: v for k, v in quality.items() if k != 'view_zenith'}
		# never the filter of what it measures (the snow of the NDSI), as the Earth Engine app: the first one keeps it
		quality = dict(quality or {}, **{f: False for f in sensors.conflicts(e, quality)})
		spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality,
		                 collection=collection or None, where=source.get('where'),
		                 exclude_landcover=source.get('exclude_landcover'))
		variables.check_dates(spec, 'time series')
	except KeyError as e:
		raise ValueError(f'other_variable (the right axis): {e.args[0]}') from None
	except ValueError as e:
		raise ValueError(f'other_variable (the right axis): {e}') from None
	return spec


def _sensor_of(spec, sensor=None):
	"""The sensor of the variable of SPEC as the catalog names it (else SENSOR as given, or '')."""
	return variables.entry_of(spec)['sensor'] if variables.kind(spec) == 'catalog' else sensor or ''


def _warn_partial_sums(spec, step, metric):
	"""Warn of the steps of STEP whose total (METRIC: a sum, or the snow cover days), or mean SCF, has data in only a part
	of their days, and of the years or seasons cut by the period (coverage.partial_sums). The first days of the steps that the
	warnings name, whose points the charts draw as hollow diamonds (coverage.mark_partial)."""
	named = []
	if step != 'daily':  # (the days with images need Earth Engine)
		coverage.partial_sums(spec, timeseries.bins(spec, step), metric, step=step, named=named)
	return {a for a, _ in named}


def _left_out(spec, step, metric):
	"""The first days of the steps of STEP whose total (METRIC: a sum, or the snow cover days) has data in only a part of
	their days, and of the years or seasons that are not whole, in any METRIC, with the warning that they are left out, and the other warnings of coverage.partial_sums."""
	if step == 'daily':  # (the days with images need Earth Engine)
		return set()
	return {a for a, _ in coverage.partial_sums(spec, timeseries.bins(spec, step), metric, left_out=True, step=step)}


def _without(rows, left, spec, step):
	"""The ROWS of a series of SPEC without the value of the steps LEFT out (_left_out), of those with a gap of the
	collection nor of those whose sum has not all its images (coverage.mark_partial)."""
	return coverage.mark_partial(spec, rows, _steps_of(spec, step), left, left_out=True)


def _gaps(spec, region, steps, metric, left_out=True):
	"""The first days of STEPS ([(first day, day after the last)]) of METRIC of SPEC with a gap of the collection
	(coverage.thin) or without any image over REGION, with their warning (LEFT_OUT: see coverage.thin_warning), for a map,
	which has no rows with their images: a request to Earth Engine for the number of images of each one, for the variables
	of the catalog and the data by their ID whose calendar is known."""
	spec = variables.with_metric(spec, metric)
	variables.filled(spec, region, steps)  # quality landsat7 'fill': before the days with images of each step
	counts = None
	if not coverage.counts(spec) and not variables.is_static(spec) and variables.kind(spec) == 'catalog' or any(
			coverage.least_images(spec, a, b) for a, b in steps):
		counts = variables.step_counts(spec, region, steps)
	found = coverage.thin(spec, steps, counts)
	coverage.thin_warning(spec, found, left_out)
	left = {a for a, _ in found}
	_days_of_map(spec, region, [s for s in steps if s[0] not in left], left_out)
	return left


def _days_of_map(spec, region, steps, left_out):
	"""The warning of the years or seasons of STEPS of a map of SPEC over REGION with data on a part of their days
	(coverage.days_in_part), which the map takes (LEFT_OUT: coverage.DAYS_ADVICE)."""
	if not coverage.sees_days(spec, steps):
		return
	regions = region if isinstance(region, ee.FeatureCollection) else ee.FeatureCollection([ee.Feature(ee.Geometry(region), {'name': 'the region'})])
	seen = timeseries.days_seen(spec, regions, steps)
	rows = [{'region': n, 'date': a, 'value': 1, 'seen': days} for (n, a), days in seen.items()]
	coverage.days_in_part(spec, rows, steps, 'annual', left_out)


def _seen_in_part(spec, rows, step, min_coverage, stat, regions, left_out=True, steps=None, scale=None, common=False):
	"""(ROWS of a series of SPEC, partial_steps) without the value of the steps that see less than MIN_COVERAGE of their region
	(coverage.seen_in_part), or with it and only the warning (LEFT_OUT false: the time series). It also warns of the aerosols
	filter that only Landsat 8 and 9 have (coverage.aerosols_warning), and of the years and seasons with data on a part of their
	days (coverage.days_in_part, of the rows of a series with days). COMMON: the rows are those of common_pixels."""
	steps = _steps_of(spec, step) if steps is None else steps
	coverage.aerosols_warning(spec, rows, steps)  # before it takes any step out
	rows, part = coverage.seen_in_part(spec, rows, steps, step, min_coverage, stat, left_out, regions, scale=scale, common=common)
	rows, few = coverage.days_in_part(spec, rows, steps, step, left_out)  # the years with data on a part of their days keep their value
	return rows, part + [p for p in few if all((p['region'], p['step'], p.get('period')) != (q['region'], q['step'], q.get('period')) for q in part)]


def _common(spec, steps, reference, part_of, step):
	"""{'common': timeseries.common_reference} of the STEPS of STEP against those of the REFERENCE, without its steps of a part
	of their days (coverage.partial_sums), whose warning the analysis gives."""
	with coverage.collect(), coverage.silent():
		left = {a for a, _ in coverage.partial_sums(spec, reference, spec['metric'], left_out=True, step=step)}
	return {'common': timeseries.common_reference(spec, steps, [s for s in reference if s[0] not in left], part_of)}


def _steps_of(spec, step):
	"""The steps of STEP of SPEC, to name them in a warning; none for the days with images, which need Earth Engine."""
	return [] if step == 'daily' else timeseries.bins(spec, step)


@_cited
def time_series(region, variable=None, sensor=None, start=None, end=None, step='monthly', metric='mean', stat='mean',
                season=None, quality=None, scale=None, csv=None, chart=None, progress=None, doy=False,
                interannual=None, other_variable=None, other_sensor=None, ylim=None, other_ylim=None, min_coverage=None,
                ring=None, other_metric=None, other_collection=None, tide=None, **source):
	"""Time series of a variable over REGION (one or several features): a value per STEP ('daily', '16-day',
	'monthly', 'annual') and region, reduced in time with METRIC and over the region with STAT (mean, median, min,
	max, std or pN). Writes the table to CSV and the chart to CHART (PNG) if given. With DOY, the rows have also the
	year and the day of the year (1-366) of each step, and the chart has a line per year over the days of the year
	(a panel for each of the first 4 regions), to compare the years (phenology, snow seasons; as the day-of-year
	charts of geemap): not for an annual step. The snow cover days (metric days) are drawn with a bar per step (the
	key bars of the answer): with the step daily, a bar per day with images, the share of its clear pixels with snow
	(0 to 1 day).
	With DOY and INTERANNUAL (mean, median, min, max, std, cv or pN: see timeseries.over_years) or OTHER_VARIABLE, the
	seasonal profile instead: for each step of the year (each month, 16-day period or calendar day: see
	timeseries.doy_profile), INTERANNUAL (default median) of its values in the years of the period, a line per
	variable over the days of the year. OTHER_VARIABLE (and OTHER_SENSOR, default SENSOR, and OTHER_COLLECTION, when
	several collections have it: the NDWI of MODIS of Aqua, MODIS/061/MYD09A1) is a second variable of the catalog with
	dates, computed as the first one (region, period, season, step, metric, statistic, pixel filters,
	scale), drawn on a right axis (e.g. NDSI and NDVI), with OTHER_METRIC (default its only metric, as the SCD days or
	the SCF mean, or else the metric of the first one, if that one takes any; else mean). YLIM and OTHER_YLIM: (min, max) of the left and right y axes,
	only when given; else each axis goes from the minimum to the maximum of the values of its own variable. The CSV of
	the profile has its rows (timeseries.PROFILE_COLUMNS and PROFILE_META), not those of each year. MIN_COVERAGE (0 to
	1, e.g. 0.5): the steps whose valid pixels are less than that fraction of the pixels of the region have no value
	(clouds, shadow or snow over most of it). The rows (and the CSV) have the coverage of each step, that fraction (see
	timeseries); the chart draws hollow the points of those under half or low_coverage (timeseries.hollow), and as hollow diamonds those
	of the incomplete totals (partial). A warning names the steps with data on less than 0.8 of what the best step of
	their region sees, and those without any image over it, not with MIN_COVERAGE 0; the answer has them in partial_steps:
	[{region, step (first day), label, coverage, n_images, satellites (of Landsat and Sentinel-2), left_out}]. Another warning
	names the years and seasons with data on less than half of the days of the best one (coverage.days_in_part), also with
	low_coverage and in partial_steps, with data_from and data_to.
	Returns {'rows': [{region, date, value, n_pixels, n_images, coverage}] (with partial, 1, in those whose sum or snow
	cover days are incomplete: coverage.mark_partial; low_coverage, 1, in those that that warning names), 'csv', 'chart', 'scale', 'unit', 'ylabel', 'title',
	'n_steps', 'regions'}; with DOY also 'ylim' (YLIM, or None: from the data), and the rows have year and doy; with
	the profile also 'profile' ([{region, variable, part, doy, label, value, n_years}]), 'variables' (the names of
	the variables, as in the rows and the profile, e.g. ['NDSI Sentinel-2', 'NDVI Sentinel-2']), 'units' and 'scales'
	({name: unit or pixel size}), 'interannual', 'other_ylabel' (None without OTHER_VARIABLE) and 'other_ylim'
	(OTHER_YLIM, or None: from the data), and the rows of both variables, each with its 'variable' when there are
	two. RING (True or the options of monitoreo.control, e.g. {'gap': 150, 'width': 1500}): REGION is the affected area,
	and the series are those of the affected area, of its control ring (with its pixels matched by strata of elevation and aspect) and of
	their difference (region 'affected - control'); the answer has also 'ring' (see control_ring), not with doy.
	TIDE ('m2'; step annual, metric mean, Sentinel-2 or Landsat): the value of each year is the mean of its images after
	taking out of each one the cycle of 14.77 days that the main lunar tide has in images of the same hour, fitted to the daily
	values of all the years (see monitoreo.tides), in each region where it is found; the others are warned of. The rows have then
	value_images (the mean of the same images with their tide) and the n_images used, and the answer has 'tide' ([{region, n,
	years, r2, r2_out (in images left out of the fit), amplitude, spread, applied, reason}]) and 'tide_note' (in words)."""
	check_stat(stat)  # before Earth Engine
	tide = check_tide(tide, variable, sensor, step, metric, source, (start, end), season, quality, doy=doy, ring=ring, min_coverage=min_coverage)
	given = [k for k, v in zip(DOY_OPTIONS, (interannual, other_variable, other_sensor, other_metric, ylim, other_ylim,
	                                         other_collection))
	         if v is not None and v != '' and v != [] and v != ()]
	if given and not doy:
		raise ValueError(f"{', '.join(given)}: only for the chart by day of the year (doy)")
	if doy and step == 'annual':
		raise ValueError('a line per year over the days of the year (doy) needs a step shorter than a year: daily, '
		                 '16-day or monthly')
	other_variable = other_variable or None
	if not other_variable and {'other_sensor', 'other_ylim', 'other_metric', 'other_collection'} & set(given):
		raise ValueError('other_sensor, other_collection, other_metric and other_ylim are those of the variable of the '
		                 'right axis: give '
		                 'other_variable')
	if interannual not in (None, ''):
		interannual = timeseries.check_interannual(interannual)
	else:
		interannual = 'median' if other_variable else None
	ylim, other_ylim = check_ylim(ylim, 'ylim'), check_ylim(other_ylim, 'other_ylim')
	if ring and doy:
		raise ValueError('ring (the series of the affected area, its control and their difference) is not for the chart '
		                 'by day of the year (doy)')
	ring_info = None
	left_quality = quality
	if other_variable and sensors.view_zenith(quality) not in (None, 'off'):
		# the view zenith angle for the right axis only (the daily NDWI of MODIS beside another variable): one quality
		# for both, so the left one does without it when it cannot have it (as _other_spec)
		try:
			left = catalog.find(variable, sensor, source.get('collection') or None, source.get('ref'))
		except (KeyError, ValueError, TypeError):
			left = None
		if left is None or sensors.no_view_zenith(left):
			left_quality = {k: v for k, v in quality.items() if k != 'view_zenith'}
	if ring:
		control.check(ring)  # before Earth Engine
		checked = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=left_quality, **source)
		variables.check_step(checked, step, metric)
		variables.check_dates(checked, 'time series')
		burnt, own_where = region, source.get('where')
		region, ring_where, ring_info = _ring(region, ring, own_where, (start, end))
		source = dict(source, where=_where_list(own_where) + ring_where)
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=left_quality, **source)
	variables.check_step(spec, step, metric)  # the snow melt-out day: one per year, as the GPP, before Earth Engine
	variables.check_dates(spec, 'time series')
	if other_variable:  # its own metric: given, its only one (SCD days), that of the first one if it takes any, or mean
		other_metric = other_metric or only_metric(other_variable, other_sensor or sensor, other_collection or None) or (
			'mean' if only_metric(variable, sensor, source.get('collection')) else metric)
	other = _other_spec(other_variable, other_sensor or sensor, start, end, other_metric, season, quality, source,
	                    other_collection) if other_variable else None
	if other:  # the snow melt-out day on the right axis: one per year, refused before Earth Engine
		try:
			variables.check_step(other, step, other_metric)
		except ValueError as e:
			raise ValueError(f'other_variable (the right axis): {e}') from None
	names = [_series_name(spec)] + ([_series_name(other)] if other else [])
	if other and names[0] == names[1]:
		raise ValueError(f'other_variable (the right axis): {names[1]} is already the variable of the left axis')
	profiled = bool(doy and interannual)
	regions = areas.region(region)
	first_total = [0]

	def first_progress(done, total):  # the steps of both variables
		first_total[0] = total
		progress(done, 2 * total)

	# the steps with a value of a part of the region: a warning (coverage.seen_in_part), not with min_coverage 0; and those with data on few of their days
	warned = 0 if coverage.check_least(min_coverage)[0] is None else None
	min_coverage = timeseries.check_min_coverage(min_coverage)
	# the coverage of each step, also without a minimum: the points of those with data on less than half of the region,
	# and of those that the warning names, are hollow (timeseries.hollow)
	cover = {'min_coverage': min_coverage, 'coverage': True, 'days': True}
	part = _warn_partial_sums(spec, step, metric) if not tide else set()
	other_part = _warn_partial_sums(other, step, other_metric) if other else set()
	tidal = None
	if tide:
		rows, partial_steps, used_scale, tidal = _tide_rows(spec, regions, stat, scale, progress)
	else:
		rows, used_scale = timeseries.series(spec, regions, step, metric, stat, scale,
		                                     first_progress if progress and other else progress, **cover)
	other_rows, other_scale = timeseries.series(
		other, regions, step, other_metric, stat, scale,
		(lambda done, total: progress(first_total[0] + done, first_total[0] + total)) if progress else None,
		**cover) if other else ([], None)
	if not tide:
		rows = coverage.mark_partial(spec, rows, _steps_of(spec, step), part)  # partial: an incomplete total
	if other:
		other_rows = coverage.mark_partial(other, other_rows, _steps_of(other, step), other_part)
	if not tide:
		rows, partial_steps = _seen_in_part(spec, rows, step, warned, stat, regions, left_out=False, scale=used_scale)
	if other:
		other_rows, more = _seen_in_part(other, other_rows, step, warned, stat, regions, left_out=False, scale=other_scale)
		partial_steps = [dict(p, variable=names[0]) for p in partial_steps] + [dict(p, variable=names[1]) for p in more]
	if ring_info:  # the difference affected - control, a series more
		_check_ring(ring_info, ring, burnt, rows, spec, own_where, (start, end), step, metric, used_scale)
		rows = rows + control.difference_rows(rows)
	if doy:
		timeseries.with_doy(rows)
		timeseries.with_doy(other_rows)
	if other:
		for name, part in zip(names, (rows, other_rows)):
			for r in part:
				r['variable'] = name
		rows = sorted(rows + other_rows, key=lambda r: (r['region'], names.index(r['variable']), r['date']))
	unit = _unit(spec, stat, interannual if profiled else None)
	title = _title(spec, step, metric, stat) + (' | by day of the year' if doy else '') + tides.title(tidal)
	out = {'rows': rows, 'csv': None, 'chart': None, 'scale': used_scale, 'unit': unit,
	       'ylabel': _ylabel(spec, stat, interannual if profiled else None), 'title': title,
	       'n_steps': len({r['date'] for r in rows}), 'regions': sorted({r['region'] for r in rows}),
	       # the snow cover days (metric days) are drawn with a bar per step, by date (not by day of the year)
	       'bars': not doy and not profiled and composite.is_days(spec.get('metric')), 'step': step, **_own_season(spec)}
	if partial_steps:
		out['partial_steps'] = partial_steps
	if tide:
		out.update(tide=tidal, tide_note=tides.note(tidal), _methods=['tide'])
	if doy:
		out['ylim'] = ylim
	if ring_info:
		out['ring'] = dict(ring_info, where=source['where'])
	if profiled:
		units, scales = {names[0]: unit}, {names[0]: used_scale}
		out.update(profile=timeseries.doy_profile(rows, spec, step, interannual, names[0]), variables=names,
		           units=units, scales=scales, interannual=interannual, other_ylabel=None, other_ylim=None,
		           title=_title(spec, step, metric, stat, ' and '.join(names))
		           + f' | {interannual} of the years by day of the year')
		if other:
			units[names[1]], scales[names[1]] = _unit(other, stat, interannual), other_scale
			out['other_ylabel'] = _ylabel(other, stat, interannual)
			out['other_ylim'] = other_ylim
			for k, name, of in (('ylabel', names[0], spec), ('other_ylabel', names[1], other)):
				label, short = out[k], _axis_name(of)  # two axes: each says its variable, with its sensor
				if label == short or label.startswith(f'{short} ['):
					bare = variables.kind(of) != 'catalog' or not variables.entry_of(of).get('axis')
					out[k] = name + label[len(short):] if bare else label
				else:  # of a coefficient of variation
					out[k] = f'{name} {label}'
	if csv and profiled:  # the profile, what the chart shows
		sensors_of = {names[0]: _sensor_of(spec, sensor)}
		if other:
			sensors_of[names[1]] = _sensor_of(other)
		metrics_of = {names[0]: metric, **({names[1]: other_metric} if other else {})}
		table = [dict(r, sensor=sensors_of[r['variable']], step=step, metric=metrics_of[r['variable']], stat=stat,
		              interannual=interannual,
		              unit=catalog.udunits(out['units'][r['variable']]), scale_m=out['scales'][r['variable']])
		         for r in out['profile']]
		out['csv'] = timeseries.write_csv(table, csv, {}, timeseries.PROFILE_COLUMNS + timeseries.PROFILE_META)
	elif csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '',
		        'step': step, 'metric': metric, 'stat': stat, 'unit': catalog.udunits(unit), 'scale_m': used_scale}
		if min_coverage is not None:
			meta['min_coverage'] = min_coverage
		if tide:
			rows_csv, meta = tides.columns(rows, tidal), dict(meta, tide=tide)
		out['csv'] = timeseries.write_csv(rows_csv if tide else rows, csv, meta, timeseries.COLUMNS + ['coverage'] +
		                                  (list(tides.COLUMNS) if tide else []) +
		                                  (['year', 'doy'] if doy else []) +
		                                  [k for k in ('partial', 'low_coverage') if any(r.get(k) for r in rows)])
	if chart and rows:
		try:
			if profiled:
				charts.doy_profile_png(out['profile'], chart, out['title'], out['ylabel'] or None,
				                       out['other_ylabel'] or None, out['ylim'], out['other_ylim'], source=coverage.source())
			elif doy:
				charts.doy_png(rows, chart, title=title, ylabel=out['ylabel'] or None, ylim=out['ylim'],
				               source=coverage.source())
			else:
				charts.time_series_png(rows, chart, title=title, ylabel=out['ylabel'] or None, source=coverage.source(),
				                       bars=out['bars'], season=composite.season_of(step, spec.get('season')), step=step)
			out['chart'] = chart
		except ImportError:  # no matplotlib: the table and the CSV are still there
			pass
	return out


@_cited
def time_series_to_drive(region, variable=None, sensor=None, start=None, end=None, step='monthly', metric='mean',
                         stat='mean', season=None, quality=None, scale=None, folder='MonitorEO', name=None,
                         min_coverage=None, **source):
	"""Export the time series to a CSV file in FOLDER of Google Drive (for long series or many regions); with
	MIN_COVERAGE, without the values of the steps below it (see time_series).
	Returns {'operation', 'file', 'folder'}."""
	check_stat(stat)  # before Earth Engine
	need_own_account()
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_step(spec, step, metric)  # the snow melt-out day: one per year, as the GPP, before Earth Engine
	variables.check_dates(spec, 'time series')
	_warn_partial_sums(spec, step, metric)
	coverage.filtered_warning(spec)
	regions = areas.region(region)
	min_coverage = timeseries.check_min_coverage(min_coverage)
	table = timeseries.table(spec, regions, step, metric, stat, scale, min_coverage=min_coverage, coverage=True)
	name = _slug(name or f"{_what(variable, sensor, source)}_{step}_{metric}_{start}_{end}")
	task = ee.batch.Export.table.toDrive(collection=table, description=name[:100], folder=folder, fileNamePrefix=name,
	                                     fileFormat='CSV',
	                                     selectors=timeseries.COLUMNS + ['coverage'] +
	                                     (['observed'] if variables.filtered_sum(spec) else []))
	task.start()
	return {'operation': task.operation_name or f'projects/{_project}/operations/{task.id}', 'file': name + '.csv',
	        'folder': folder}


IMAGE_COUNT_COLUMNS = ['region', 'date', 'n_images', 'observations', 'observations_all', 'coverage', 'n_pixels']


def _over_all(observations, cover):
	"""The mean of the valid observations over every pixel of the region, those without any too (0): the mean OBSERVATIONS of
	those with data times their fraction COVER; None if it is not known."""
	if cover is None:
		return None
	return 0 if not cover else None if observations is None else round(observations * cover, 6)


@_cited
def image_count(region, variable=None, sensor=None, start=None, end=None, step='annual', season=None, quality=None,
                scale=None, csv=None, chart=None, progress=None, **source):
	"""The images and the valid observations of a variable over REGION in each STEP ('daily', '16-day', 'monthly',
	'annual') of its period (and SEASON), after the pixel filters of QUALITY (clouds, shadows, water, snow...): to
	choose a period before analysing it (e.g. the summers of Landsat 5 in the 1990s) or to tell apart the steps with few
	clear images. For each step and feature of the region: n_images, the images of the step over the region (as in
	the time series); observations, the mean over the pixels of the region with data of their valid observations in the
	step (images with a value on the pixel: the metric count of the time series, with the statistic mean);
	observations_all, their mean over all the pixels of the region, 0 in those without any (observations x coverage):
	when few pixels have data, observations alone looks like plenty; coverage, the fraction of the pixels of the region with at least one (those that where and exclude_landcover keep; see
	timeseries); and n_pixels, those pixels. Writes the table to CSV and a chart of the observations to CHART (PNG; of
	the coverage when no step has more than one observation per pixel, as in composites of 16 days).
	Returns {'rows': [{region, date, n_images, observations, observations_all, coverage, n_pixels}], 'summary': [{region,
	n_steps, n_images, steps_without_data, observations_min, observations_median, coverage_min}], 'csv', 'chart', 'scale',
	'title', 'n_steps', 'regions'}."""
	spec = make_spec(variable, sensor, start, end, metric='count', season=season, quality=quality, **source)
	variables.check_dates(spec, 'image count')
	variables.check_step(spec, step)  # one image per year (GPP, NPP), before Earth Engine
	regions = areas.region(region)
	rows, used_scale = timeseries.series(spec, regions, step, 'count', 'mean', scale, progress, coverage=True)
	out_rows = [{'region': r['region'], 'date': r['date'], 'n_images': r.get('n_images'),
	             'observations': r.get('value'),
	             'observations_all': _over_all(r.get('value'), r.get('coverage')), 'coverage': r.get('coverage'), 'n_pixels': r.get('n_pixels')}
	            for r in rows]
	summary = []
	for name in sorted({r['region'] for r in out_rows}):
		part = [r for r in out_rows if r['region'] == name]
		obs = sorted(r['observations'] or 0 for r in part)
		summary.append({'region': name, 'n_steps': len(part), 'n_images': sum(r['n_images'] or 0 for r in part),
		                'steps_without_data': sum(1 for r in part if not r['observations']),
		                'observations_min': obs[0] if obs else None,
		                'observations_median': obs[len(obs) // 2] if obs else None,
		                'coverage_min': min((r['coverage'] or 0 for r in part), default=None)})
	what = _filtered(spec)
	title = f"Images and valid observations of {what} | {step}, {spec['period'][0]} / {spec['period'][1]}" \
	        f"{_season_text(spec)}"
	out = {'rows': out_rows, 'summary': summary, 'csv': None, 'chart': None, 'scale': used_scale, 'title': title,
	       'n_steps': len({r['date'] for r in out_rows}), 'regions': [s['region'] for s in summary], 'step': step,
	       **_own_season(spec)}
	if csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '', 'step': step, 'scale_m': used_scale}
		out['csv'] = timeseries.write_csv(out_rows, csv, meta, IMAGE_COUNT_COLUMNS)
	if chart and out_rows:
		try:
			# at most one observation per pixel in every step (composites of 16 days or a month, or sparse data): the
			# observations would be all 1, so the bars are the coverage
			sparse = all(r['observations'] is None or r['observations'] <= 1 for r in out_rows)
			drawn = [dict(r, value=r['coverage' if sparse else 'observations']) for r in out_rows]
			ylabel = 'Pixels with a valid value (fraction)' if sparse else 'Valid observations per pixel with data'
			charts.time_series_png(drawn, chart, title=title, ylabel=ylabel,
			                       source=coverage.source(), bars=True, season=composite.season_of(step, spec.get('season')),
			                       step=step)
			out['chart'] = chart
		except ImportError:  # no matplotlib: the table and the CSV are still there
			pass
	return out


CONTROL_TYPES = {'region': str, 'ha': float, 'gap_m': float, 'width_m': float, 'match': str}


def _where_list(where):
	"""The conditions of WHERE as a list: a single condition (a dictionary) is a list of one."""
	return [where] if isinstance(where, dict) else list(where or [])


def _polygons(geometry):
	"""GEOMETRY (GeoJSON) without what is not a polygon: a GeometryCollection that an intersection or a difference left
	with lines or points on shared edges becomes the MultiPolygon of its polygons."""
	if not geometry or geometry.get('type') != 'GeometryCollection':
		return geometry
	coords = []
	for g in geometry.get('geometries') or []:
		if g.get('type') == 'Polygon':
			coords.append(g['coordinates'])
		elif g.get('type') == 'MultiPolygon':
			coords += g['coordinates']
	return {'type': 'MultiPolygon', 'coordinates': coords}


def _ring(region, ring, analysis_where=None, period=None):
	"""The affected area of REGION (the union of its features) and its control ring (monitoreo.control) with the options
	RING: (the region of both, {'geojson': a FeatureCollection of 'affected' and 'control'}, the conditions of where that
	match their pixels, {'gap', 'width', 'ha': {affected, control}, 'match': {variable: [p5, p95]}, 'balance':
	{covariate: {affected, control, smd}}, 'fires', 'excluded'}). The balance (control.balance) is that of the pixels kept
	by the conditions that match them and by ANALYSIS_WHERE (those of the analysis, with its PERIOD (start, end) where they
	have none), with a ControlBalanceWarning for an |SMD| above control.SMD_LIMIT. When REGION is a burnt area of EFFIS,
	'fires' are the other ones of the PERIOD (without it, of any year) inside the ring, [{effis_id, firedate, area_ha}],
	and 'excluded' those that exclude 'effis' left out of it, with a ControlFiresWarning. ValueError if the ring is
	empty."""
	opts = control.check(ring)
	own = _effis_ids(region)
	auto = opts['exclude'] == control.EFFIS
	if auto and not own:
		raise ValueError('ring: exclude "effis" needs the affected area as a burnt area of EFFIS ({"effis_id": ID}); for '
		                 'another region, give in exclude the region of the other fires (find_burnt_areas finds them)')
	fires = {'fires': [], 'excluded': []}
	fc, feats, ha = _zones(region, dict(opts, exclude=None) if auto else opts)
	if own:
		notes = []
		found = _other_fires(next((f['geometry'] for f in feats if f['properties']['name'] == 'control'), None),
		                     own + _effis_ids(opts['exclude']), period, notes)
		out = bool(found and auto and _fires_ready(found))  # else the ring keeps them, and the warning says so
		if out:
			opts = dict(opts, exclude={'effis_id': [f['effis_id'] for f in found]})
			fc, feats, ha = _zones(region, opts)
		fires['excluded' if out else 'fires'] = found or []
		if auto and not out:
			opts = dict(opts, exclude=None)
		text = control.fires_text(fires['fires'], fires['excluded'], opts['exclude'],
		                          'of the period' if period and any(period) else 'of any year')
		if text:
			coverage._warn(text, coverage.ControlFiresWarning)
		text = control.effis_since_text((period or (None,))[0], max((n['since'] for n in notes), default=None)) \
			if found is not None else None
		if text:
			coverage._warn(text, coverage.ControlFiresWarning)
	gj = {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': {'name': f['properties']['name']}, 'geometry': _polygons(f['geometry'])}
		for f in feats]}
	where, matched, strata, kept, texts = _matched(region, fc, opts, analysis_where, period)
	for text in texts:
		coverage._warn(text, coverage.ControlBalanceWarning)
	bal, off = control.balance(_balance_stats(fc, kept))
	if off:
		coverage._warn('the pixels of the control ring differ from those of the affected area in '
		               + ', '.join(f"{k.lower()} (SMD {bal[k]['smd']:+.2f}: mean {_g(bal[k]['affected'])} against "
		                           f"{_g(bal[k]['control'])})" for k in off)
		               + f': an |SMD| above {control.SMD_LIMIT:g} is an imbalance that the difference affected - control '
		               'may carry; try another width of the ring, add conditions of where (a land cover, the slope) or give another '
		               'control', coverage.ControlBalanceWarning)
	return {'geojson': gj, 'name_field': 'name'}, where, {'gap': opts['gap'], 'width': opts['width'], 'ha': ha,
	                                                     'match': matched, 'balance': bal, **fires,
	                                                     **({'strata': strata} if strata else {})}


class EmptyRing(ValueError):
	"""A control ring without any land."""


def _fires_ready(found):
	"""Whether the perimeters of the burnt areas FOUND (_other_fires) can be had, before they are left out of the ring: they
	come from another server of EFFIS than their search, one by one; else a ControlFiresWarning."""
	try:
		areas.region({'effis_id': [f['effis_id'] for f in found]})
	except Exception as e:  # never the end of the analysis
		coverage._warn(f'EFFIS did not give the perimeters of the other fires ({str(e)[:200]}): they were not left out of the '
		               'control ring', coverage.ControlFiresWarning)
		return False
	return True


def _zones(region, opts):
	"""(the ee.FeatureCollection of the affected area REGION and its ring with OPTS (control.zones), its features from
	Earth Engine, their hectares {affected, control}); ValueError if the ring is empty."""
	fc = control.zones(areas.region(region), opts, areas.region(opts['exclude']) if opts['exclude'] else None,
	                   areas.region(opts['within']) if opts['within'] else None)
	feats = timeseries.get_info(fc.map(lambda f: f.set('ha', f.geometry().area(control.MAX_ERROR).divide(1e4))))['features']
	ha = {f['properties']['name']: f['properties'].get('ha') or 0.0 for f in feats}
	if not ha.get('control'):
		raise EmptyRing('the control ring is empty: give a larger width, a smaller gap, or fewer areas in exclude or a '
		                 'larger within')
	return fc, feats, ha


def _effis_ids(region):
	"""The ids of REGION when it is a burnt area of EFFIS ({'effis_id': ID or a list}), else []."""
	from . import perimeters
	if not isinstance(region, dict) or region.get('effis_id') is None:
		return []
	return perimeters._ids(region['effis_id'])


def _other_fires(geometry, known, period=None, notes=None):
	"""The burnt areas of EFFIS that touch GEOMETRY (GeoJSON, the control ring) and began in PERIOD ((start, end); None: any
	year), without those of the ids KNOWN: [{effis_id, firedate, area_ha}], the largest first; None, with a
	ControlFiresWarning, when EFFIS does not answer: the ring is computed anyway. NOTES gets the years that could not be
	searched (perimeters.find_burnt_areas)."""
	from . import perimeters
	geometry = _polygons(geometry)
	if not geometry:
		return []
	polygons = geometry['coordinates'] if geometry['type'] == 'MultiPolygon' else [geometry['coordinates']]
	points = [p for polygon in polygons for p in polygon[0]]
	bounds = [min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)]
	start, end = [str(x)[:10] if x else None for x in (period or (None, None))]
	try:
		found = perimeters.find_burnt_areas(bounds, geometry, None, start, end, None, 1000, notes=notes)
	except Exception as e:  # anything the network, the answer of EFFIS or GDAL do: never the end of the analysis
		coverage._warn(f'EFFIS did not answer ({str(e)[:200]}): it is not known whether other fires are inside the control '
		               'ring, and none was looked for to leave it out; look at them with find_burnt_areas', coverage.ControlFiresWarning)
		return None
	return [{k: f[k] for k in ('effis_id', 'firedate', 'area_ha')} for f in found if f['effis_id'] not in known]


def _matched(region, fc, opts, analysis_where=None, period=None):
	"""What matches the pixels of the two areas FC (control.zones) of the affected area REGION with the options OPTS
	(control.check): (the conditions of where, {variable: [p5, p95]} of match, the summary of the strata or None, those
	conditions with the ones of the analysis (ANALYSIS_WHERE, in its PERIOD), the texts of the warnings). It warns of
	nothing itself: _better_ring tries rings in threads."""
	affected = fc.filter(ee.Filter.eq('name', 'affected')).geometry()
	where, matched = [], {}
	for name in opts['match']:
		spec = make_spec(name, control.MATCH[name])
		img = variables.image(spec, affected, 30)
		red = ee.Reducer.percentile(list(control.PERCENTILES))
		got = timeseries.get_info(img.reduceRegion(red, affected, 30, maxPixels=1e13, tileScale=4)) or {}
		lo, hi = (got.get(f'value_p{p}') for p in control.PERCENTILES)
		if lo is None or hi is None:
			continue
		matched[name] = [lo, hi]
		where.append({'variable': name, 'sensor': control.MATCH[name], 'min': lo, 'max': hi})
	kept = _where_list(analysis_where) + where
	if period and period[0]:
		kept = variables.pin_where(kept, *period)
	strata, texts = None, []
	if opts['strata']:
		condition, strata, texts = _strata(region, fc, kept, opts['strata'])
		where.append(condition)
		kept = kept + [condition]
	return where, matched, strata, kept, texts


def _strata(region, fc, where, opts):
	"""(the condition of where of the strata of elevation and aspect of the control ring FC (monitoreo.control), the
	summary of the matching: {'elevation_step', 'aspect_classes', 'strata' (kept), 'strata_affected', 'dropped_share'
	(of the affected pixels), 'control_kept' (pixels, expected), 'control_share'}, the texts of its warnings) from the
	pixels of both areas kept by WHERE, at 30 m; REGION: the affected area as given. The warnings: the strata leave out
	more than control.MAX_DROP of the affected pixels, or keep fewer than control.MIN_CONTROL control pixels."""
	step, classes = opts['elevation_step'], opts['aspect_classes']
	geom = fc.geometry()
	elev = variables.image(make_spec('ELEVATION', 'Copernicus'), geom, 30)
	aspect = variables.image(make_spec('ASPECT', 'Copernicus'), geom, 30)
	m = variables.mask(make_spec('ELEVATION', 'Copernicus', where=where), geom, 30) if where else None
	if m is not None:
		elev = elev.updateMask(m)
	low = timeseries.get_info(elev.reduceRegion(ee.Reducer.min(), geom, 30, maxPixels=1e13, tileScale=4)) or {}
	low = next(iter(low.values()), None)
	if low is None:
		raise ValueError('the control ring and the affected area have no pixel with an elevation (with the conditions of '
		                 'where): no strata to match')
	base = math.floor(low / step) * step
	codes = control.strata_codes(elev, aspect, base, step, classes)
	hist = timeseries.get_info(codes.reduceRegions(fc, ee.Reducer.frequencyHistogram(), 30, tileScale=4))['features']
	counts = {f['properties']['name']: {int(float(k)): v for k, v in (f['properties'].get('histogram') or {}).items()}
	          for f in hist}
	keep, info = control.fractions(counts.get('affected') or {}, counts.get('control') or {})
	condition = control.strata_condition(region, base, step, classes, keep)
	summary = {'elevation_step': step, 'aspect_classes': classes, **info}
	texts = []
	if info['dropped_share'] > control.MAX_DROP:
		texts.append(f"{100 * info['dropped_share']:.0f} % of the pixels of the affected area are in strata of "
		             'elevation and aspect without pixels in the control ring, and are left out of the comparison: '
		             'widen the ring (width), or give strata with a larger elevation_step or fewer aspect_classes')
	if info['control_kept'] < control.MIN_CONTROL:
		texts.append(f"the strata keep {info['control_kept']:.0f} pixels of 30 m of the control ring (fewer than "
		             f'{control.MIN_CONTROL}): its series is noisy; widen the ring, or give strata with a larger '
		             'elevation_step or fewer aspect_classes')
	return condition, summary, texts


def _control_pixels(info, n, scale, better):
	"""Check the N pixels of SCALE m with data of the control ring of INFO (_ring, which gets 'pixels' and 'scale'):
	ValueError without any, and ControlPixelsWarnings for fewer than control.MIN_PIXELS and for a gap smaller than the
	pixel. BETTER() finds a wider ring for the text (_better_ring), only when it is needed. False when no width has enough
	of them: the advice to widen the ring or its gap is then of no use."""
	info.update(pixels=n, scale=scale)
	if n < control.MIN_PIXELS:
		wider = better()
		text = control.pixels_text(n, scale, info['gap'], info['width'], wider)
		if not n:
			raise ValueError(text)
		coverage._warn(text, coverage.ControlPixelsWarning)
		if wider is None:
			return False
	text = control.gap_warning(info['gap'], scale)
	if text:
		coverage._warn(text, coverage.ControlPixelsWarning)
	return True


def _data_count(n, scale, native):
	"""N pixels of SCALE m as pixels of the data of NATIVE m, when SCALE is finer: repeated, they are not more values."""
	return timeseries.data_pixels(n, native, scale) if native and scale and scale < native else n


def _count_areas(spec, fc, metric, scale, span):
	"""[{region, n_pixels}]: the pixels of SCALE m of the areas FC with data of SPEC in the step SPAN ((first day, day after
	the last))."""
	got = timeseries.table(spec, fc, 'annual', metric, 'mean', scale, [span])
	return [f['properties'] for f in timeseries.get_info(got)['features']]


def _count_grid(spec, fc, metric, grid, res, spans):
	"""[{region, n_pixels}] of the areas FC, as _count_areas, on the pixels of GRID (RES m) whose centre they hold, those of the
	map of recovery_map: a row per area and step of SPANS (the years of its reference)."""
	spec = variables.with_metric(spec, metric)
	col = variables.collection(spec, fc.geometry(), res)
	img = ee.Image.cat([variables.step_image(spec, col, a, b).rename(f'n{i}') for i, (a, b) in enumerate(spans)])
	if len(spans) == 1:  # a single band would be called count
		img = img.addBands(img.rename('n1'))
	x, res_x, _, y, _, res_y = grid.geotransform
	got = timeseries.get_info(img.reduceRegions(fc, ee.Reducer.count().unweighted(), None, grid.crs,
	                                            [res_x, 0, x, 0, res_y, y], 4))['features']
	return [{'region': f['properties'].get('name'), 'n_pixels': v} for f in got for k, v in f['properties'].items()
	        if re.fullmatch(r'n\d+', k)]


BETTER_SECONDS = 90  # of the search of a wider ring: only the text of a warning depends on it


def _better_ring(region, info, ring, analysis_where, period, scale, count):
	"""The narrowest ring of control.WIDTHS, wider than that of INFO (_ring, with the options RING) around the affected area
	REGION, with at least control.MIN_PIXELS pixels of SCALE m of the control with data (with the conditions ANALYSIS_WHERE,
	in its PERIOD): {'gap', 'width', 'pixels'}; None if none has; control.UNKNOWN if some could not be tried, in
	BETTER_SECONDS or for an error (never the end of an analysis that is already computed). Its gap is at least the pixel.
	COUNT(areas, conditions of the ring): its pixels in Earth Engine, matched first, three rings at a time, without the
	fires already left out and without trying those whose whole land is less than MIN_PIXELS pixels."""
	from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
	gap = max(info['gap'], math.ceil(scale / 50) * 50 if scale > info['gap'] else 0)
	opts = control.check(ring)
	if opts['exclude'] == control.EFFIS:
		opts['exclude'] = {'effis_id': [f['effis_id'] for f in info['excluded']]} if info['excluded'] else None
	widths = [w for w in control.WIDTHS if w > info['width']]
	if not widths:
		return control.UNKNOWN
	until = time.monotonic() + BETTER_SECONDS

	def tried(width):
		if time.monotonic() > until:
			return None
		mine = dict(opts, gap=gap, width=float(width))
		try:
			fc, _, ha = _zones(region, mine)
			if ha['control'] * 1e4 < control.MIN_PIXELS * scale ** 2:
				return 0
			return count(fc, _matched(region, fc, mine, analysis_where, period)[0])
		except EmptyRing:
			return 0
		except Exception:  # the network, or too big for Earth Engine: not known
			return None
	pool, known = ThreadPoolExecutor(3), True
	try:
		for k in range(0, len(widths), 3):
			futures = [pool.submit(tried, w) for w in widths[k:k + 3]]
			for width, future in zip(widths[k:k + 3], futures):
				try:
					n = future.result(max(until - time.monotonic(), 0.01))
				except FutureTimeout:
					return control.UNKNOWN
				if n is None:
					known = False
				elif n >= control.MIN_PIXELS:
					return {'gap': gap, 'width': float(width), 'pixels': n}
	finally:
		pool.shutdown(wait=False, cancel_futures=True)  # those that go on are not waited for
	return None if known else control.UNKNOWN


def _check_ring(info, ring, region, rows, spec, analysis_where, period, step, metric, scale):
	"""The checks of the control ring INFO (_ring) of the affected area REGION with the options RING once its series
	ROWS (of SPEC, by STEP and METRIC, at SCALE) are computed: its pixels at that scale, or at that of the data if it is
	coarser (_control_pixels), and the strata (_strata_scale)."""
	native = variables.native_scale(spec)
	pixel = max(scale, native or 0)

	def better():
		best = max(rows, key=lambda r: r.get('n_pixels') or 0, default=None)  # the step with the most data
		try:
			spans = timeseries.bins(spec, step, areas.region(region).geometry())
		except Exception:  # as in _better_ring
			return control.UNKNOWN
		span = next((s for s in spans if best and str(s[0])[:10] == str(best['date'])[:10]), spans[0] if spans else None)
		return _better_ring(region, info, ring, analysis_where, period, pixel, lambda fc, where: _data_count(control.pixels(
			_count_areas(dict(spec, where=_where_list(analysis_where) + where), fc, metric, scale, span)), scale, native))
	useful = True
	if any(r.get('n_pixels') for r in rows):  # without data in either area, the ring is not the problem
		useful = _control_pixels(info, _data_count(control.pixels(rows), scale, native), pixel, better)
	if useful:
		_strata_scale(info, pixel, native)


STRATA_SCALE = 60  # m: coarser pixels of the analysis than those of the matching (30 m), a warning


def _strata_scale(info, scale, native=None):
	"""A ControlBalanceWarning when the series of a ring matched by strata (INFO of _ring) were computed at a SCALE
	(m) coarser than STRATA_SCALE: the strata and the balance are those of the pixels of 30 m, and a coarse pixel mixes
	elevations and aspects, so that both areas may differ more than the balance says. A scale of 30 m helps only data of
	NATIVE pixels (m) that fine; with coarser ones (MODIS), a wider ring."""
	if info and info.get('strata') and scale and scale > STRATA_SCALE:
		if native and native > STRATA_SCALE:
			advice = ('widen the ring (width), so that more pixels average those differences, or use a variable of a sensor '
			          'of finer pixels (Sentinel-2, Landsat) if there is one: a finer scale does not help, as the data are '
			          f'of {native:g} m')
		else:
			advice = 'give a scale of 30 m or a sensor of finer pixels (Sentinel-2, Landsat) to keep the matching'
		coverage._warn(f'the control ring was matched by strata of elevation and aspect on pixels of 30 m, and its series '
		               f'were computed at {scale:g} m: a pixel of {scale:g} m mixes several elevations and aspects, so that '
		               f'the balance of both areas at that scale may be worse than its SMD at 30 m; {advice}',
		               coverage.ControlBalanceWarning)


def _g(x):
	"""X with 4 significant digits, for the warnings."""
	return 'no value' if x is None else f'{x:.4g}'


def _balance_stats(fc, where):
	"""{name of the area of FC: {'<covariate>_mean', '<covariate>_variance'}} of the covariates of control.BALANCE at
	30 m on the pixels kept by the conditions WHERE (NORTHNESS: the cosine of the aspect)."""
	geom = fc.geometry()
	bands = []
	for name, sensor in control.BALANCE.items():
		if name == 'NORTHNESS':
			bands.append(variables.image(make_spec('ASPECT', sensor), geom, 30).multiply(math.pi / 180).cos().rename(name))
		else:
			bands.append(variables.image(make_spec(name, sensor), geom, 30).rename(name))
	img = ee.Image.cat(bands)
	if where:
		m = variables.mask(make_spec('ELEVATION', 'Copernicus', where=where), geom, 30)
		if m is not None:
			img = img.updateMask(m)
	red = ee.Reducer.mean().combine(ee.Reducer.variance(), sharedInputs=True)
	got = timeseries.get_info(img.reduceRegions(fc, red, 30, tileScale=4))['features']
	return {f['properties']['name']: f['properties'] for f in got}


@_cited
def control_ring(region, gap=control.DEFAULTS['gap'], width=control.DEFAULTS['width'], exclude=None, within=None,
                 match=None, path=None, strata=True):
	"""The control area of a disturbance over REGION (its affected area: a perimeter, a burned area...): a ring from GAP
	to GAP + WIDTH metres around it, without the land within GAP of EXCLUDE (a region: other fires or disturbances; or
	'effis', with REGION a burnt area of EFFIS: every other one in the ring) and
	only inside WITHIN (a region, e.g. the protected area), with the conditions of where that match the pixels of both
	by strata of elevation and aspect (STRATA: true, the default, of 100 m and 8 sectors, or {'elevation_step',
	'aspect_classes'}: the control pixels of each stratum kept at random in its share of the affected area, a coarsened
	exact matching; false: none) and by MATCH (between its percentiles 5 and 95 in the affected area; default none with
	strata, ['ELEVATION'] without them); see monitoreo.control.
	Writes both areas to PATH (a vector file, .gpkg, .geojson or .shp: the fields region, ha, gap_m, width_m and match),
	to use as the region of the analyses with the where of the answer ({'file': PATH, 'name_field': 'region'}). Returns
	{'region' (the two areas as a region of the tools, GeoJSON), 'where', 'ha': {affected, control}, 'match': {variable:
	[p5, p95]}, 'strata': {elevation_step, aspect_classes, strata, strata_affected, dropped_share, control_kept,
	control_share} (with strata), 'balance': {covariate: {affected, control, smd}} (the standardized mean differences of
	elevation, slope and northness of the matched pixels of both areas, control.balance: a ControlBalanceWarning above
	control.SMD_LIMIT), 'fires' and 'excluded' (with REGION a burnt area of EFFIS: the other ones, of any year, inside the
	ring and those that exclude 'effis' left out, [{effis_id, firedate, area_ha}], with a ControlFiresWarning), 'gap',
	'width', 'file'}. The analyses with ring look only for the fires of their period, and count the pixels of the ring at
	their scale (a ring of few pixels of MODIS is a warning, without any an error)."""
	if path:
		areas.vector_driver(path)
	ring = {'gap': gap, 'width': width, 'exclude': exclude, 'within': within, 'strata': strata,
	        **({'match': match} if match is not None else {})}
	reg, where, info = _ring(region, ring)
	out = dict(info, region=reg, where=where, file=None,
	           title=f"Control ring of {info['width']:g} m at {info['gap']:g} m of the affected area")
	if path:
		text = '; '.join([f'{k} {v[0]:g} to {v[1]:g}' for k, v in info['match'].items()]
		                 + ([f"strata of {info['strata']['elevation_step']:g} m and {info['strata']['aspect_classes']} "
		                     'sectors of aspect'] if info.get('strata') else []))
		rows = [{'region': f['properties']['name'], 'ha': info['ha'].get(f['properties']['name']), 'gap_m': info['gap'],
		         'width_m': info['width'], 'match': text, 'geometry': f['geometry']} for f in reg['geojson']['features']]
		out['file'] = areas.save_polygons(rows, path, 'zones', CONTROL_TYPES)
	return out


def _read_stack(path, nodata=NODATA):
	"""The bands of the GeoTIFF PATH as an array bands x rows x columns, NaN where NODATA, and its geotransform and
	projection."""
	from osgeo import gdal
	import numpy as np
	gdal.UseExceptions()
	ds = gdal.Open(path)
	arr = ds.ReadAsArray().astype(float)
	if arr.ndim == 2:
		arr = arr[None]
	arr[arr == nodata] = np.nan
	out = arr, ds.GetGeoTransform(), ds.GetProjection()
	ds = None
	return out


def _write_bands(path, bands, geotransform, projection, metadata=None, nodata=NODATA):
	"""Write BANDS ({name: array rows x columns, NaN without value}) to the float32 GeoTIFF PATH (NoData NODATA), each
	band named as its key."""
	from osgeo import gdal
	import numpy as np
	gdal.UseExceptions()
	names = list(bands)
	rows, cols = bands[names[0]].shape
	ds = gdal.GetDriverByName('GTiff').Create(path, cols, rows, len(names), gdal.GDT_Float32,
	                                          ['COMPRESS=DEFLATE', 'PREDICTOR=3', 'TILED=YES'])
	ds.SetGeoTransform(geotransform)
	ds.SetProjection(projection)
	for i, name in enumerate(names, 1):
		b = ds.GetRasterBand(i)
		b.SetDescription(name)
		b.SetNoDataValue(nodata)
		b.WriteArray(np.where(np.isfinite(bands[name]), bands[name], nodata).astype('float32'))
	if metadata:
		ds.SetMetadata(metadata)
	ds = None
	return path


YEARS_PER_REQUEST = 4  # yearly composites in each request of recovery_map
RECOVERY_MAP_PIXELS = 1_000_000  # pixels of its grid at most: bigger pixels beyond (the download of every year)
BLIND_SHARE = 0.05  # recovery_map warns of this share of its pixels without a reference that tells a recovery
RECOVERY_FEW_YEARS = 5  # recovery_map and recovery_metrics warn of a reference of fewer years
# the share of the years of a pixel without any change inside the median ± MAD of its reference of n years (independent
# normal values; 200 000 series simulated): with so few, the RRT of a pixel is partly chance
RECOVERY_COVERAGE = {1: 0.0, 2: 0.33, 3: 0.28, 4: 0.33, 5: 0.36, 10: 0.43, 20: 0.46}


def _short_reference(years, step=None, control=False, placebo=False):
	"""The text of the warning of a reference of YEARS years (fewer than RECOVERY_FEW_YEARS): of recovery_map (STEP None)
	or of recovery_metrics with STEP: annual, as few values as years, whose MAD can be near 0 by chance; monthly or 16-day,
	many values, but of few years (the simulated shares are not theirs). CONTROL and PLACEBO: whether the analysis has them
	already: not proposed."""
	head = f"a reference of {years} year{'s' if years != 1 else ''}: "
	if years < recovery.LEAST_REFERENCE:
		return (head + f'fewer than {recovery.LEAST_REFERENCE} cannot tell how much the years vary, so impact_mad, RRT and the '
		        'share recovered are left empty; give reference_years 5 or more if the images allow it')
	if step not in (None, 'annual'):
		return (head + 'its values are many, but of so few years that they hardly have the variability between them (a '
		        'drought, a wet year), so that the interval median ± MAD is unsure, and with it impact_mad, RRT and the '
		        'share recovered; give reference_years 5 or more if the images allow it'
		        + ('' if placebo else ', and placebo to compare the impact with those of the years without the disturbance'))
	what = 'pixel' if step is None else 'series'
	return (head + f'the interval median ± MAD of so few values is narrow and unsure, so that a {what} without any change '
	        f'is back in it only about {100 * RECOVERY_COVERAGE.get(years, 0.3):.0f} % of the years (46 % with 20), and its '
	        'RRT is partly chance; ' + ('' if step is None else 'a MAD near 0, also by chance, makes impact_mad huge; ')
	        + 'give reference_years 5 or more if the images allow it'
	        + ('' if control else ', and ring to see the metrics of the pixels without the disturbance'))


def _missing_reference(metrics, reference_years, parts, areas_of, pair=None):
	"""The text of the warning of a reference of the recovery whose years are not all with data, from METRICS ({'affected',
	'control', 'difference'}: recovery.of_series), or None: of fewer than RECOVERY_FEW_YEARS years with data, of the
	REFERENCE_YEARS asked for, in the affected area or in both areas (the difference), or of a MAD of 0. PARTS: the
	partial_steps, those left out for their coverage; AREAS_OF: the names of the affected area and its control; PAIR: how
	the warning names them when there are several."""
	def years(k):
		return (metrics.get(k) or {}).get('_reference_years') or []

	def count(k):
		return sum(x[2] for x in years(k))
	least = min((k for k in ('affected', 'difference') if years(k)), key=count, default=None)
	if least is None:
		return None
	n, both = count(least), least == 'difference' and count('difference') < count('affected')
	where = (f' ({pair})' if pair else '') + (' in both the affected area and its control' if both else '')
	if n >= reference_years or n >= RECOVERY_FEW_YEARS:
		reason = {k: m.get('reference_reason') for k, m in metrics.items() if k != 'control'}
		zero = [k for k, r in reason.items() if r and n >= recovery.LEAST_REFERENCE]
		return None if not zero else (
			f"the MAD of the reference of {'the difference' if zero == ['difference'] else 'the affected area'}"
			f"{f' ({pair})' if pair else ''} is 0 (half of its values or more are the same): impact_mad, RRT and the share "
			'recovered are left empty; give more reference_years')
	lost = [(a, b, lacks) for a, b, has, lacks in years(least) if not has]
	names = areas_of if both else areas_of[:1]
	days = {str(p['step'])[:10] for p in parts or [] if p.get('left_out') and p.get('coverage') and p['region'] in names}
	low = sum(sum(a.isoformat() <= x < b.isoformat() for x in days) >= lacks for a, b, lacks in lost)  # enough with them
	rest = len(lost) - low
	why = [f'{low} left out for {"its" if low == 1 else "their"} coverage'] if low else []
	why += [f'{rest} without enough images'] if rest else []
	flat = n >= recovery.LEAST_REFERENCE and (metrics.get(least) or {}).get('reference_reason')
	return (f"{recovery.years_with_data(n, reference_years)}{where} ({', '.join(why)}): "
	        + ('lower the minimum coverage (min_coverage) ' if low else 'give more reference_years ') + 'or use another sensor. '
	        + (f'With fewer than {recovery.LEAST_REFERENCE}, impact_mad, RRT and the share recovered are left empty'
	           if n < recovery.LEAST_REFERENCE else 'The MAD of those years is 0: impact_mad, RRT and the share recovered are '
	           'left empty' if flat else 'The interval median ± MAD of so few years is unsure, and with it '
	           'impact_mad, RRT and the share recovered'))


def _warn_reference(metrics, reference_years, parts, areas_of, short, pair=None):
	"""The RecoveryReferenceWarning of the METRICS of a recovery: that of the years with data (_missing_reference) or, when all
	those asked for have them, SHORT (the text of _short_reference, or None)."""
	text = _missing_reference(metrics, reference_years, parts, areas_of, pair) or short
	if text:
		coverage._warn(text, coverage.RecoveryReferenceWarning)


def season_used(variable, sensor, season, ref=None):
	"""The SEASON that the series of a VARIABLE of the catalog has: the one given or, without it, that of the snow melt-out
	day (composite.MELT_SEASON, as make_spec does), whose years are not calendar years; None for the others."""
	if season or (variable is None and ref is None):
		return season or None
	try:
		e = catalog.find(variable, sensor, ref=ref)
	except (KeyError, ValueError):  # make_spec says it better
		return None
	return list(composite.MELT_SEASON) if composite.is_melt(e.get('metric')) else None


@_cited
def recovery_map(region, variable=None, sensor=None, start=None, end=None, event=None, metric='median', season=None,
                 quality=None, resolution=None, crs='auto', reference_years=recovery.REFERENCE_YEARS,
                 equilibrium=recovery.EQUILIBRIUM, path=None, max_pixels=RECOVERY_MAP_PIXELS, tile=512, workers=8,
                 progress=None, ring=None, **source):
	"""The recovery after a disturbance on the date EVENT on each pixel of REGION: the METRIC of the images of each year
	of START to END (within SEASON, e.g. the summer: one value per year), on a grid of RESOLUTION metres in CRS (as
	download_image), downloaded as a GeoTIFF of a band per year (the file '<PATH>_yearly.tif'), and on each pixel the
	metrics of Marcos et al. (2023) of its annual series, as recovery_metrics computes them with the step annual
	(monitoreo.recovery.pixel_metrics): the reference (median and MAD of the REFERENCE_YEARS before the event), the
	impact of the year after it (in the unit of the variable, in % and in MADs, with its direction), DIT, RRT (the
	recovery time: the years until it is back in the reference interval; no value where it is not) and RET, and the
	share recovered in the last year. Writes them to the GeoTIFF PATH (float32, NoData -9999), a band each
	(recovery.PIXEL_BANDS: S95, impact, impact_pct and impact_mad as the columns of the table of recovery_metrics, S95 with the value of
	impact; no band of the minimum effect: with one value a year it is the size of S95). Returns {'file', 'yearly', 'bands', 'years', 'event', 'grid', 'resolution',
	'native_resolution', 'summary': {pixels (with metrics), recovered_share (with an RRT, of those whose reference can tell it),
	without_reference (the share of the pixels whose reference cannot: fewer than 3 years with data, or a MAD of 0), RRT_median, impact_pct_median,
	recovered_pct_median}, 'name', 'unit'}. A grid of more than MAX_PIXELS (RECOVERY_MAP_PIXELS) gets bigger pixels (see
	download_image): every year is downloaded and the metrics run on each pixel. A SEASON across the new year (e.g.
	11-01 to 03-31) is refused: its windows would not be one per calendar year. PROGRESS(done, total, what) for the
	years and then for the rows of pixels.

	The reference and the first year are those of the windows of the years (the calendar year, or SEASON): the year
	whose window holds the event is in neither (recovery.annual_masks). With few reference years the interval median ±
	MAD is narrow and unsure, so that a pixel without any change is back in it only part of the years (with 3 years
	about 28 % of them, 46 % with 20, for independent normal values) and its RRT is partly chance: the answer warns
	below RECOVERY_FEW_YEARS. RING (true, or the options of control_ring): the same metrics on the pixels of the control
	ring around REGION (matched by strata of elevation and aspect; see control_ring), which had no disturbance, as their distribution without
	it (a null distribution, 'null' in the summary: its pixels, the share with an RRT and its percentiles, and the
	percentiles 2.5 and 97.5 of its impact), and the band beyond_null: 1 on the pixels of the affected area whose impact
	is outside the 2.5-97.5 percentiles of that of the control, 0 inside; the other bands, of the affected area only.
	'control_change' in the summary: whether the median of its pixels changed too (recovery.map_control_change), with a
	ControlChangeWarning."""
	areas.need_gdal()  # before Earth Engine
	import numpy as np
	if season and len(season) == 2 and str(season[0]) > str(season[1]):
		raise ValueError(f'recovery_map takes a season inside the calendar year (one value per year), not one across the '
		                 f'new year ({season[0]} to {season[1]}): give, e.g., the months of one side of it')
	_, ev, reference_years, equilibrium = recovery.check('annual', event, start, end, reference_years, equilibrium,
	                                                     season_used(variable, sensor, season, source.get('ref')))
	if reference_years < RECOVERY_FEW_YEARS:
		coverage._warn(_short_reference(reference_years, control=bool(ring)), coverage.RecoveryReferenceWarning)
	ring_info = None
	if ring:
		burnt, own_where = region, source.get('where')
		region, ring_where, ring_info = _ring(region, ring, own_where, (start, end))
		source = dict(source, where=_where_list(own_where) + ring_where)
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_dates(spec, 'recovery map')
	regions = areas.region(region)
	native = float(variables.native_scale(spec))
	grid, res = _fit_grid(regions, resolution, crs, max_pixels, native)
	geom = regions.geometry()
	left = _left_out(spec, 'annual', metric)  # a part of a season or of a year would be a false change
	steps = [s for s in timeseries.bins(spec, 'annual', geom) if s[0] not in left]
	left = _gaps(spec, geom, steps, metric)
	steps = [s for s in steps if s[0] not in left]
	years = [int(a[:4]) for a, _ in steps]
	if len(set(years)) != len(years):
		raise ValueError('recovery_map needs one window per calendar year: give a season inside the year')
	col, every = variables.collection(spec, geom, res), variables.unfiltered(spec, geom, res)
	coverage.filtered_warning(spec, True)
	if ring_info:  # its pixels, in the years of the reference, before the download of every year
		before = ([s for s in steps if str(s[1])[:10] <= str(ev)] or steps)[-reference_years:]
		pixel = max(res, native)

		def counted(fc, where=None):
			own = spec if where is None else dict(spec, where=_where_list(own_where) + where)
			return _count_grid(own, fc, metric, grid, res, before)
		counts = counted(regions) if before else []
		useful = True
		if any(r.get('n_pixels') for r in counts):
			useful = _control_pixels(ring_info, _data_count(control.pixels(counts), res, native), pixel, lambda: _better_ring(
				burnt, ring_info, ring, own_where, (start, end), pixel,
				lambda fc, where: _data_count(control.pixels(counted(fc, where)), res, native)))
		if useful:
			_strata_scale(ring_info, pixel, native)
	path = path or _slug(_file_stem(variable, sensor, metric, start, end, source) + f'_recovery_{ev}') + '.tif'
	yearly = os.path.splitext(path)[0] + '_yearly.tif'
	desc = variables.describe(spec)
	# the years in groups of YEARS_PER_REQUEST bands: a request with every year runs out of the memory of Earth Engine
	parts = []
	try:
		for k in range(0, len(steps), YEARS_PER_REQUEST):
			group = steps[k:k + YEARS_PER_REQUEST]
			img = ee.Image.cat([variables.step_image(spec, col, a, b, every).rename(f'y{a[:4]}') for a, b in group])
			part = f'{yearly}.{k}.tif'
			parts.append(part)
			download(img.clipToCollection(regions), grid, part, tile=tile, workers=workers,
			         bands=[f'y{a[:4]}' for a, _ in group])
			if progress:
				progress(min(k + YEARS_PER_REQUEST, len(steps)), len(steps), 'years')
		arrays = [_read_stack(p) for p in parts]
	finally:  # the parts, also when a request fails
		for p in parts:
			if os.path.exists(p):
				os.remove(p)
	gt, proj = arrays[0][1], arrays[0][2]
	stack = np.concatenate([a[0] for a in arrays])
	del arrays
	_write_bands(yearly, {f'y{y}': stack[i] for i, y in enumerate(years)}, gt, proj,
	             {'source': 'Google Earth Engine', 'monitoreo': json.dumps(dict(desc, years=years), default=str)})
	zone = None
	if ring_info:  # which pixels are of the affected area (1) and of the control (2)
		fc = lambda name: regions.filter(ee.Filter.eq('name', name))
		img = ee.Image.constant(0).toByte().paint(fc('control'), 2).paint(fc('affected'), 1).rename('zone')
		part = f'{yearly}.zone.tif'
		try:
			download(img.clipToCollection(regions), grid, part, tile=tile, workers=workers, bands=['zone'])
			zone = _read_stack(part)[0][0]
		finally:
			if os.path.exists(part):
				os.remove(part)
	got = recovery.pixel_metrics(stack, years, ev, reference_years, equilibrium, progress, spec.get('season'))
	null = change = None
	if zone is not None:
		change = recovery.map_control_change(stack, years, zone == 1, zone == 2, ev, reference_years, equilibrium,
		                                     spec.get('season'))
		if change:
			text = recovery.control_change_warning(*change, 'ring', True)
			if text:
				coverage._warn(text, coverage.ControlChangeWarning)
		got, null = recovery.null_of_control(got, zone == 1, zone == 2)
		n = _data_count((null or {}).get('pixels') or 0, res, native)
		if n < control.MIN_PIXELS:  # percentiles 2.5 and 97.5 of a few values are their extremes: everything is beyond
			got['beyond_null'] = np.full(zone.shape, np.nan)
			coverage._warn(f'the control ring has {n} pixels with an impact (fewer than {control.MIN_PIXELS}): too few for '
			               'its distribution without the disturbance, so that beyond_null has no values; give a wider ring',
			               coverage.ControlPixelsWarning)
	meta = {'source': 'Google Earth Engine and MonitorEO (monitoreo.recovery.pixel_metrics)',
	        'monitoreo': json.dumps(dict(desc, years=years, event=str(ev), reference_years=reference_years,
	                                     equilibrium=equilibrium, method='Marcos et al. 2023, annual'), default=str)}
	_write_bands(path, got, gt, proj, meta)
	have = np.isfinite(got['reference_median']) & np.isfinite(got['impact'])
	n = int(have.sum())

	def median(band):
		v = got[band][have & np.isfinite(got[band])]
		return float(np.median(v)) if len(v) else None
	able = have & np.isfinite(got['impact_mad'])  # with a reference that can tell a recovery (recovery.reference_reason)
	blind = n - int(able.sum())
	if blind and blind >= BLIND_SHARE * n and reference_years >= recovery.LEAST_REFERENCE:
		coverage._warn(f'{100 * blind / n:.0f} % of the pixels with an impact have data in fewer than '
		               f'{recovery.LEAST_REFERENCE} reference years (band n_reference), or a MAD of 0: impact_mad, RRT_years and '
		               'recovered_pct have no value there, which does not mean that they have not recovered, and the share '
		               'recovered of the summary leaves them out; give more reference_years', coverage.RecoveryReferenceWarning)
	summary = {'pixels': n, 'recovered_share': float(np.isfinite(got['RRT_years'][able]).mean()) if able.any() else None,
	           'without_reference': blind / n if n else None,
	           'RRT_median': median('RRT_years'), 'impact_pct_median': median('impact_pct'),
	           'recovered_pct_median': median('recovered_pct')}
	if null is not None:
		summary['null'] = null
		summary['control_change'] = change and change[0]
		beyond = got['beyond_null'][have & np.isfinite(got['beyond_null'])]
		summary['beyond_null_share'] = float(beyond.mean()) if len(beyond) else None
	extra = {'ring': dict(ring_info, where=source['where'])} if ring_info else {}
	return {**extra, 'file': path, 'yearly': yearly, 'bands': list(got), 'years': years, 'event': str(ev),
	        'grid': grid.describe(), 'resolution': res, 'native_resolution': native, 'summary': summary,
	        'name': _named(spec, metric), 'unit': _unit(spec),
	        'title': f"Recovery of {_filtered(spec)} after {ev}, on each pixel | {years[0]}-{years[-1]}{_season_text(spec)}, "
	                 f"{metric} of each year, reference of {reference_years} years"}


INTERNAL_BANDS = ['shortest', 'from_first', 'kept']  # of breaks.image, for the summary of breaks_map: not in its GeoTIFF
BREAKS_MAP_PIXELS = RECOVERY_MAP_PIXELS  # pixels of the grid of breaks_map at most: bigger pixels beyond


@_cited
def breaks_map(region, variable=None, sensor=None, start=None, end=None, metric='median', season=None, quality=None,
               resolution=None, crs='auto', direction='decrease', min_magnitude=None, max_segments=breaks.MAX_SEGMENTS,
               recovery_threshold=breaks.RECOVERY_THRESHOLD, pval_threshold=breaks.PVAL_THRESHOLD, path=None,
               max_pixels=BREAKS_MAP_PIXELS, tile=256, workers=8, sort='greatest', max_duration=None, change_years=None,
               **source):
	"""When each pixel of REGION changed, with LandTrendr (monitoreo.breaks): the METRIC of the images of each year of
	START to END (within SEASON, e.g. the summer: one value per year), segmented on each pixel by LandTrendr in Earth
	Engine, and one of its segments in DIRECTION ('decrease', a loss, e.g. the NDVI after a fire; 'increase'): that of
	SORT, 'greatest' (the greatest change), 'fastest' (the shortest and, of those, the greatest) or 'newest' (the last
	one), among those of at least MIN_MAGNITUDE, that last MAX_DURATION years at most (3: the abrupt ones, that a slow
	and greater decline of the same pixel hides) and start in CHANGE_YEARS ((first, last)), as a GeoTIFF on a grid of
	RESOLUTION metres in CRS (as download_image; a grid of more than MAX_PIXELS gets bigger pixels) with the bands of
	breaks.BANDS: year (the first year of the change: the year after its vertex), magnitude (in the unit of the
	variable, negative for a decrease), duration_years, pre_value, rate, rmse, n_segments and year_latest (the latest
	year in which it can have started: after year where the pixel has no value in some years, a change of 2011-2013); no
	value where no change passes the filters (MIN_MAGNITUDE: a positive number in the unit of the variable) or the pixel
	has fewer than 6 years with a value, and only rmse and n_segments (1) where the model has no vertex (breaks.split:
	its straight line is not a break). MAX_SEGMENTS: the most segments of a model (6); RECOVERY_THRESHOLD (0.25: a
	recovery of 4 years at least) and PVAL_THRESHOLD (0.05), those of LandTrendr (see monitoreo.breaks): a BreaksWarning
	when the period has fewer than breaks.SHORT_SERIES years, or more than breaks.NO_VERTEX_SHARE of the pixels with a
	model have no vertex, or more than breaks.FROM_FIRST_SHARE of those with a change have it from their first year with data
	(its start was not seen: it may be older). Every pixel has a greatest change, also one without a disturbance (its noise): choose
	MIN_MAGNITUDE from an undisturbed area; a warning says so when SORT or MAX_DURATION choose among the small changes
	without it. A SEASON across the new year is refused. Returns {'file', 'bands', 'years', 'grid', 'resolution',
	'native_resolution', 'summary' (breaks.summary: the pixels and hectares with a change, by the year it starts, the
	abrupt ones apart from the gradual ones; from_first, those whose start was not seen; the pixels with a model, and those
	without a vertex), 'landtrendr' (its
	parameters), 'sort', 'max_duration', 'change_years', 'name', 'unit', 'title'}."""
	areas.need_gdal()  # before Earth Engine
	import numpy as np
	if season and len(season) == 2 and str(season[0]) > str(season[1]):
		raise ValueError(f'breaks_map takes a season inside the calendar year (one value per year), not one across the '
		                 f'new year ({season[0]} to {season[1]}): give, e.g., the months of one side of it')
	try:
		first, last = int(str(start)[:4]), int(str(end)[:4])
	except (TypeError, ValueError):
		raise ValueError('start and end: the dates of the period, YYYY-MM-DD') from None
	direction, min_magnitude, max_segments, recovery_threshold, pval_threshold = breaks.check(
		direction, min_magnitude, max_segments, last - first + 1, recovery_threshold, pval_threshold)
	sort, max_duration, change_years = breaks.check_filters(sort, max_duration, change_years, first, last)
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_dates(spec, 'breaks map')
	regions = areas.region(region)
	native = float(variables.native_scale(spec))
	grid, res = _fit_grid(regions, resolution, crs, max_pixels, native)
	geom = regions.geometry()
	left = _left_out(spec, 'annual', metric)  # a part of a season or of a year would be a false change
	steps = [s for s in timeseries.bins(spec, 'annual', geom) if s[0] not in left]
	left = _gaps(spec, geom, steps, metric)
	steps = [s for s in steps if s[0] not in left]
	years = [int(a[:4]) for a, _ in steps]
	if len(set(years)) != len(years):
		raise ValueError('breaks_map needs one window per calendar year: give a season inside the year')
	col, every = variables.collection(spec, geom, res), variables.unfiltered(spec, geom, res)
	coverage.filtered_warning(spec, True)
	if len(years) < breaks.MIN_OBSERVATIONS:  # without the years with no images, or with a part of a sum
		breaks.check(direction, None, None, len(years))  # its error
	if len(years) < breaks.SHORT_SERIES:
		coverage._warn(f'LandTrendr on {len(years)} years: it was built and tested on series of 20 years or more, and with '
		               f'fewer than {breaks.SHORT_SERIES} its F test refuses many models with a vertex (pixels with no '
		               'vertex have no change); give a longer period if the images allow it, or a pval_threshold of 0.1',
		               coverage.BreaksWarning)
	if not min_magnitude and (sort != 'greatest' or max_duration or change_years):
		chosen = (f'sort {sort}' if sort != 'greatest' else f'max_duration {max_duration}' if max_duration else 'change_years')
		coverage._warn(f'{chosen} without min_magnitude: '
		               'the change of a pixel may be a small one, of its noise, instead of the one that matters; give the '
		               'smallest change to keep (positive, in the unit of the variable)', coverage.BreaksWarning)
	img = breaks.image([(int(a[:4]), variables.step_image(spec, col, a, b, every)) for a, b in steps], direction,
	                   min_magnitude, max_segments, recovery_threshold, pval_threshold, sort, max_duration, change_years)
	path = path or _slug(_file_stem(variable, sensor, metric, start, end, source) + f'_breaks_{direction}') + '.tif'
	part = f'{path}.part.tif'
	try:
		download(img.clipToCollection(regions), grid, part, tile=tile, workers=workers, bands=breaks.BANDS + INTERNAL_BANDS)
		stack, gt, proj = _read_stack(part)
	finally:
		if os.path.exists(part):
			os.remove(part)
	raw = {b: stack[i] for i, b in enumerate(breaks.BANDS + INTERNAL_BANDS)}
	got, counts = breaks.split(raw)
	lt_params = breaks.params(max_segments, recovery_threshold, pval_threshold)
	no_vertex_share = counts['no_vertex'] / counts['modelled'] if counts['modelled'] else None
	if no_vertex_share is not None and no_vertex_share > breaks.NO_VERTEX_SHARE:
		coverage._warn(f"{100 * no_vertex_share:.0f} % of the pixels have no vertex in the model of LandTrendr (a straight "
		               'line over the whole period, not a break), so they have no change: its F test (pval_threshold '
		               f'{pval_threshold:g}) or its slowest recovery allowed (recovery_threshold {recovery_threshold:g}: '
		               f'{1 / recovery_threshold:g} years at least) refused every model with a vertex; with a fast '
		               'recovery (a shrubland after a fire) give recovery_threshold 1, with few years pval_threshold 0.1, '
		               'and look at the band n_segments', coverage.BreaksWarning)
	desc = variables.describe(spec)
	meta = {'source': 'Google Earth Engine (ee.Algorithms.TemporalSegmentation.LandTrendr) and MonitorEO',
	        'monitoreo': json.dumps(dict(desc, years=years, direction=direction, min_magnitude=min_magnitude,
	                                     sort=sort, max_duration=max_duration, change_years=change_years,
	                                     landtrendr=lt_params, method='LandTrendr, Kennedy et al. 2010, 2018'),
	                                default=str)}
	_write_bands(path, got, gt, proj, meta)
	summary = breaks.summary(got, counts, areas.pixel_ha(grid), raw['shortest'], raw['from_first'])
	unseen = breaks.first_text(summary, direction, min(years[-1], int(change_years[1])) if change_years else years[-1])
	if unseen:
		coverage._warn(unseen, coverage.BreaksWarning)
	if summary['in_a_gap'] and summary['in_a_gap'] >= 0.01 * summary['pixels']:  # a few pixels: only in the summary
		gaps = [(r['years'], r['pixels']) for r in summary['starts'] if '-' in r['years']]
		top = ', '.join(y for y, _ in sorted(gaps, key=lambda x: -x[1])[:3])
		before = ', or before where its start was not seen' if any(
			'-' in r['years'] and r.get('from_first') for r in summary['starts']) else ''
		coverage._warn(f"the year of the change of {summary['in_a_gap']} pixels ({100 * summary['in_a_gap'] / summary['pixels']:.0f} "
		               f'%) is not known: they have no value in some years before it is seen (most: {top}); their change '
		               'started in one of those years (from the band year to the band year_latest)'
		               f'{before}', coverage.BreaksWarning)
	return {'file': path, 'bands': list(breaks.BANDS), 'years': years, 'grid': grid.describe(), 'resolution': res,
	        'native_resolution': native, 'summary': summary, 'direction': direction, 'min_magnitude': min_magnitude,
	        'sort': sort, 'max_duration': max_duration, 'change_years': change_years,
	        'landtrendr': lt_params,
	        'name': _named(spec, metric), 'unit': _unit(spec),
	        'title': f"{breaks.what(sort, direction, max_duration, change_years)} of {_filtered(spec)} on each pixel "
	                 f"(LandTrendr) | {years[0]}-{years[-1]}{_season_text(spec)}, {metric} of each year"}


# The accuracy of a map of classes and its adjusted areas (Olofsson et al. 2014), and the calibration of the thresholds
# of the severity of a fire with field plots (monitoreo.accuracy): on local files, without Earth Engine ----------------

SAMPLE_TYPES = {'point': int, 'row': int, 'column': int, 'x': float, 'y': float, 'map_class': int,
                'reference_class': int}


def _class_raster(path, band=None, classes=False):
	"""(array of the band BAND (its name or number from 1; default the first) of the GeoTIFF PATH, NaN without value,
	geotransform, projection, area of a pixel in ha). ValueError for a raster in degrees (its pixels have no single
	area)."""
	import numpy as np
	from osgeo import gdal, osr
	gdal.UseExceptions()
	ds = gdal.Open(str(path))
	k = 1
	names = [ds.GetRasterBand(i).GetDescription() for i in range(1, ds.RasterCount + 1)]
	if band is not None:
		k = names.index(band) + 1 if band in names else int(band)
	elif classes and 'severity' in names:  # the GeoTIFF of burn_severity: its classes, not the dNBR of its first band
		k = names.index('severity') + 1
	b = ds.GetRasterBand(k)
	arr = b.ReadAsArray().astype(float)
	nodata = b.GetNoDataValue()
	if nodata is not None:
		arr[arr == nodata] = np.nan
	gt, proj = ds.GetGeoTransform(), ds.GetProjection()
	srs = osr.SpatialReference(wkt=proj)
	if not proj or gt[2] or gt[4]:
		raise ValueError(f'{path}: the raster has no CRS or is rotated: give it north up in a projected CRS (metres)')
	if classes:
		v = arr[np.isfinite(arr)]
		if v.size and not np.all(v == np.round(v)):
			raise ValueError(f'{path}: band {names[k - 1] or k} has values that are not class codes (whole numbers): '
			                 'give the band of the classes (band)')
	if srs.IsGeographic():
		raise ValueError(f'{path}: the raster is in degrees; give it in a projected CRS (metres), e.g. that of '
		                 'download_image with crs auto, so that its pixels have an area')
	return arr, gt, proj, abs(gt[1] * gt[5]) * srs.GetLinearUnits() ** 2 / 1e4


@_cited
def accuracy_sample(map_path, points=None, band=None, path=None, seed=0, min_per_class=accuracy.MIN_PER_CLASS):
	"""A stratified random sample of the map of classes MAP_PATH (a GeoTIFF of class codes in a projected CRS, its band
	BAND, by default the band severity if it has one, e.g. that of burn_severity, else the first) to assess its accuracy (Olofsson et al. 2014: see
	monitoreo.accuracy): POINTS points (default MIN_PER_CLASS per class and 50 more per class), MIN_PER_CLASS at least in
	each class and the rest in proportion to their area, at random inside each class (reproducible with SEED), written
	to PATH (a vector file of points at the centres of their pixels, in the CRS of the map: the fields point, row,
	column, x, y, map_class, and reference_class empty: label each point with its true class, from the field or images
	of higher resolution, without looking at the map). A class with fewer than MIN_PER_CLASS points (a class of fewer
	pixels gets all of them) gets a SampleSizeWarning. Returns {'file', 'points', 'per_class': {class: points},
	'mapped_ha': {class: ha} (the whole pixels of the raster: see note), 'note'}."""
	import numpy as np
	from osgeo import ogr, osr
	arr, gt, proj, ha = _class_raster(map_path, band, classes=True)
	codes = arr[np.isfinite(arr)]
	counts = {int(k): int((codes == k).sum()) for k in np.unique(codes)}
	if not counts:
		raise ValueError(f'{map_path}: the map has no pixel with a class')
	n = int(points) if points else (min_per_class + 50) * len(counts)
	per = accuracy.allocate(counts, n, min_per_class)
	few = {k: v for k, v in per.items() if v < min_per_class}
	if few:
		coverage._warn('the classes ' + ', '.join(f'{k} ({v} points{", all its pixels" if v >= counts[k] else ""})'
		                                         for k, v in sorted(few.items()))
		               + f' have fewer than {min_per_class} points (Olofsson et al. 2014, section 5.1.2): their user\'s '
		               'accuracy and the adjusted areas that depend on them have wide and unsure intervals; merge a class '
		               'of a few pixels with a neighbour class, leave it out of the map, or give more points',
		               coverage.SampleSizeWarning)
	points = accuracy.sample(arr, per, seed)
	path = path or os.path.splitext(str(map_path))[0] + '_sample.gpkg'
	drv = ogr.GetDriverByName(areas.vector_driver(path))
	if os.path.exists(path):
		drv.DeleteDataSource(path)
	ds = drv.CreateDataSource(path)
	lyr = ds.CreateLayer('sample', osr.SpatialReference(wkt=proj), ogr.wkbPoint)
	for name, kind in SAMPLE_TYPES.items():
		lyr.CreateField(ogr.FieldDefn(name, ogr.OFTInteger if kind is int else ogr.OFTReal))
	for i, (r, c, k) in enumerate(points, 1):
		x, y = gt[0] + (c + 0.5) * gt[1] + (r + 0.5) * gt[2], gt[3] + (c + 0.5) * gt[4] + (r + 0.5) * gt[5]
		f = ogr.Feature(lyr.GetLayerDefn())
		for name, v in (('point', i), ('row', r), ('column', c), ('x', x), ('y', y), ('map_class', int(k))):
			f.SetField(name, v)
		g = ogr.Geometry(ogr.wkbPoint)
		g.AddPoint_2D(x, y)
		f.SetGeometry(g)
		lyr.CreateFeature(f)
	ds = None
	return {'file': path, 'points': len(points), 'per_class': per,
	        'mapped_ha': {k: v * ha for k, v in counts.items()},
	        'note': 'mapped_ha: the whole pixels of each class of this raster, the map that the sample assesses (its '
	                'strata, as adjusted_area weighs them); the areas of burn_severity weigh the pixels of the edge of '
	                'the region by the share inside it, on the grid of Earth Engine, and can differ from them by some '
	                '% in a small or narrow class',
	        'title': f'Stratified random sample of {len(points)} points of {os.path.basename(str(map_path))}'}


def _read_points(path, fields):
	"""[{field: value}] of the FIELDS of the features of the vector file PATH (its first layer)."""
	from osgeo import ogr
	ds = ogr.Open(os.path.expanduser(str(path)))
	if ds is None:
		raise ValueError(f'cannot read the vector file {path}')
	lyr = ds.GetLayer(0)
	have = [lyr.GetLayerDefn().GetFieldDefn(i).GetName() for i in range(lyr.GetLayerDefn().GetFieldCount())]
	missing = [f for f in fields if f not in have]
	if missing:
		raise ValueError(f"{path} has no field {', '.join(missing)} (its fields: {', '.join(have)})")
	out = [{f: feat.GetField(f) for f in fields} for feat in lyr]
	ds = None
	return out


@_cited
def adjusted_area(map_path, sample_path, reference_field='reference_class', map_field='map_class', band=None):
	"""The accuracy of the map of classes MAP_PATH (see accuracy_sample) and the area of each class adjusted by its
	errors, from the points of SAMPLE_PATH (those of accuracy_sample, or another stratified random sample by the classes
	of the map) labelled with their true class in REFERENCE_FIELD (their map class in MAP_FIELD; points without a
	reference are left out, and said): Olofsson et al. 2014 (monitoreo.accuracy.olofsson). Returns {'rows': [{class,
	points, mapped_ha, adjusted_ha, se_ha, ci95_ha, user, user_se, producer, producer_se}], 'matrix', 'classes',
	'overall', 'overall_se', 'points', 'unlabelled', 'notes', 'title'}."""
	import numpy as np
	arr, _, _, ha = _class_raster(map_path, band, classes=True)
	codes = arr[np.isfinite(arr)]
	counts = {int(k): int((codes == k).sum()) for k in np.unique(codes)}
	rows = _read_points(sample_path, [map_field, reference_field])
	pairs = [(int(r[map_field]), int(r[reference_field])) for r in rows
	         if r[map_field] is not None and r[reference_field] is not None]
	if not pairs:
		raise ValueError(f'{sample_path}: no point has a reference class in {reference_field}: label them first')
	res = accuracy.olofsson(pairs, counts, ha)
	table = [{'class': k, 'points': a['points'], 'mapped_ha': a['mapped'], 'adjusted_ha': a['adjusted'],
	          'se_ha': a['se'], 'ci95_ha': a['ci95'], 'user': a['user'], 'user_se': a['user_se'],
	          'producer': a['producer'], 'producer_se': a['producer_se']} for k, a in res['area'].items()]
	unlabelled = len(rows) - len(pairs)
	notes = res['notes'] + ([f'{unlabelled} points without a reference class were left out'] if unlabelled else [])
	return {'rows': table, 'matrix': res['matrix'], 'classes': res['classes'], 'overall': res['overall'],
	        'overall_se': res['overall_se'], 'points': len(pairs), 'unlabelled': unlabelled, 'notes': notes,
	        'title': f'Accuracy and adjusted areas of {os.path.basename(str(map_path))} (Olofsson et al. 2014), '
	                 f'{len(pairs)} points'}


ADJUSTED_COLUMNS = ['class', 'points', 'mapped_ha', 'adjusted_ha', 'se_ha', 'ci95_ha', 'user', 'user_se', 'producer',
                    'producer_se']


@_cited
def calibrate_severity(plots_path, index_field, cbi_field='CBI', index='dNBR', bootstrap=accuracy.BOOTSTRAP, seed=0,
                       index_map=None, band=None):
	"""The thresholds of the classes of severity of a burn INDEX ('dNBR', 'RdNBR', 'RBR') for the fires of the field
	plots of PLOTS_PATH (a vector file with, in each plot, its value of the index in INDEX_FIELD, on the scale of
	MonitorEO: without the factor 1000, and its CBI or GeoCBI, 0 to 3, in CBI_FIELD): the curve index = a + b exp(c
	CBI) and the index at the limits of the CBI classes of Miller & Thode 2007 (CBI 0.1, 1.25, 2.25), with intervals
	of 95 % from BOOTSTRAP bootstrap resamples (SEED) and the error by leave-one-out (monitoreo.accuracy.calibrate). With
	INDEX_MAP (a GeoTIFF of the continuous index, its band BAND, in a projected CRS): the hectares of each class with
	the calibrated thresholds, with those of MonitorEO (fire.CLASSES, for dNBR and RdNBR), and with the calibrated ones
	moved by accuracy.SHIFTS (the sensitivity of the areas to the thresholds). Returns {'model', 'r2', 'rmse',
	'loo_rmse', 'plots', 'thresholds', 'default_thresholds', 'areas', 'sensitivity', 'notes', 'title'}."""
	import numpy as np
	rows = _read_points(plots_path, [index_field, cbi_field])
	cbi = np.array([np.nan if r[cbi_field] is None else float(r[cbi_field]) for r in rows])
	val = np.array([np.nan if r[index_field] is None else float(r[index_field]) for r in rows])
	res = accuracy.calibrate(cbi, val, bootstrap, seed)
	key = {k.lower(): k for k in fire.CLASSES}.get(str(index).lower())
	default = None
	if key:  # the limits of the classes of MonitorEO from the lowest burned one: low, moderate (-low), ... high
		lims = [lo for _, lo, _ in fire.CLASSES[key]['classes'] if lo is not None and lo >= fire.CLASSES[key]['burned']]
		default = lims
	out = dict(res, default_thresholds=default, areas=None, sensitivity=None, index=index,
	           title=f'Thresholds of the severity of {index} from {res["plots"]} field plots (CBI)')
	if index_map:
		values, _, _, ha = _class_raster(index_map, band)
		cal = [t['value'] for t in res['thresholds'].values()]
		names = ['unchanged'] + list(res['thresholds'])

		def areas(ts):
			edges = [-np.inf] + list(ts) + [np.inf]
			v = values[np.isfinite(values)]
			return [float(((v >= lo) & (v < hi)).sum() * ha) for lo, hi in zip(edges[:-1], edges[1:])]
		out['areas'] = {'classes': names, 'calibrated': areas(cal)}
		if default and len(default) == len(cal):
			out['areas']['default'] = areas(default)
		out['sensitivity'] = accuracy.sensitivity(values, cal, ha)
	return out


# the columns of the table of the recovery metrics (a row for the affected area, the control and their difference)
RECOVERY_COLUMNS = ['series', 'region', 'direction', 'n_reference', 'reference_median', 'reference_mad', 'S95', 'minimum_effect',
                    'impact', 'impact_pct', 'impact_mad', 'tINF', 'DIT_years', 'tREF', 'RRT_years', 'tEQ', 'RET_years', 'recovered_pct',
                    'z_min_first_year', 'z_max_first_year', 'steps_abs_z_over_2_after', 'sen_before', 'p_before',
                    'sen_after', 'p_after', 'amplitude_before', 'amplitude_after', 'gaps']


def _recovery_row(series, region, m):
	"""The row of the table of the recovery metrics M of SERIES ('affected', 'control' or 'difference')."""
	ref = m.get('reference') or {}
	an = m.get('anomalies') or {}
	tr = m.get('trends') or {}
	amp = m.get('seasonal_amplitude') or {}
	before, after = tr.get('before') or {}, tr.get('after') or {}
	return {'series': series, 'region': region, 'direction': m.get('direction'),
	        'n_reference': sum(x[2] for x in m.get('_reference_years') or []), 'reference_median': ref.get('median'),
	        'reference_mad': ref.get('mad'), 'S95': m.get('S95'), 'minimum_effect': m.get('minimum_effect'),
	        'impact': m.get('impact'),
	        'impact_pct': m.get('impact_pct'),
	        'impact_mad': m.get('impact_mad'), 'tINF': m.get('tINF'), 'DIT_years': m.get('DIT_years'),
	        'tREF': m.get('tREF'), 'RRT_years': m.get('RRT_years'), 'tEQ': m.get('tEQ'), 'RET_years': m.get('RET_years'),
	        'recovered_pct': m.get('recovered_pct'), 'z_min_first_year': an.get('z_min_first_year'),
	        'z_max_first_year': an.get('z_max_first_year'), 'steps_abs_z_over_2_after': an.get('steps_abs_z_over_2_after'),
	        'sen_before': before.get('sen_per_year'), 'p_before': before.get('p_value'),
	        'sen_after': after.get('sen_per_year'), 'p_after': after.get('p_value'),
	        'amplitude_before': amp.get('before'), 'amplitude_after': amp.get('after'), 'gaps': m.get('gaps')}


@_cited
def recovery_metrics(region, variable=None, sensor=None, start=None, end=None, event=None, step='monthly',
                     metric='mean', stat='mean', season=None, quality=None, scale=None, affected=None, control=None,
                     reference_years=recovery.REFERENCE_YEARS, equilibrium=recovery.EQUILIBRIUM, min_coverage=None,
                     csv=None, chart=None, progress=None, ring=None, pairs=None, placebo=False, direction=None,
                     common_pixels=False, **source):
	"""Severity and recovery after a disturbance on the date EVENT (a fire, a frost, an avalanche...): the time series
	of the variable over REGION from START to END (as time_series: STEP monthly, the best, 16-day or annual; METRIC,
	STAT, SEASON, QUALITY, SCALE), and the metrics of the post-fire trajectories of Marcos et al. (2023)
	of the feature AFFECTED of the region (its name; the only one if the region has one) and, with CONTROL (the name of
	another feature: unburned land near it, of the same vegetation), of the control and of the difference affected -
	control (BACI), which separates the effect of the disturbance from the climate of the region: see monitoreo.recovery.
	REFERENCE_YEARS: the years before the event of the reference (median ± MAD): with data in fewer than 3 of them
	(n_reference, in the table), or with a MAD of 0, impact_mad, RRT and the share recovered are empty, the metrics say why
	(reference_reason) and a RecoveryReferenceWarning counts them; EQUILIBRIUM: the relative change of the
	yearly medians below which the series is in equilibrium (RET). Writes the table of the metrics to CSV and the chart
	of the trajectories to CHART (PNG). Returns {'metrics': {'affected', 'control', 'difference'} (those of
	monitoreo.recovery, without the last two without a control), 'rows': the table (RECOVERY_COLUMNS), 'series': the
	rows of the time series, 'event', 'step', 'affected', 'control', 'reference_years', 'equilibrium', 'csv', 'chart',
	'scale', 'unit', 'title', 'pre_fit': with a control, how it followed the affected area before the event
	(recovery.pre_fit: the correlation of their anomalies, the standard deviation of their difference and its trend; a
	ControlFitWarning when the difference had a significant trend or the anomalies do not go together), or None}. RING
	(True or the options of monitoreo.control): REGION is the affected area, and the control its ring (with its pixels
	matched by strata of elevation and aspect; see control_ring), instead of AFFECTED and CONTROL; the answer has also 'ring', with the
	balance of the covariates of both areas (control.balance). PAIRS: several affected areas and their controls at once (a BACI of each pair: the fenced
	plots and the land around each, treated and untreated stands, lakes with and without fish), a list of [affected,
	control] (names of features of the region), instead of AFFECTED and CONTROL; the rows have the three series of each
	pair, 'metrics' is {'affected | control': {...}} and 'pairs' [{affected, control, metrics, pre_fit, gaps}], and the
	chart has the difference of each pair. With a control, 'gaps' has the shares of gaps of both series and of either
	(recovery.gaps): the control and the difference use only the steps with a value in both, and a ControlFitWarning
	tells gaps that differ by more than 10 points; and 'control_change' (recovery.control_change), whether the control
	changed too in the direction of the affected area, with a ControlChangeWarning: the disturbance may have reached it, and
	the difference then underestimates the impact. PLACEBO: the same metrics with null events, the same day of each year
	before the event (recovery.placebo, a placebo in time): 'placebo' {series: {'events', 'years_after', 'n', 'metrics':
	{metric: {'observed', 'null', 'percentile', 'p_value'}}}}, and a PlaceboWarning when the impact of the difference (of
	the affected area without a control) is within those of the null events, or there are fewer than 19 of them.
	DIRECTION: 'decrease' or 'increase', the direction of the change when it is known (a drop of the NDVI after a fire
	or a frost), for every series and null event; by default (None) that of the median of the first year after the
	event, which some extreme steps (a winter with snow) can turn: a note of the metrics tells when that median
	disagrees with the direction given.
	MIN_COVERAGE: without the values of the steps with data on less than that fraction of the region; by default those
	under 0.8 of what its best step sees (coverage.seen_in_part), 0 to keep them all, with a warning that names them,
	also in partial_steps ([{region, step, label, coverage, n_images, satellites, left_out}]). COMMON_PIXELS: each
	pixel minus its own mean of the reference (the REFERENCE_YEARS before the event) before the mean of the region
	(timeseries.common_reference), so that a step that sees a part of the region is compared with that part; the
	values keep the unit and the level of the variable."""
	check_stat(stat)  # before Earth Engine
	step, ev, reference_years, equilibrium = recovery.check(step, event, start, end, reference_years, equilibrium, season if step != 'annual' else
	                                                        season_used(variable, sensor, season, source.get('ref')))
	direction = recovery.check_direction(direction)
	coverage.check_least(min_coverage)
	common_pixels = timeseries.check_common(common_pixels, stat, metric, step)
	pairs = _check_pairs(pairs, affected, control, ring)
	short = _short_reference(reference_years, step, bool(ring or pairs or control is not None),
	                         bool(placebo)) if reference_years < RECOVERY_FEW_YEARS else None
	ring_info = None
	if ring:
		if affected is not None or control is not None:
			raise ValueError('ring builds the control around the region: give the region alone (the affected area), '
			                 'without affected and control')
		globals()['control'].check(ring)
		checked = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
		variables.check_step(checked, step, metric)
		variables.check_dates(checked, 'recovery metrics')
		burnt, own_where = region, source.get('where')
		region, ring_where, ring_info = _ring(region, ring, own_where, (start, end))
		source = dict(source, where=_where_list(own_where) + ring_where)
		affected, control = 'affected', 'control'
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_step(spec, step, metric)
	variables.check_dates(spec, 'recovery metrics')
	regions = areas.region(region)
	left = _left_out(spec, step, metric)  # a part of a season or of a year would be a false change
	common = {}
	if common_pixels:
		steps = timeseries.bins(spec, step)
		wins = composite.windows(spec['period'], spec.get('season')) if step == '16-day' else []
		before = [s for s in steps if s[1] <= ev.isoformat()]
		first = recovery.reference_start(ev, reference_years, spec.get('season')).isoformat()
		common = _common(spec, steps, before[-reference_years:] if step == 'annual' else [
			s for s in before if s[0] >= first], {a: anomaly.part(dt.date.fromisoformat(a), step, wins) for a, _ in steps}, step)
	rows, used_scale = timeseries.series(spec, regions, step, metric, stat, scale, progress, coverage=True, days=True, **common)
	rows = _without(rows, left, spec, step)
	rows, partial_steps = _seen_in_part(spec, rows, step, min_coverage, stat, regions, scale=used_scale, common=common_pixels)
	names = sorted({r['region'] for r in rows})
	if ring_info:
		_check_ring(ring_info, ring, burnt, rows, spec, own_where, (start, end), step, metric, used_scale)
	if pairs:
		out = _recovery_pairs(rows, names, pairs, spec, step, ev, reference_years, equilibrium, used_scale, variable,
		                      sensor, metric, stat, source, csv, chart, placebo, direction, partial_steps, short)
		return dict(out, partial_steps=partial_steps) if partial_steps else out
	if affected is None and len(names) == 1:
		affected = names[0]
	if affected is None or str(affected) not in names:
		raise ValueError(f"affected: the name of the affected feature of the region, one of {', '.join(names)}"
		                 + ('' if affected is None else f', not {affected!r}'))
	affected = str(affected)
	if control is not None and (str(control) not in names or str(control) == affected):
		others = [n for n in names if n != affected]
		raise ValueError(f"control: the name of another feature of the region, one of {', '.join(others)}, not {control!r}"
		                 if others else 'control: the region has one feature only; give the affected area and the control '
		                                'as two features of the region')
	control = str(control) if control is not None else None
	of = {name: [r for r in rows if r['region'] == name] for name in names}
	series = {'affected': of[affected]}
	if control:
		series['control'] = recovery.common(of[affected], of[control], step)
		series['difference'] = recovery.difference(of[affected], of[control], step)
	out_metrics = {k: recovery.of_series(v, step, ev, reference_years, equilibrium, relative=k != 'difference',
	                                     season=spec.get('season'), direction=direction) for k, v in series.items()}
	_warn_reference(out_metrics, reference_years, partial_steps, [affected, control], short)
	table = [_recovery_row(k, affected if k == 'affected' else control if k == 'control' else
	                        f'{affected} - {control}', m) for k, m in out_metrics.items()]
	fit = recovery.pre_fit(of[affected], of[control], step, ev, season) if control else None
	text = recovery.pre_fit_warning(fit, affected, control)
	if text:
		coverage._warn(text, coverage.ControlFitWarning)
	gaps = recovery.gaps(of[affected], of[control], step) if control else None
	text = recovery.gaps_warning(gaps, affected, control)
	if text:
		coverage._warn(text, coverage.ControlFitWarning)
	change = recovery.control_change(out_metrics['affected'], out_metrics['control'], step, ev, reference_years,
	                                 spec.get('season')) if control else None
	text = recovery.control_change_warning(change, out_metrics.get('control'), control)
	if text:
		coverage._warn(text, coverage.ControlChangeWarning)
	unit = _unit(spec, stat)
	title = (f"Recovery of {_filtered(spec)} after {ev} | {step} {metric}, spatial {stat}, reference of "
	         f"{reference_years} years" + (f', direction given: {direction}' if direction else ''))
	out = {'metrics': {k: recovery.clean(m) for k, m in out_metrics.items()}, 'rows': table, 'series': rows,
	       'event': str(ev), 'step': step, 'affected': affected, 'control': control, 'reference_years': reference_years,
	       'equilibrium': equilibrium, 'direction': direction, 'csv': None, 'chart': None, 'scale': used_scale, 'unit': unit, 'title': title,
	       'pre_fit': fit, 'gaps': gaps, 'control_change': change, **_own_season(spec), **({'partial_steps': partial_steps} if partial_steps else {}),
	       **({'ring': dict(ring_info, where=source['where'])} if ring_info else {})}
	if placebo:
		out['placebo'] = _placebos(series, out_metrics, step, ev, reference_years, equilibrium, spec.get('season'),
		                           f'{affected} - {control}' if control else affected, direction, start)
	if csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '', 'event': str(ev), 'step': step,
		        'metric': metric, 'stat': stat, 'reference_years': reference_years, 'equilibrium': equilibrium,
		        'direction_given': direction or '', 'unit': catalog.udunits(unit), 'scale_m': used_scale}
		out['csv'] = timeseries.write_csv(table, csv, meta, RECOVERY_COLUMNS)
	if chart:
		try:
			charts.recovery_png(out_metrics['affected'], out_metrics.get('difference'), ev, chart, title,
			                    _ylabel(spec, stat) or None, (affected, control or ''), out_metrics.get('control'),
			                    source=coverage.source(), annual=step == 'annual',
			                    season=composite.season_of(step, spec.get('season')))
			out['chart'] = chart
		except ImportError:  # no matplotlib: the table and the CSV are still there
			pass
	return out


def _placebos(series, metrics, step, ev, reference_years, equilibrium, season, label, direction=None,
              start=None):
	"""{name: recovery.placebo} of each of SERIES ({name: rows}: affected, control, difference) with the METRICS of
	the real event (and its DIRECTION), and the PlaceboWarning of the difference (of the affected area without it), named
	LABEL. START: the first day of the period."""
	out = {k: recovery.placebo(rows, step, ev, metrics[k], reference_years, equilibrium, k != 'difference', season,
	                           direction, start=start)
	       for k, rows in series.items()}
	text = recovery.placebo_warning(out.get('difference', out.get('affected')), label)
	if text:
		coverage._warn(text, coverage.PlaceboWarning)
	if not any(out.values()):
		coverage._warn(f'no null event fits before the event: the series needs more than {reference_years} years '
		               'before the event of the year before it', coverage.PlaceboWarning)
	return out


ANOMALY_COLUMNS = ['region', 'date', 'value', 'reference_mean', 'reference_std', 'reference_n', 'z', 'p_value',
                   'in_reference', 'coverage']
EPISODE_COLUMNS = ['region', 'sign', 'start', 'end', 'steps', 'peak', 'intensity', 'mean_z']


@_cited
def anomalies(region, variable=None, sensor=None, start=None, end=None, step='monthly', metric='mean', stat='mean',
              reference=None, threshold=anomaly.THRESHOLD, min_years=anomaly.MIN_YEARS, season=None, quality=None,
              scale=None, min_coverage=None, csv=None, chart=None, progress=None, common_pixels=False, **source):
	"""Standardized anomalies (z) of the time series of the variable over each feature of REGION, from START to END (as
	time_series: STEP 'daily', 'monthly', '16-day' or 'annual' (daily: against the days within 7 days of the same date,
	see anomalies.DAY_WINDOW); METRIC, STAT, SEASON, QUALITY, SCALE), against the
	REFERENCE period ([first day, last day] or two years, [2001, 2020], by the end of the period; default the whole period; one that begins before
	START extends the series to its first day, with a warning if that adds steps): the z of each step is its
	value minus the mean of the same part of the year (month, 16 days; the year) in the reference years, divided by
	their standard deviation, with at least MIN_YEARS of them; and the episodes, runs of consecutive steps with z at
	or beyond THRESHOLD of the same sign, with their duration (steps), peak, intensity (sum of z) and mean z. See
	monitoreo.anomalies. MIN_COVERAGE: without the values of the steps with data on less than that fraction of the
	region; by default those under 0.8 of what its best step sees (coverage.seen_in_part), 0 to keep them all, with a
	warning that names them, also in partial_steps ([{region, step, label, coverage, n_images, satellites,
	left_out}]). COMMON_PIXELS: each pixel minus its own mean of the reference years before the mean of the region
	(timeseries.common_reference), so that a step that sees a part of the region is compared with that part; the
	values keep the unit and the level of the variable (not with daily). Writes the table of the steps to CSV (and
	that of the episodes next to it, CSV with
	_episodes) and the chart of the z to CHART (PNG). Each step also has p_value (the probability of a value so far
	from the reference mean without any change: the predictive t of the reference years, leaving out a step inside
	the reference) and in_reference; the answer warns of a reference of fewer than 10 years and of a z bounded by the
	reference (see monitoreo.anomalies). Returns {'rows': [{region, date, value, reference_mean, reference_std,
	reference_n, z, p_value, in_reference, coverage}], 'episodes': [{region, sign, start, end, steps, peak, intensity, mean_z}],
	'summary': {region: {...}}, 'start' (the first day of the series), 'reference', 'threshold', 'min_years', 'step', 'csv', 'episodes_csv', 'chart', 'scale',
	'unit', 'title', 'colours': [below 0, above 0] ('rrggbb') of the bars, 'episode_maps': [{region, start, end, 'map': the arguments of compare_map (z) for the map of the
	standardized anomaly of the episode on each pixel, or None (see anomalies.episode_map)}]}."""
	check_stat(stat)  # before Earth Engine
	step, ref, threshold, min_years = anomaly.check(step, start, end, reference, threshold, min_years)
	coverage.check_least(min_coverage)
	common_pixels = timeseries.check_common(common_pixels, stat, metric, step)
	text = anomaly.extended(start, ref, season_used(variable, sensor, season, source.get('ref')))
	if text:  # a reference before the period: the series from its first day
		coverage._warn(text, coverage.AnomalyReferenceWarning)
		start = ref[0].isoformat()
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_step(spec, step, metric)
	variables.check_dates(spec, 'anomalies')
	regions = areas.region(region)
	left = _left_out(spec, step, metric)  # a part of a season or of a year would be a false change
	wins = composite.windows(spec['period'], spec.get('season')) if step == '16-day' else []
	common = {}
	if common_pixels:
		steps = timeseries.bins(spec, step)
		part_of = {a: anomaly.part(dt.date.fromisoformat(a), step, wins, spec.get('season')) for a, _ in steps}
		common = _common(spec, steps, [s for s in steps if ref[0].isoformat() <= s[0] <= ref[1].isoformat()], part_of, step)
	series, used_scale = timeseries.series(spec, regions, step, metric, stat, scale, progress, coverage=True, days=True, **common)
	series = _without(series, left, spec, step)
	series, partial_steps = _seen_in_part(spec, series, step, min_coverage, stat, regions, scale=used_scale, common=common_pixels)
	rows, episodes, summary = [], [], {}
	seen, named = {}, {}  # the features of the same name, numbered from the second one (as timeseries.doy_profile)
	for r in series:
		date, region = str(r['date'])[:10], str(r['region'])
		k = seen[(region, date)] = seen.get((region, date), 0) + 1
		named.setdefault(region if k == 1 else f'{region} ({k})', []).append(r)
	for name in sorted(named, key=str):
		a = anomaly.of_series(named[name], step, ref, threshold, min_years, wins, spec.get('season'))
		rows += [dict(r, region=name) for r in a['rows']]
		episodes += [dict(e, region=name) for e in a['episodes']]
		summary[name] = a['summary']
	for text in anomaly.warnings_of(summary, step, threshold, ref):
		coverage._warn(text, coverage.AnomalyReferenceWarning)
	unit = _unit(spec, stat)
	title = (f"Standardized anomalies of {_filtered(spec)}{_season_text(spec)} | {step} {metric}, spatial {stat}{' on common pixels' if common_pixels else ''}, reference "
	         f"{ref[0]} / {ref[1]}, |z|\u00a0≥\u00a0{threshold:g}")  # the threshold in one line
	colours = list(trends.signs(diverging(spec)))  # of the bars below 0 and above
	columns = ANOMALY_COLUMNS + (['low_coverage'] if any(r.get('low_coverage') for r in rows) else [])
	out = {'rows': [{k: r.get(k) for k in columns} for r in rows],
	       'episodes': [{k: e[k] for k in EPISODE_COLUMNS} for e in episodes], 'summary': summary,
	       'start': str(start)[:10], 'reference': [ref[0].isoformat(), ref[1].isoformat()], 'threshold': threshold, 'min_years': min_years,
	       'step': step, 'csv': None, 'episodes_csv': None, 'chart': None, 'scale': used_scale, 'unit': unit,
	       'title': title, 'colours': colours, **_own_season(spec), **({'partial_steps': partial_steps} if partial_steps else {})}
	# where each episode was: the map of its standardized anomaly on each pixel (compare_map, z), with the same metric
	out['episode_maps'] = [{'region': e['region'], 'start': e['start'], 'end': e['end'],
	                        'map': (lambda m: m and dict(m, metric=metric))(
	                            anomaly.episode_map(e, step, ref, season))} for e in out['episodes']]
	if csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '', 'step': step, 'metric': metric,
		        'stat': stat, 'reference': f'{ref[0]}/{ref[1]}', 'threshold': threshold, 'min_years': min_years,
		        'unit': catalog.udunits(unit), 'scale_m': used_scale}
		out['csv'] = timeseries.write_csv(out['rows'], csv, meta, columns)
		base, ext = os.path.splitext(csv)
		out['episodes_csv'] = timeseries.write_csv(out['episodes'], f'{base}_episodes{ext or ".csv"}', meta,
		                                           EPISODE_COLUMNS)
	if chart and any(r['z'] is not None for r in out['rows']):
		try:
			charts.anomalies_png(out['rows'], threshold, chart, title, source=coverage.source(), colours=colours,
			                     season=composite.season_of(step, spec.get('season')), step=step)
			out['chart'] = chart
		except ImportError:  # no matplotlib: the tables and the CSV are still there
			pass
	return out


def _check_pairs(pairs, affected, control, ring):
	"""PAIRS of recovery_metrics as [(affected, control)], or None, after checking them without Earth Engine."""
	if pairs is None:
		return None
	if affected is not None or control is not None or ring:
		raise ValueError('pairs gives the affected areas and their controls: give no affected, control nor ring')
	if not isinstance(pairs, (list, tuple)) or not pairs:
		raise ValueError('pairs is a list of [affected, control], the names of two features of the region each')
	out = []
	for p in pairs:
		given = p
		if isinstance(p, dict):
			p = (p.get('affected'), p.get('control'))
		if not isinstance(p, (list, tuple)) or len(p) != 2 or any(x in (None, '') for x in p):
			raise ValueError('each pair is [affected, control] (or {"affected": ..., "control": ...}), the names of '
			                 f'two features of the region, not {given!r}')
		a, c = str(p[0]), str(p[1])
		if a == c:
			raise ValueError(f'the affected area and the control of a pair are two features, not {a!r} twice')
		out.append((a, c))
	if len(set(out)) != len(out):
		raise ValueError('a pair is repeated in pairs')
	return out


def _recovery_pairs(rows, names, pairs, spec, step, ev, reference_years, equilibrium, used_scale, variable, sensor,
                    metric, stat, source, csv, chart, placebo=False, direction=None, partial_steps=None, short=None):
	"""recovery_metrics of each pair of PAIRS (see its docstring) from the time series ROWS of the features NAMES."""
	missing = sorted({x for p in pairs for x in p} - set(names))
	if missing:
		raise ValueError(f"pairs: {', '.join(missing)} {'is' if len(missing) == 1 else 'are'} not a feature of the "
		                 f"region, whose features are {', '.join(names)}")
	used = {x for p in pairs for x in p}
	seen = {}
	for r in rows:  # two features of the same name would be averaged into one series: refuse it
		key = (str(r['region']), str(r['date'])[:10])
		seen[key] = seen.get(key, 0) + 1
	shared = sorted({n for (n, _), k in seen.items() if k > 1 and n in used})
	if shared:
		raise ValueError(f"pairs: the region has several features named {', '.join(shared)}: give each feature its "
		                 'own name (name_field)')
	of = {name: [r for r in rows if r['region'] == name] for name in names}
	table, metrics, raw, fits, gaps, nulls, changes = [], {}, [], {}, {}, {}, {}
	general = False  # whether the warning of the years asked for, the same for every pair, was given
	for a, c in pairs:
		season = spec.get('season')
		series = {'affected': of[a], 'control': recovery.common(of[a], of[c], step),
		          'difference': recovery.difference(of[a], of[c], step)}
		m = {k: recovery.of_series(v, step, ev, reference_years, equilibrium, relative=k != 'difference', season=season,
		                           direction=direction) for k, v in series.items()}
		text = _missing_reference(m, reference_years, partial_steps, [a, c], f'{a} - {c}')
		if text or not general:
			_warn_reference(m, reference_years, partial_steps, [a, c], short, f'{a} - {c}')
			general |= not text
		if placebo:
			nulls[f'{a} | {c}'] = _placebos(series, m, step, ev, reference_years, equilibrium, season, f'{a} - {c}',
			                                direction, spec['period'][0])
		table += [_recovery_row(k, a if k == 'affected' else c if k == 'control' else f'{a} - {c}', v)
		          for k, v in m.items()]
		metrics[f'{a} | {c}'] = {k: recovery.clean(v) for k, v in m.items()}
		raw.append((f'{a} - {c}', m['difference']))
		fits[f'{a} | {c}'] = recovery.pre_fit(of[a], of[c], step, ev)
		text = recovery.pre_fit_warning(fits[f'{a} | {c}'], a, c)
		if text:
			coverage._warn(text, coverage.ControlFitWarning)
		gaps[f'{a} | {c}'] = recovery.gaps(of[a], of[c], step)
		text = recovery.gaps_warning(gaps[f'{a} | {c}'], a, c)
		if text:
			coverage._warn(text, coverage.ControlFitWarning)
		change = changes[f'{a} | {c}'] = recovery.control_change(m['affected'], m['control'], step, ev, reference_years,
		                                                         season)
		text = recovery.control_change_warning(change, m['control'], c)
		if text:
			coverage._warn(text, coverage.ControlChangeWarning)
	unit = _unit(spec, stat)
	title = (f"Recovery of {_filtered(spec)} after {ev}, {len(pairs)} pairs | {step} {metric}, spatial {stat}, "
	         f"reference of {reference_years} years" + (f', direction given: {direction}' if direction else ''))
	out = {'metrics': metrics, 'pairs': [{'affected': a, 'control': c, 'metrics': metrics[f'{a} | {c}'],
	                                      'pre_fit': fits[f'{a} | {c}'], 'gaps': gaps[f'{a} | {c}'],
	                                      'control_change': changes[f'{a} | {c}'],
	                                      **({'placebo': nulls[f'{a} | {c}']} if placebo else {})} for a, c in pairs],
	       'rows': table, 'series': rows, 'event': str(ev), 'step': step, 'affected': [a for a, _ in pairs],
	       'control': [c for _, c in pairs], 'reference_years': reference_years, 'equilibrium': equilibrium,
	       'direction': direction, 'csv': None, 'chart': None, 'scale': used_scale, 'unit': unit, 'title': title,
	       **_own_season(spec)}
	if csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '', 'event': str(ev), 'step': step,
		        'metric': metric, 'stat': stat, 'reference_years': reference_years, 'equilibrium': equilibrium,
		        'direction_given': direction or '', 'unit': catalog.udunits(unit), 'scale_m': used_scale}
		out['csv'] = timeseries.write_csv(table, csv, meta, RECOVERY_COLUMNS)
	if chart:
		try:
			charts.recovery_pairs_png(raw, ev, chart, title, _ylabel(spec, stat) or None, source=coverage.source(),
			                          season=composite.season_of(step, spec.get('season')), step=step)
			out['chart'] = chart
		except ImportError:  # no matplotlib: the table and the CSV are still there
			pass
	return out


# Maps --------------------------------------------------------------------------------------------------------------

@_defaulted
def composite_image(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
                    interannual='mean', season=None, quality=None, clip=True, resolution=None, rgb=False, **source):
	"""Earth Engine image (ee.Image, band 'value') of a variable over REGION aggregated in time (for rgee, geemap,
	...: monitoreo.notebook puts it on a map of geemap with its colours); with RGB, the true colour of its images
	instead (bands red, green and blue: see rgb_map). Returns (image, regions)."""
	_, regions, img, _ = _build(region, variable, sensor, start, end, metric, temporal, interannual, season,
	                            quality, clip, resolution, source, rgb)
	if not rgb:
		warn_valid_area(region=region, variable=variable, sensor=sensor, **source)
	return img, regions


def _build(region, var_name, sensor, start, end, metric, temporal, interannual, season, quality, clip, res, source,
           rgb=False):
	spec = make_spec(var_name, sensor, start, end, metric=metric, temporal=temporal, interannual=interannual,
	                 season=season, quality=quality, **source)
	if rgb:
		variables.check_rgb(spec)  # before Earth Engine
	regions = areas.region(region)
	res = res or variables.native_scale(spec)
	img = variables.image(spec, regions.geometry(), res, rgb)
	if spec.get('period') and temporal not in (None, 'period') and not variables.is_static(spec):
		_gaps(spec, regions.geometry(), timeseries.bins(spec, temporal), spec['metric'], left_out='map')
	if clip:
		img = img.clipToCollection(regions)
	return spec, regions, img, res


@_cited
def map_layer(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
              interannual='mean', season=None, quality=None, vmin=None, vmax=None, palette=None, clip=True,
              thumbnail=None, quick=False, percentiles=None, **source):
	"""Map of a variable over REGION aggregated in time (e.g. the median NDVI of 2018-2021): URL of its Earth
	Engine tiles (XYZ, valid for some hours; their values cannot be queried: download_image for that) and colour
	ramp (from the map, or from the catalog if QUICK: computing it over big regions and long periods takes long).
	Writes a PNG preview to THUMBNAIL if given (if Earth Engine cannot make it, the map comes without it: thumbnail
	None and the reason in thumbnail_error). A categorical layer (ECOREGION, BIOME) has the colour of each class and,
	instead of a colour ramp (min, max and palette None), the legend of its classes in the region, classes: [{'value',
	'label', 'color'}]. The colour ramp: PERCENTILES (two numbers, default [1, 99]: maps.STRETCH) of the values of the
	map over the region, or VMIN and VMAX (either of them, the other end from its percentile); stretch says how (see
	maps.stretch_of). no_data: the share of the region that the map does not paint, as it has no data ({'percent', 'text'}:
	see _no_data), grey in the preview.
	Returns {'url', 'min', 'max', 'palette', 'stretch', 'name', 'unit', 'bounds' (of the region, [w, s, e, n]),
	'thumbnail', 'no_data' (not with QUICK, nor if Earth Engine cannot count its pixels)}."""
	maps.check_percentiles(percentiles)  # before Earth Engine
	spec, regions, whole, res = _build(region, variable, sensor, start, end, metric, temporal, interannual, season,
	                                   quality, False, None, source)
	img = whole.clipToCollection(regions) if clip else whole
	if variables.is_categorical(spec):  # class codes: the colour of each class, and the legend of those in the region
		vis, legend = _class_map(spec, regions)
		out = {'url': maps.tile_url(img, vis), 'min': None, 'max': None, 'palette': None, 'classes': legend,
		       'name': _named(spec, metric), 'unit': _unit(spec), **_extent(regions), 'thumbnail': None,
		       **({} if quick else _no_data(spec, img, regions, res))}
		return _preview(out, whole, vis, regions, res, thumbnail, clip, grey=spec)
	entry, counted = ramp_entry(spec), {}
	# the data of Earth Engine outside the catalog have no range in it, nor the standard deviation and the coefficient
	# of variation in that of the variable: always from the map
	vis, stretch = maps.vis_params(img, regions.geometry(), entry, res, vmin, vmax, palette,
	                               compute=not quick or entry is None or spread(spec), percentiles=percentiles,
	                               describe=True, counted=counted, kept=_kept_mask(spec, regions, res))
	out = dict(vis, url=maps.tile_url(img, vis), stretch=stretch, name=_named(spec, metric), unit=_unit(spec),
	           thumbnail=None, **_extent(regions), **({} if quick else _no_data(spec, img, regions, res, counted)))
	return _preview(out, whole, vis, regions, res, thumbnail, clip, grey=spec)


@_cited
def map_figure(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
               interannual='mean', season=None, quality=None, vmin=None, vmax=None, palette=None, path=None,
               title=None, dpi=300, width=7.0, dimensions=1600, percentiles=None, **source):
	"""Figure of the map of a variable over REGION (as map_layer) for a report or a paper, as the maps of cartoee of
	geemap: PATH (.png, by default, .pdf or .svg) with the map (DIMENSIONS pixels of Earth Engine, with the outline of
	the region) on its longitudes and latitudes, a scale bar, a north arrow, the colour ramp (VMIN to VMAX, by default
	those of the map) with its unit, the TITLE (default: that of the map) and the credits of the data and the citation
	of MonitorEO; WIDTH inches at DPI (see monitoreo.figures). It needs matplotlib. A categorical layer (ECOREGION,
	BIOME) has the legend of its classes in the region instead of the colour ramp (classes, as map_layer). The colour
	ramp: PERCENTILES (default [1, 99]) of the values of the map, or VMIN and VMAX, as map_layer. The pixels of the region
	without data are hatched in grey, with their share of it in the legend (no_data, as map_layer).
	Returns {'file', 'min', 'max', 'palette', 'stretch', 'name', 'unit', 'bounds', 'scale', 'dpi', 'no_data'}."""
	figures.check(path, dpi)
	maps.check_percentiles(percentiles)
	try:
		import matplotlib  # noqa: F401
	except ImportError:
		raise ValueError('a figure needs matplotlib: pip install matplotlib (or monitoreo[plot])') from None
	spec, regions, whole, res = _build(region, variable, sensor, start, end, metric, temporal, interannual, season,
	                                   quality, False, None, source)
	geom = regions.geometry()
	legend = stretch = None
	counted = {}
	if variables.is_categorical(spec):  # the colour of each class, and their legend instead of the colour ramp
		vis, legend = _class_map(spec, regions)
	else:
		vis, stretch = maps.vis_params(whole.clipToCollection(regions), geom, ramp_entry(spec), res, vmin, vmax, palette,
		                               percentiles=percentiles, describe=True, counted=counted, kept=_kept_mask(spec, regions, res))
	no_data = _no_data(spec, whole.clipToCollection(regions), regions, res, counted)
	bounds = figures.padded(_bounds(regions))
	img = maps.coarse(whole, res, bounds, dimensions).clipToCollection(regions)  # see maps.coarse
	frame = ee.Geometry.Rectangle(bounds, 'EPSG:4326', False)
	png = maps.thumbnail(maps.with_outline(img, vis, regions), frame, None, dimensions, crs='EPSG:4326')
	try:  # where the map has no data
		region_png = maps.thumbnail(maps.filled(regions, _kept_mask(spec, regions, res), res, bounds, dimensions), frame, None,
		                            dimensions, crs='EPSG:4326')
	except (ee.EEException, OSError):  # the map is there anyway, without its hatch
		region_png = None
	from . import about
	from .publish import unit_text
	cited = references.cite('map_figure', dict(source, variable=variable, sensor=sensor, start=start, end=end,
	                                           quality=quality, region=region))
	data = [f'Data: {coverage.source()}'] if coverage.source() else []  # where its values come from
	credits = data + list(cited.get('credits') or []) + [
		f'Computed with MonitorEO in Google Earth Engine. {about.CITATION}']
	name = _named(spec, metric)
	path = path or _slug(f"figure_{_file_stem(variable, sensor, metric, start, end, source)}") + '.png'
	figures.map_figure(png, bounds, vis, unit_text(_unit(spec)), title or name, credits, path, dpi, width, legend,
	                   log=bool((stretch or {}).get('log')), region_png=region_png,
	                   no_data='no value' if coverage.masks_are_data(spec) else 'no data',
	                   percent=(no_data.get('no_data') or {}).get('percent'),
	                   of='pixels kept' if _kept_mask(spec, regions, res) is not None else 'region')
	if legend is not None:
		return dict(file=path, min=None, max=None, palette=None, classes=legend, name=name, unit=_unit(spec),
		            bounds=bounds, scale=res, dpi=int(dpi), **no_data)
	return dict(vis, file=path, stretch=stretch, name=name, unit=_unit(spec), bounds=bounds, scale=res, dpi=int(dpi),
	            **no_data)


def _kept_mask(spec, regions, res):
	"""The mask of the pixels that the conditions of SPEC (where, exclude_landcover) keep over REGIONS on pixels of RES metres, or
	None: those out of it are left out on purpose, they do not lack data."""
	return variables.mask(spec, regions.geometry(), res)


def _no_data(spec, image, regions, res, counted=None, compared=None):
	"""{'no_data': coverage.no_data} of the pixels of REGIONS without data in the map IMAGE of SPEC (one band), COUNTED already
	(maps.vis_params) or not; {} if Earth Engine cannot count them."""
	share = maps.no_data_share(counted)
	if share is None and not (counted or {}).get('failed'):
		share = maps.no_data_share(maps.count_pixels(image, regions.geometry(), res, _kept_mask(spec, regions, res)))
	return {} if share is None else {'no_data': coverage.no_data(spec, share, compared)}


def _file_no_data(spec, path, grid, regions, res, compared=None):
	"""_no_data of the first band of the GeoTIFF PATH on GRID: its valid pixels are counted in the file, and those of REGIONS on
	the same grid in Earth Engine (the map is not computed again)."""
	import numpy as np
	from osgeo import gdal
	kept = _kept_mask(spec, regions, res)
	every = ee.Image.constant(1).rename('all')
	every = (every if kept is None else every.updateMask(kept)).clipToCollection(regions)
	try:
		total = every.reduceRegion(ee.Reducer.count(), grid.region(), crs=grid.crs, crsTransform=[
			grid.res, 0, grid.xmin, 0, -grid.res, grid.ymax], maxPixels=int(1e10), tileScale=4).getInfo().get('all')
	except ee.EEException:  # the map is there anyway
		return {}
	if not total:
		return {}
	ds = gdal.Open(path)
	band, valid = ds.GetRasterBand(1), 0
	nodata = band.GetNoDataValue()
	for y in range(0, ds.RasterYSize, 1024):
		a = band.ReadAsArray(0, y, ds.RasterXSize, min(1024, ds.RasterYSize - y))
		valid += int(((a != nodata) & np.isfinite(a)).sum())
	return {'no_data': coverage.no_data(spec, max(0.0, 1 - valid / total), compared)}


def has_rgb(variable=None, sensor=None, collection=None, ref=None):
	"""Whether the images of a variable of the catalog have a true colour (rgb_map, download_rgb): those of Sentinel-2
	and Landsat and the cloud frequency of MODIS (MOD09GA, MYD09GA); not the fixed layers, the climate nor the other
	MODIS products (MOD13Q1 has no green band)."""
	try:
		e = catalog.find(variable, sensor, collection, ref)
	except (KeyError, ValueError):
		return False
	return sensors.rgb_of(e) is not None


def _rgb_name(spec, metric):
	return f'{_named(spec, metric)}, true colour'


@_cited
def rgb_map(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
            interannual='mean', season=None, quality=None, vmin=None, vmax=None, clip=True, thumbnail=None, quick=False,
            percentiles=None, **source):
	"""True colour map of the images of a variable over REGION: the red, green and blue surface reflectance of the
	same images and pixels as its map (map_layer with the same arguments: sensor, period, season, pixel filters,
	where), aggregated in time with the same METRIC: median, mean and pN band by band; max and min, the colour of the
	image where the variable is highest or lowest on each pixel (sum, std, count and mode give no colours). URL of its
	Earth Engine tiles (XYZ, valid for some hours), with the three bands stretched together between VMIN and VMAX
	(reflectance; by default the lowest percentile 2 and the highest percentile 98 of the bands over the region, or of
	the PERCENTILES given, or 0 to 0.3 if QUICK; stretch says how). Only the variables whose images have red, green and blue bands (see has_rgb). Writes a PNG
	preview to THUMBNAIL if given (if Earth Engine cannot make it, the map comes without it: thumbnail None and the
	reason in thumbnail_error).
	Returns {'url', 'bands', 'min', 'max', 'stretch', 'name', 'unit', 'bounds' (of the region, [w, s, e, n]),
	'thumbnail'}."""
	maps.check_percentiles(percentiles, maps.RGB_STRETCH)
	spec, regions, whole, res = _build(region, variable, sensor, start, end, metric, temporal, interannual, season,
	                                   quality, False, None, source, rgb=True)
	img = whole.clipToCollection(regions) if clip else whole
	vis, stretch = maps.rgb_vis(img, regions.geometry(), res, vmin, vmax, compute=not quick, percentiles=percentiles,
	                            describe=True)
	out = dict(vis, url=maps.tile_url(img, vis), stretch=stretch, name=_rgb_name(spec, metric), unit=catalog.RGB_UNIT,
	           thumbnail=None, **_extent(regions))
	return _preview(out, whole, vis, regions, res, thumbnail, clip)


def _preview(out, img, vis, regions, res, path, clip=True, grey=None):
	"""The result OUT of a map ({'url', 'bounds'...}) with its PNG preview: IMG (not clipped yet) coloured with VIS,
	computed on the pixels of the data (RES metres) when they are bigger than those of the preview (see maps.coarse),
	then clipped to REGIONS (with CLIP) on the pixels of the preview, with their outline, written to PATH (if given); with GREY
	(the specification of the map), the pixels of REGIONS without data in grey, not transparent (white on a page, as the highest values of some ramps).
	The preview is only a picture of the map: if Earth Engine cannot make it, the map is there anyway (its tiles),
	with the reason in thumbnail_error (and thumbnail None)."""
	if not path:
		return out
	try:
		img = maps.coarse(img, res, out.get('bounds'))
		img = img.clipToCollection(regions) if clip else img
		grey = None if grey is None else maps.filled(regions, _kept_mask(grey, regions, res), res, out.get('bounds'))
		maps.thumbnail(maps.with_outline(img, vis, regions, grey=grey), regions.geometry().bounds(), None, path=path)
		out['thumbnail'] = path
	except (ee.EEException, OSError) as e:  # Earth Engine, or the network
		out['thumbnail'], out['thumbnail_error'] = None, str(e)
	return out


def _bounds(regions):
	"""[west, south, east, north] (degrees) of REGIONS."""
	ring = regions.geometry().bounds(1).getInfo()['coordinates'][0]
	return [min(p[0] for p in ring), min(p[1] for p in ring), max(p[0] for p in ring), max(p[1] for p in ring)]


MAX_EXTENTS = 200  # regions whose bounds a map gives, for the list of the map of the assistant


def _extent(regions):
	"""The bounds of REGIONS in the answer of a map, {'bounds': [w, s, e, n]}; for the assistant, whose map goes to each region,
	with two or more (and MAX_EXTENTS at most) also 'extents': [{'name', 'bounds'}], in the same request. Two features with the
	same name are one region."""
	if app() != 'assistant':
		return {'bounds': _bounds(regions)}
	each = regions.toList(MAX_EXTENTS + 1).map(
		lambda f: ee.List([ee.Feature(f).get('name'), ee.Feature(f).geometry(1).bounds(1).coordinates()]))
	try:
		found = ee.Dictionary({'all': regions.geometry().bounds(1).coordinates(), 'each': each}).getInfo()
	except ee.EEException:  # the list is an extra: the map has its bounds anyway
		return {'bounds': _bounds(regions)}
	box = lambda ring: [f(p[i] for p in ring) for f, i in ((min, 0), (min, 1), (max, 0), (max, 1))]  # noqa: E731
	out, boxes = {'bounds': box(found['all'][0])}, {}
	if len(found['each']) <= MAX_EXTENTS:
		for name, rings in found['each']:
			if name not in (None, '') and rings:
				boxes.setdefault(str(name), []).append(box(rings[0]))
		if len(boxes) > 1:
			out['extents'] = [{'name': k, 'bounds': [f(b[i] for b in v) for i, f in enumerate((min, min, max, max))]}
			                  for k, v in boxes.items()]
	return out


def variable_entry(spec):
	return variables.entry_of(spec) if variables.kind(spec) == 'catalog' else None


def diverging(spec):
	"""The colours of a change of the variable of SPEC (trends.diverging)."""
	if spec.get('index'):
		entry = variable_entry(spec)
		if entry:
			return trends.diverging(entry['index'])
	if coverage.drift_of(spec.get('collection'), spec.get('band')):  # the LST of MODIS by its ID, without its unit
		return trends.DIVERGING_TEMPERATURE
	if sensors.is_neutral(spec.get('collection'), variables.bands_of(spec)):  # the ARSL or the ALBEDO by their ID
		return trends.DIVERGING_NEUTRAL
	return trends.diverging(unit=spec.get('unit'))


def spread(spec):
	"""Whether the values of the map of SPEC are a spread (standard deviation, coefficient of variation: see
	composite.SPREAD), of the images or between the years, not in the range of the variable."""
	return any(str(m or '').strip().lower() in composite.SPREAD for m in (spec.get('metric'), _between(spec)))


def ramp_entry(spec):
	"""The catalog entry of SPEC for the colour ramp of its map (None outside the catalog): its palette, and the
	range of its values when Earth Engine cannot compute it, that of the variable or, for a spread (see spread), 0 to
	100 % for the coefficient of variation and 0 to half the range of the variable for the standard deviation, never on
	a logarithmic scale (maps.is_log): it is not the variable."""
	entry = variable_entry(spec)
	if entry is None or not spread(spec):
		if entry and spec.get('metric') == 'count' and (entry.get('class_colours') or entry.get('blue_below') is not None):
			return maps.neutral(entry)  # images: neither water nor land
		return entry
	entry = maps.neutral(entry)
	if catalog.is_cv(spec.get('metric'), _between(spec)):
		return dict(entry, minp=0, maxp=100)
	lo, hi = entry.get('minp'), entry.get('maxp')
	half = (hi - lo) / 2 if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) else 1
	return dict(entry, minp=0, maxp=half)


@_defaulted
def thumbnail(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
              interannual='mean', season=None, quality=None, vmin=None, vmax=None, palette=None, dimensions=768,
              path=None, percentiles=None, **source):
	"""PNG (bytes) of the map of a variable over REGION, with the outline of the region (its colour ramp, as
	map_layer: PERCENTILES of its values, default [1, 99], or VMIN and VMAX)."""
	spec, regions, whole, res = _build(region, variable, sensor, start, end, metric, temporal, interannual, season,
	                                   quality, False, None, source)
	warn_valid_area(region=region, variable=variable, sensor=sensor, **source)
	if variables.is_categorical(spec):  # the colour of each class
		vis = _class_map(spec, regions)[0]
	else:
		vis = maps.vis_params(whole.clipToCollection(regions), regions.geometry(), ramp_entry(spec), res, vmin, vmax,
		                      palette, percentiles=percentiles)
	bounds = _bounds(regions)
	img = maps.coarse(whole, res, bounds, dimensions).clipToCollection(regions)  # see maps.coarse
	grey = maps.filled(regions, _kept_mask(spec, regions, res), res, bounds, dimensions)  # the pixels without data
	return maps.thumbnail(maps.with_outline(img, vis, regions, grey=grey), regions.geometry().bounds(), None, dimensions, path)


@_cited
def timelapse(region, variable=None, sensor=None, start=None, end=None, step='annual', metric='median', season=None,
              quality=None, vmin=None, vmax=None, palette=None, dimensions=animation.DIMENSIONS, fps=animation.FPS,
              path=None, progress=None, percentiles=None, same_colours=True, **source):
	"""Animation of a variable over REGION (a timelapse, GIF or MP4 video): a frame per STEP ('annual', 'monthly',
	'16-day' or 'daily') of the period (and SEASON), each the METRIC of the images of the step on each pixel, coloured
	with one colour ramp for every frame (SAME_COLOURS, the default, so that the frames can be compared), stretched
	from the lowest of the first PERCENTILES (default [1, 99]: maps.STRETCH) of the frames to the highest of the second
	ones (maps.union: so a disturbance does not leave the frames before or after it in one colour; if Earth Engine cannot
	compute them, those of the map of animation.range_image), or from VMIN to VMAX; with SAME_COLOURS false, each frame between the percentiles of its own values over the region (each
	frame its own range, written on it: frames[i] min and max). Each frame has its date, the title, the ramp with its unit and the credits of the data (also
	those of the region) written on it; the pixels of the region without data in a step are light grey. At most
	animation.MAX_FRAMES frames of DIMENSIONS pixels (width or height of the map), FPS frames per second. PATH ends in
	.gif (default) or .mp4 (with ffmpeg). Earth Engine computes the colours of each frame on the same grid of web
	Mercator, several at a time (PROGRESS(done, total) after each), and they are joined in a GIF with their texts (see
	monitoreo.animation). Not for the fixed layers (elevation, slope, an image), which have no dates.
	Returns {'file' (the GIF or the MP4), 'gif', 'note' (why there is no MP4: without ffmpeg, the GIF only), 'frames':
	[{'date', 'end', 'label', 'images', 'min', 'max'}], 'n_frames', 'step', 'fps', 'dimensions', 'min', 'max' (the
	lowest and the highest of the ranges of the frames), 'palette', 'stretch' (how, see maps.stretch_of), 'name',
	'unit', 'bounds', 'scale' (m: the pixels on which the frames are computed, those of the frames or, if bigger, those
	of the data; see animation.pixel_size)}."""
	animation.check(step, dimensions=dimensions, fps=fps, path=path)
	pct = maps.check_percentiles(percentiles)
	animation.can_draw()
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_dates(spec, 'animations')
	composite.check_metric(metric)
	variables.check_step(spec, step, metric)  # the snow melt-out day: one per year, as the GPP
	steps = None if step == 'daily' else timeseries.bins(spec, step)  # the days with images need Earth Engine
	if steps is not None:
		animation.check(step, len(steps))
	regions = areas.region(region)
	geom = regions.geometry()
	if steps is None:
		steps = timeseries.bins(spec, step, geom)
		animation.check(step, len(steps))
	res = variables.native_scale(spec)
	bounds = _bounds(regions)
	variables.filled(spec, regions, steps, step)
	col, days = variables.collection(spec, geom, res), variables.sum_days(spec)
	coverage.filtered_warning(spec)
	entry = ramp_entry(spec)
	if same_colours or (vmin is not None and vmax is not None):  # one colour ramp for every frame
		values = [] if vmin is not None and vmax is not None else [
			variables.step_image(spec, col, a, b).clipToCollection(regions) for a, b in steps]
		vis, stretch = maps.union(values, geom, entry, res, vmin, vmax, palette, pct) or (None, None)
		if vis is None:  # not those of the frames: those of a single map
			whole = animation.range_image(col, steps, metric, variables.image(spec, geom, res), days).clipToCollection(regions)
			vis, stretch = maps.vis_params(whole, geom, entry, res, vmin, vmax, palette, percentiles=pct, describe=True)
			if stretch['method'] in ('percentiles', 'mixed'):
				stretch = dict(stretch, text=stretch['text'].replace('of the values of the map over the region', (
					'of the median of the frames' if str(metric).strip().lower() in animation.TOTALS else
					'of the map of the whole period')) + ': the same colours for every frame')
		visses = [vis] * len(steps)
	else:  # each frame between the percentiles of its own values (one request for all of them)
		ranges = maps.frame_ranges([variables.step_image(spec, col, a, b).clipToCollection(regions)
		                            for a, b in steps], geom, res, pct)
		default = maps.vis_params(None, None, entry, res, palette=palette, compute=False)  # a frame without values
		visses = [dict(default, min=float(vmin if vmin is not None else lo if lo is not None else default['min']),
		               max=float(vmax if vmax is not None else hi if hi is not None else default['max']))
		          for lo, hi in ranges]
		for v in visses:
			v['min'], v['max'] = maps.ordered(v['min'], v['max'], (vmin is not None, vmax is not None), 'a frame')
			v['palette'] = maps.ramp_between(entry, v['min'], v['max'], palette)[0]
		stretch = maps.frame_stretch(ranges, pct, vmin is not None, vmax is not None, log=any(
			maps.is_log(entry, v['min'], v['max'], palette) for v in visses))
		vis = dict(default, min=min(v['min'] for v in visses), max=max(v['max'] for v in visses))
		if (entry or {}).get('blue_below') is not None:  # its colours depend on its range
			vis['palette'] = maps.ramp_between(entry, vis['min'], vis['max'], palette)[0]
	frames = animation.frames(col, regions, steps, metric, visses, res, bounds, dimensions, days)
	pictures = animation.fetch_frames(frames, animation.frame_grid(bounds, dimensions), progress=progress)
	unmasked = variables.collection(dict(spec, resample='nearest', where=None, exclude_landcover=None), geom, 1e9)
	counts = ee.List([(composite.sharing(unmasked, a, b, days) if days else unmasked.filterDate(a, b)).size()
	                  for a, b in steps]).getInfo()
	if step != 'daily':  # the frames with a gap of the collection
		coverage.thin_warning(spec, coverage.thin(spec, steps, {a: n for (a, _), n in zip(steps, counts)}))
	names = [animation.label(step, a, b, spec.get('season')) for a, b in steps]
	labels = [label + ('' if n else ' · no images') for label, n in zip(names, counts)]
	path = path or _slug(f"animation_{_file_stem(variable, sensor, metric, start, end, source)}_{step}") + '.gif'
	unit = _unit(spec)
	name = _named(spec, metric)
	from .publish import unit_text
	cited = references.cite('timelapse', dict(source, region=region, variable=variable, sensor=sensor, start=start,
	                                          end=end, quality=quality))
	data = [f'Data: {coverage.source()}'] if coverage.source() else []  # where its values come from
	credits = '; '.join(data + ['MonitorEO', 'Google Earth Engine'] + list(cited.get('credits') or []))
	video = os.path.splitext(path)[1].lower() == '.mp4'
	# the bar of each frame: on a logarithmic axis if its colours are (maps.is_log)
	bars = [maps.legend_colours(v['palette'], v['min'], v['max']) if maps.is_log(entry, v['min'], v['max'], palette)
	        else v['palette'] for v in visses]
	gif = animation.write(pictures, os.path.splitext(path)[0] + '.gif' if video else path, labels,
	                      f"{name} · {STEP_NAMES.get(step, step)}", [v['min'] for v in visses],
	                      [v['max'] for v in visses], bars, unit_text(unit), credits, fps)
	note = None
	if video:  # without ffmpeg (or if it fails) the animation is its GIF, and the note says why there is no MP4
		try:
			animation.to_mp4(gif, path)
		except ValueError as e:
			path, note = gif, f'no MP4 video: {e}'
	return dict(vis, stretch=stretch, file=path, gif=gif, note=note, step=step, fps=float(fps), dimensions=int(dimensions), name=name, unit=unit,
	            bounds=bounds, scale=animation.pixel_size(bounds, dimensions, res), n_frames=len(steps),
	            frames=[{'date': a, 'end': b, 'label': label, 'images': n, 'min': v['min'], 'max': v['max']}
	                    for (a, b), label, n, v in zip(steps, names, counts, visses)])


STEP_NAMES = {'annual': 'a frame per year', 'monthly': 'a frame per month', '16-day': 'a frame per 16 days',
              'daily': 'a frame per day with images'}


REGION_STATS = catalog.REGION_STATS  # the statistics of region_stats by default
REGION_STATS_ZONES = catalog.REGION_STATS_ZONES  # and with zones


def _few_pixels(rows, spec, scale):
	"""Warn (coverage.FewPixelsWarning) of the regions of ROWS with few pixels of coarse data (timeseries.few_pixels)."""
	text = timeseries.few_pixels(rows, spec, scale)
	if text:
		coverage._warn(text, coverage.FewPixelsWarning)


@_cited
def region_stats(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
                 interannual='mean', season=None, quality=None, stats=None, scale=None, zones=None, csv=None,
                 chart=None, **source):
	"""Statistics over each feature of REGION of the map of a variable aggregated in time: STATS, any of mean,
	median, min, max, std (standard deviation), cv (coefficient of variation, in %: 100 × std / mean) and pN
	(percentile N, e.g. p5, p50, p95), for any variable, also the fixed layers (elevation, slope, topographic wetness
	index, WorldClim); by default REGION_STATS, and with ZONES REGION_STATS_ZONES (also p25 and p75).
	With ZONES, those of each zone of each feature instead: the classes of another variable cut at some values, e.g.
	the elevation bands {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [1500, 2000, 2500]} (also
	'metric', 'temporal', 'interannual' and 'period' of a variable with dates, by default aggregated over the period of
	the result, as the conditions of where), with the rows of every zone of every feature (zone, zone_label,
	zone_from, zone_to); a CSV of the rows and, with ZONES, a CHART (PNG) of the median (or else the mean, or the first
	statistic) of each zone and its percentiles 25 and 75 (or else 5 and 95, if STATS has them and not those; with
	neither, no band; its legend says which). The zones of a categorical layer (ECOREGION, BIOME) are its classes,
	without breaks, e.g. {'variable': 'BIOME', 'sensor': 'RESOLVE'} (optionally 'classes', the codes of those to
	keep): the rows of the classes with pixels in each feature (zone, its code; zone_label, its code and name); those
	whose pixels have no value there (e.g. left out by a condition of where) are not rows, but in 'empty_zones'.
	Those of a land cover map (see landcover_maps), {'landcover': 'CORINE', 'year': 2018} (its last year by default;
	optionally 'classes', the broad land covers to keep, e.g. ['trees', 'built']), are its broad land covers: on pixels
	more than twice as big as those of the map, the most frequent one of each pixel.
	A categorical layer as the variable has class codes, so its statistic is the majority class: STATS 'mode' (by
	default) and 'count', with mode_label (its code and name) in the rows; for the area of each class, area_by_class.
	So is an image of class codes given by its ID with categorical true (e.g. ESA/WorldCover/v200, band Map), without
	the names of its classes (no mode_label).
	{'rows': [{region, mean, std, cv, min, p5, p50, p95, max, n_pixels, coverage (without zones: the fraction of the pixels of
	the feature with data; a warning under a half)}], 'stats', 'scale', 'unit' (of the map: that of
	cv is %), 'title', 'csv', 'chart'}, and with the zones of classes 'empty_zones' ([{region, zone, zone_label}])."""
	klass = _categorical(variable, sensor, source)  # class codes: their statistic is the majority class
	codes = bool(klass) or bool(source.get('image') and variables.truthy(source.get('categorical')))
	stats = [stats] if isinstance(stats, str) else list(stats or (['mode'] if codes else REGION_STATS_ZONES if zones
	                                                                  else REGION_STATS))
	for s in stats:
		composite.check_metric(s)  # before Earth Engine
	if klass:
		categorical.check_stats(klass, stats)
	elif codes:
		_check_code_stats(source['image'], stats)
	zone_cuts = zones_of(zones)
	if zones and zones.get('all_pairs') is not None:
		raise ValueError('all_pairs is for the zones of trend_table, which compares them in pairs: leave it out')
	if zones and not (isinstance(zone_cuts, dict) and zone_cuts.get('landcover')):  # its metric, temporal, filters...
		_zone_spec(zones, {'period': [start, end] if start and end else None})  # refused before Earth Engine too
	spec, regions, img, res = _build(region, variable, sensor, start, end, metric, temporal, interannual, season,
	                                 quality, False, None, source)
	scale = scale or timeseries.auto_scale(spec, regions)
	red, names = composite.region_reducer(stats)
	crs = timeseries.region_crs(regions)
	native = timeseries.native_grid(spec, scale)  # MODIS at its resolution: on its own grid
	# coarse data (the climate): on finer pixels, each of theirs with the weight of its area in the region
	pixel = timeseries.fine_pixel(scale, areas.max_area(regions)) if timeseries.is_coarse(spec, scale) else scale
	grid = {'crs': native[0], 'crsTransform': native[1]} if native else {'scale': pixel, 'crs': crs}
	rows, empty = [], []
	if isinstance(zone_cuts, dict):  # the classes of a categorical layer or a land cover map: those with pixels
		if zone_cuts.get('landcover'):
			m, year, keys = zone_cuts['landcover']
			_landcover_used(m, year)
			zone = landcover.zone(m, year, keys, regions.geometry(), scale)
			names_of = {i: landcover.label(k) for i, k in landcover.zone_codes(keys).items()}
		else:
			zspec = _zone_spec(zones, spec)
			zentry = variables.entry_of(zspec)
			zone = _class_zone(zspec, regions.geometry(), scale, zone_cuts['classes'])
			names_of = None
		cover = zone_cuts['landcover'][0] if zone_cuts.get('landcover') else None
		fc = img.addBands(zone).reduceRegions(collection=regions, reducer=red.group(1, 'zone'), **grid,
		                                      tileScale=landcover.zone_tiles(cover, scale) if cover else 4)
		try:
			features = fc.getInfo()['features']
		except ee.EEException as e:
			text = landcover.zone_error(e, cover, scale) if cover else None
			if text:
				raise ValueError(text) from e
			raise
		for f in features:
			p = f['properties']
			for g in sorted(p.get('groups') or [], key=lambda g: int(round(g['zone']))):
				z = int(round(g['zone']))
				row = {'region': str(p.get('name')), 'zone': z,
				       'zone_label': names_of[z] if names_of else categorical.label(zentry, z), 'zone_from': None,
				       'zone_to': None}
				if not g.get('count'):  # its pixels have no value: left out by where or by the pixel filters
					empty.append({k: row[k] for k in ('region', 'zone', 'zone_label')})
					continue
				row.update({s: composite.value_of(g, s, names) for s in stats})
				row['n_pixels'] = g['count']
				rows.append(row)
	elif zone_cuts:
		zspec = _zone_spec(zones, spec)
		legend = classes.break_classes(zone_cuts, unit_text_of(_unit(zspec)))
		zone = classes.classify_breaks(variables.image(zspec, regions.geometry(), scale), zone_cuts)
		fc = img.addBands(zone).reduceRegions(collection=regions, reducer=red.group(1, 'zone'), **grid,
		                                      tileScale=4)
		for f in fc.getInfo()['features']:
			p = f['properties']
			by = {int(g['zone']): g for g in p.get('groups') or []}
			for z, label, lo, hi in legend:
				row = {'region': str(p.get('name')), 'zone': z, 'zone_label': label, 'zone_from': lo, 'zone_to': hi}
				row.update({s: composite.value_of(by.get(z, {}), s, names) for s in stats})
				row['n_pixels'] = by.get(z, {}).get('count', 0)
				rows.append(row)
	else:
		counted = regions
		if not codes:  # the pixels of each feature (those that where and exclude_landcover keep, on the pixels of the map), apart
			kept = variables.mask(spec, regions.geometry(), res) if variables.kind(spec) == 'catalog' or spec.get('where') or \
				spec.get('exclude_landcover') else None
			total = (kept if kept is not None else ee.Image(1)).rename('total')
			counted = regions.map(lambda f: ee.Feature(f).set('total_count', total.reduceRegion(
				red, ee.Feature(f).geometry(), **grid, maxPixels=1e13, tileScale=4).get('total' if stats == ['count'] else 'total_count')))
		fc = img.reduceRegions(collection=counted, reducer=red, **grid, tileScale=4)
		for f in fc.getInfo()['features']:
			p = f['properties']
			row = {'region': str(p.get('name'))}
			row.update({s: composite.value_of(p, s, names) for s in stats})
			row['n_pixels'] = p.get('count')
			if p.get('total_count') and p.get('count') is not None:
				row['coverage'] = min(p['count'] / p['total_count'], 1)
			rows.append(row)
		if metric != 'count':  # (not of the images counted)
			coverage.low_coverage_warning(spec, [(r['region'], r.get('coverage')) for r in rows], regions, scale)
	if pixel != scale:  # their area in pixels of the data
		for row in rows:
			row['n_pixels'] = timeseries.data_pixels(row['n_pixels'], scale, pixel)
			if 'count' in stats:
				row['count'] = row['n_pixels']
			if row.get('sum') is not None:
				row['sum'] *= (pixel / scale) ** 2
	if metric != 'count':  # (not of the images counted)
		_few_pixels(rows, spec, scale)
	if codes and 'mode' in stats:  # the majority class: its code (a whole number) and its name (none outside the catalog)
		for row in rows:
			mode = row.get('mode')
			row['mode'] = int(round(mode)) if mode is not None else None
			if klass:
				row['mode_label'] = categorical.label(klass, row['mode']) if mode is not None else None
	title = _named(spec, metric) + (f" by {zone_name(zones)}" if zone_cuts else '')
	out = {'rows': rows, 'stats': stats, 'scale': scale, 'unit': _unit(spec), 'title': title, 'csv': None, 'chart': None}
	if isinstance(zone_cuts, dict):
		out['empty_zones'] = empty
	if zone_cuts and not codes:
		out['ylabel'] = _ylabel(spec)
	if csv:
		columns = ['region'] + (['zone', 'zone_label', 'zone_from', 'zone_to'] if zone_cuts else []) + stats + \
			(['mode_label'] if klass and 'mode' in stats else []) + ['n_pixels'] + ([] if zone_cuts or codes else ['coverage'])
		out['csv'] = timeseries.write_csv(rows, csv, {'variable': _source_name(variable, source),
		                                              'sensor': sensor or '', 'unit': catalog.udunits(out['unit']),
		                                              'scale_m': scale}, columns)
	if chart and zone_cuts and rows and not codes:  # (no chart of class codes: the table says the class of each zone)
		try:
			charts.zones_png(rows, stats, chart, title, _ylabel(spec), zone_name(zones), source=coverage.source())
			out['chart'] = chart
		except ImportError:
			pass
	return out


@_cited
def transect(line, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
             interannual='mean', season=None, quality=None, spacing=None, points=100, scale=None, csv=None, chart=None,
             **source):
	"""Profile of the map of a variable (as map_layer, also the fixed layers) along LINE ([[lon, lat], ...], a GeoJSON
	LineString, or {'geojson': ...} of one), with the elevation of the Copernicus DEM: the line is cut in segments of
	SPACING metres (default: its length / POINTS, at least the pixel of the data), and each segment gets the mean of the
	pixels it crosses (those within half a pixel of it: a segment shorter than a pixel would get none), as the transects
	of geemap. Writes the table to CSV and a chart of the variable and the elevation
	along the line to CHART (PNG). Over the sea, where the elevation is 0 in the whole line, the rows, the table and
	the chart have no elevation.
	Returns {'rows': [{distance_m, lon, lat, value, elevation}], 'length_m', 'spacing', 'scale', 'unit', 'title', 'csv',
	'chart'}."""
	coords = transect_line(line)
	spec = make_spec(variable, sensor, start, end, metric=metric, temporal=temporal, interannual=interannual,
	                 season=season, quality=quality, **source)
	if variables.is_categorical(spec):  # the mean of class codes along a line means nothing
		e = variables.entry_of(spec)
		raise ValueError(f"{e['index']} ({e['sensor']}) is a categorical layer, whose values are class codes: no "
		                 'profile along a line (the mean of each segment); area_by_class gives the area of each class')
	if variables.has_classes(spec):
		raise ValueError(f"{spec['image']} has class codes (categorical): no profile along a line (the mean of each "
		                 'segment)')
	geom = ee.Geometry.LineString(coords)
	length = float(geom.length(1).getInfo())
	native = float(variables.native_scale(spec))
	step = float(spacing) if spacing else max(native, length / max(int(points), 2))
	cuts = transect_cuts(length, step)
	segments = ee.List(geom.cutLines(cuts, 1).geometries())
	n = len(cuts) + 1  # the segments wanted: the rows (Earth Engine may give one fewer, the last row then empty)
	half = float(scale or native) / 2

	def segment(i):
		g = ee.Geometry(segments.get(i))
		return ee.Feature(g.buffer(half, 1), {'i': i, 'centre': g.centroid(1).coordinates()})

	fc = ee.FeatureCollection(ee.List.sequence(0, segments.size().subtract(1)).map(segment))
	value = variables.image(spec, geom.buffer(step), scale or native).rename('value')
	dem = variables.image(make_spec('ELEVATION', 'Copernicus'), geom.buffer(step), 30).rename('elevation')
	stats = ee.Image.cat([value, dem]).reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=scale or native,
	                                                 crs=areas.utm_of(*coords[len(coords) // 2]), tileScale=4)
	got = {int(f['properties']['i']): f['properties'] for f in stats.getInfo()['features']}
	rows = []
	for i in range(n):
		p = got.get(i, {})
		a, b = (cuts[i - 1] if i else 0.0), (cuts[i] if i < len(cuts) else length)
		lon, lat = (p.get('centre') or [None, None])[:2]
		rows.append({'distance_m': (a + b) / 2, 'lon': lon, 'lat': lat, 'value': p.get('value'),
		             'elevation': p.get('elevation')})
	columns = TRANSECT_COLUMNS
	if charts.flat_at_sea_level(rows):
		columns = [c for c in columns if c != 'elevation']
		rows = [{k: v for k, v in r.items() if k != 'elevation'} for r in rows]
	title = f"{_named(spec, metric)} along a line of {length / 1000:.3g} km"
	out = {'rows': rows, 'length_m': length, 'spacing': step, 'scale': scale or native, 'unit': _unit(spec),
	       'ylabel': _ylabel(spec), 'title': title, 'csv': None, 'chart': None}
	if csv:
		out['csv'] = timeseries.write_csv(rows, csv, {'variable': _source_name(variable, source), 'sensor': sensor or '',
		                                              'unit': catalog.udunits(out['unit']), 'scale_m': out['scale']},
		                                  columns)
	if chart and rows:
		try:
			charts.transect_png(rows, chart, title, _ylabel(spec), source=coverage.source())
			out['chart'] = chart
		except ImportError:
			pass
	return out


TRANSECT_COLUMNS = ['distance_m', 'lon', 'lat', 'value', 'elevation']


def transect_cuts(length, step):
	"""The distances (m) where a line of LENGTH metres is cut every STEP metres: none within a millionth of a step of
	its end (with STEP = LENGTH / N, N × STEP may fall a hair short of LENGTH, and its cut would add a segment of 0 m)."""
	return [step * i for i in range(1, int(length // step) + 2) if step * i < length - step * 1e-6]


def transect_line(line):
	"""The [[lon, lat], ...] of LINE (a list of points, a GeoJSON LineString, a Feature of one, or {'geojson': ...}),
	or ValueError before Earth Engine."""
	if isinstance(line, str):
		try:
			line = json.loads(line)
		except ValueError:
			raise ValueError('the line is a list of points [[lon, lat], ...] or a GeoJSON LineString') from None
	if isinstance(line, dict):
		line = line.get('geojson', line)
		if isinstance(line, dict) and line.get('type') == 'Feature':
			line = line.get('geometry')
		if isinstance(line, dict) and line.get('type') == 'FeatureCollection' and line.get('features'):
			line = line['features'][0].get('geometry')
		if not (isinstance(line, dict) and line.get('type') == 'LineString'):
			raise ValueError('the line is a list of points [[lon, lat], ...] or a GeoJSON LineString')
		line = line.get('coordinates')
	try:
		coords = [[float(p[0]), float(p[1])] for p in line]
	except (TypeError, ValueError, IndexError):
		raise ValueError('the line is a list of points [[lon, lat], ...] or a GeoJSON LineString') from None
	if len(coords) < 2:
		raise ValueError('a line has two points or more')
	if any(not (-180 <= x <= 180 and -90 <= y <= 90) for x, y in coords):
		raise ValueError('the points of the line are [longitude, latitude] in degrees')
	return coords


def zones_of(zones):
	"""The breaks of ZONES (see region_stats), checked before Earth Engine, or None without zones; for the zones of a
	categorical layer (ECOREGION, BIOME: its classes, without breaks), {'classes': the codes of those kept, or None for
	all of them}; for those of a land cover map, {'landcover': (map, year, broad land covers)} (landcover.check_zones)."""
	if not zones:
		return None
	if isinstance(zones, dict) and landcover.is_landcover(zones):
		return {'landcover': landcover.check_zones(zones)}
	if not isinstance(zones, dict) or not (zones.get('variable') or zones.get('index')):
		raise ValueError('zones is a variable of the catalog and its breaks, e.g. {"variable": "ELEVATION", "sensor": '
		                 '"Copernicus", "breaks": [1500, 2000, 2500]}, or a categorical layer, whose classes are the '
		                 'zones: {"variable": "BIOME", "sensor": "RESOLVE"}, or a land cover map: {"landcover": '
		                 '"CORINE", "year": 2018}')
	unknown = set(zones) - {'variable', 'index', 'sensor', 'collection', 'breaks', 'metric', 'temporal', 'interannual',
	                        'period', 'quality', 'classes', 'all_pairs'}
	if unknown:
		raise ValueError(f"zones has unknown keys {', '.join(sorted(unknown))}: give variable, sensor and breaks (and "
		                 'metric, temporal, interannual or period for a variable with dates; classes for a categorical '
		                 'layer)')
	period = zones.get('period')
	if period and (not isinstance(period, (list, tuple)) or len(period) != 2):
		raise ValueError(f"the period of zones on {zones.get('variable') or zones.get('index')} is [start, end]")
	try:
		catalog.find(zones.get('variable') or zones.get('index'), zones.get('sensor'), zones.get('collection'))
	except KeyError as e:  # said before computing the map, not when its zones are made
		raise ValueError(f'zones: {e.args[0]}') from None
	if zones.get('metric'):
		composite.check_metric(zones['metric'])
	klass = _categorical(zones.get('variable') or zones.get('index'), zones.get('sensor'), zones)
	if klass:  # its classes are the zones
		if zones.get('breaks') not in (None, '', []):
			raise ValueError(f"the zones of {klass['index']} ({klass['sensor']}) are its classes (a categorical layer, of "
			                 'class codes): give no breaks (classes, optionally, the codes of those to keep)')
		cs = zones.get('classes')
		return {'classes': None if cs in (None, '', []) else categorical.check(klass, cs)}
	if zones.get('classes') not in (None, '', []):
		raise ValueError(f"classes are for the zones of a categorical layer (ECOREGION, BIOME): "
		                 f"{zones.get('variable') or zones.get('index')} takes breaks")
	return classes.check_breaks(zones.get('breaks') or [])


def zone_name(zones):
	"""The zones in words, e.g. «ELEVATION (Copernicus) bands», «BIOME (RESOLVE) classes», «land covers of CORINE Land
	Cover 2018»."""
	if landcover.is_landcover(zones):
		return landcover.zones_name(zones)
	v = zones.get('variable') or zones.get('index')
	kind = 'classes' if _categorical(v, zones.get('sensor'), zones) else 'bands'
	return f"{v} ({zones['sensor']}) {kind}" if zones.get('sensor') else f'{v} {kind}'


def _class_zone(zspec, region, scale, codes=None):
	"""The image of the zones of the categorical layer ZSPEC over REGION on pixels of SCALE metres (band 'zone': the code
	of the class of each pixel; on pixels more than twice as big as those of the layer, the majority class), only of
	the classes CODES if given (as zoneClass of the Earth Engine app)."""
	zone = variables.image(zspec, region, scale)
	if codes:
		zone = zone.remap(codes, codes)
	return zone.rename('zone')


def _zone_spec(zones, spec):
	"""The spec of the variable of ZONES: aggregated over its own period, or that of the result SPEC (none for the
	fixed layers), with its metric (by default the mean), as the conditions of where."""
	period = zones.get('period') or spec.get('period') or [None, None]
	zspec = make_spec(zones.get('variable') or zones.get('index'), zones.get('sensor'), *period,
	                  metric=zones.get('metric') or 'mean', temporal=zones.get('temporal') or 'period',
	                  interannual=zones.get('interannual') or 'mean', quality=zones.get('quality'),
	                  collection=zones.get('collection'))
	if not variables.is_static(zspec):
		if not zspec.get('period'):
			raise ValueError(f"the zones of {zones.get('variable')} need a period: give one to the result, or "
			                 '"period" to zones')
	return zspec


def unit_text_of(unit):
	"""The unit of the catalog as shown ('°C', '' if dimensionless): see monitoreo.publish.unit_text."""
	from .publish import unit_text
	return unit_text(unit)


STEPS_OF_AREAS = ('annual', 'monthly', '16-day')


def _check_area_step(mode, step, temporal, interannual=None):
	"""ValueError (before Earth Engine) if the classes of MODE (classes.mode_of, not a trend) do not take STEP, or not with the
	aggregation TEMPORAL of the map or its metric between the years, INTERANNUAL."""
	if not step:
		return
	if mode == 'landcover':
		raise ValueError('step is for the classes of a variable (breaks, trend): a land cover map has one map per year; for its '
		                 'changes, give year and other_year')
	if mode == 'classes':
		raise ValueError('step is for the classes of a variable with dates (breaks, trend), not for those of a categorical layer')
	if step not in STEPS_OF_AREAS:
		raise ValueError(f"unknown step {step} for the area by class: use {', '.join(STEPS_OF_AREAS)}")
	if temporal not in (None, '', 'period'):
		raise ValueError(f"temporal '{temporal}' gives one map of all the years, and step '{step}' a map of each step: give one of "
		                 'them (with step, metric is that of the images of each step)')
	if interannual not in (None, '', 'mean'):
		raise ValueError(f"interannual '{interannual}' is the metric between the years of a single map, and step '{step}' gives a map of "
		                 'each step: leave it out')


def _class_image(region, variable=None, sensor=None, start=None, end=None, metric=None, temporal='period', interannual='mean',
                 season=None, quality=None, landcover=None, year=None, breaks=None, trend=False, step=None, part=None,
                 alpha=0.05, test='mk', scale=None, min_years=None, fdr=None, **source):
	"""The image of the classes of area_by_class (its arguments, for one period), without computing their hectares: {'mode',
	'image' (band 'class': the code of each pixel, not clipped, masked without data), 'regions' (ee.FeatureCollection),
	'legend' ([(code, label, {more columns})]; None for a categorical layer, whose legend is that of its classes with area),
	'colours' ({label: hex}), 'spec' (None for a land cover map), 'extra' (the columns of every row), 'unit', 'title', 'scale'
	(m)} and, for a trend, 'years' (those of the period with data) and, with FDR, 'fdr' (its threshold: trends.fdr_threshold)."""
	klass = None if landcover else _categorical(variable, sensor, source)
	mode = classes.mode_of(landcover, breaks, trend, klass)
	fdr = _trend_fdr(fdr, mode, alpha)
	more = {}
	spec = None
	if mode == 'landcover':
		if source.get('where') or source.get('exclude_landcover'):
			raise ValueError('where is for the classes of a variable (breaks, trend), not for those of a land cover map')
		m, year = classes.landcover_map(landcover, year)
		_landcover_used(m, year)
		regions = areas.region(region)
		res = scale or classes.scale_for(float(m['m']), regions)
		img = classes.source(m, year, regions.geometry())  # the argument landcover hides the module of that name
		legend = [(code, f'{code} {name}', {'landcover': k}) for code, name, k in classes.landcover_classes(m)]
		colours = {label: classes.LANDCOVER_COLOURS.get(more['landcover'], '9e9e9e') for _, label, more in legend}
		extra, unit = {'map': m['name'], 'year': year}, ''
		title = f"Area of each class of {m['name']} {year}"
	elif mode == 'breaks':
		cuts = classes.check_breaks(breaks)
		metric = metric or 'median'
		spec, regions, value, res0 = _build(region, variable, sensor, start, end, metric, temporal, interannual,
		                                    season, quality, False, None, source)
		res = scale or classes.scale_for(float(res0), regions)
		unit = _unit(spec)
		from .publish import unit_text
		img = classes.classify_breaks(value, cuts)
		legend = [(c, label, {'value_from': lo, 'value_to': hi})
		          for c, label, lo, hi in classes.break_classes(cuts, unit_text(unit))]
		colours = dict(zip((label for _, label, _ in legend), classes.break_colours(cuts, ramp_entry(spec))))
		extra = {}
		title = f"Area of each class of {_named(spec, metric)}"
	elif mode == 'classes':  # its own classes, on its pixels of the data (the mode would favour the biggest classes)
		spec, regions, value, res0 = _build(region, variable, sensor, start, end, metric, temporal, interannual,
		                                    season, quality, False, None, source)
		res = scale or classes.scale_for(float(res0), regions)
		img = value.rename('class')
		legend, colours, extra, unit = None, {}, {}, ''  # the legend: the classes with area (after Earth Engine)
		title = f"Area of each class of {_named(spec, metric)}"
	else:
		metric = metric or 'mean'  # the metric of each year of the trends
		spec, regions, trend_img, part, native, name, unlimited, min_years, years = _trend(
			region, variable, sensor, start, end, step or 'annual', part, metric, season, quality, None, source, clip=False, test=test,
			min_years=min_years)
		if min_years > trends.MIN_YEARS:
			_few_years(unlimited, regions, native, min_years, years, sample=_p_sample(regions, native))
		res = scale or classes.scale_for(native, regions)
		if fdr:  # the same threshold as the map of the trend (trend_map): on the pixels of the data
			more['fdr'] = trends.fdr_threshold(trend_img, regions.geometry(), native, fdr, sample=_p_sample(regions, native))
			if not more['fdr']['m'] and timeseries.is_coarse(spec, res):  # no centre of a big pixel in a small region
				more['fdr'] = trends.fdr_threshold(trend_img, regions.geometry(), timeseries.fine_pixel(
					res, areas.max_area(regions)), fdr)
		more['years'] = years
		img = classes.classify_trend(trend_img, alpha, more.get('fdr'))
		legend = [(c, label, {}) for c, label, _ in classes.TREND]
		colours = {label: colour for _, label, colour in classes.trend_classes(diverging(spec))}
		extra, unit = {}, _unit(spec)
		title = f"Area of each class of the trend of {name} ({f'FDR q = {fdr:g}' if fdr else f'p < {alpha:g}'})"  # the name says the test
	return {'mode': mode, 'image': img, 'regions': regions, 'legend': legend, 'colours': colours, 'spec': spec, 'extra': extra,
	        'unit': unit, 'title': title, 'scale': res, **more}


def _trend_fdr(fdr, mode, alpha):
	"""FDR of the classes of MODE (classes.mode_of), checked before Earth Engine (trends.check_fdr): only for those of a trend, and
	instead of an ALPHA other than the default."""
	if fdr is None or fdr is False or fdr == '':  # not 0, which is an error (0 == False)
		return None
	if mode != 'trend':
		raise ValueError('fdr: only for the classes of the trend (trend)')
	return trends.check_fdr(fdr, None if alpha in (None, '', 0.05) else alpha)


def _areas_by_step(region, variable, sensor, start, end, metric, season, quality, breaks, step, scale, csv, chart, progress,
                   source):
	"""area_by_class of the variable cut at BREAKS in each STEP of the period (see its docstring)."""
	cuts = classes.check_breaks(breaks)
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_dates(spec, 'area by class in steps')
	variables.check_step(spec, step, metric)
	regions = areas.region(region)
	geom = regions.geometry()
	steps = timeseries.bins(spec, step)
	native = float(variables.native_scale(spec))
	res = scale or classes.scale_for(native, regions)
	crs = timeseries.region_crs(regions)
	unit = _unit(spec)
	legend = [(c, label, {'value_from': lo, 'value_to': hi})
	          for c, label, lo, hi in classes.break_classes(cuts, unit_text_of(unit))]
	colours = dict(zip((label for _, label, _ in legend), classes.break_colours(cuts, ramp_entry(spec))))
	partial = _warn_partial_sums(spec, step, metric)  # the totals with a part of their days
	coverage.filtered_warning(spec)
	variables.filled(spec, regions, steps, step)
	col = variables.collection(spec, geom, res)
	kept = variables.mask(spec, geom, res) if variables.kind(spec) == 'catalog' or spec.get('where') or \
		spec.get('exclude_landcover') else None
	images = [classes.with_no_data(classes.classify_breaks(variables.step_image(spec, col, a, b), cuts), kept) for a, b in steps]
	coarse = timeseries.is_coarse(spec, res)
	by_step = classes.hectares_steps(images, [c for c, _, _ in legend], regions, timeseries.fine_pixel(
		res, areas.max_area(regions)) if coarse else res, crs, progress)
	rows = classes.step_rows(steps, by_step, legend, variables.region_counts(spec, regions, steps))
	# as the steps of a time series: a row per region and step, with its hectares with data as the value
	n = len(legend)
	names = [name for name, _ in by_step[0]] if by_step else []  # those of the region, also repeated: 'name' has them numbered
	series = [{'region': names[i // (n * len(steps))], 'name': g[0]['region'], 'date': g[0]['date'],
	           'coverage': g[0]['coverage'] or 0, 'n_images': g[0]['n_images'],
	           'value': None if g[0]['ha'] is None else sum(r['ha'] for r in g)}
	          for i, g in ((i, rows[i:i + n]) for i in range(0, len(rows), n))]
	seen = timeseries.days_seen(spec, regions, steps, res)
	marked = [dict(r, seen=seen[(r['name'], r['date'])]) if (r['name'], r['date']) in seen else r for r in series]
	marked = coverage.mark_partial(spec, marked, steps, partial)
	_, partial_steps = _seen_in_part(spec, marked, step, None, None, regions, left_out=False, steps=steps, scale=res)
	cut = [s for s in classes.cut_steps(steps, step, spec['period'], spec.get('season')) if s[0] not in partial]
	text = classes.cut_text([s for s in cut if any(r['date'] == s[0] and r['value'] is not None for r in series)], step,
	                        spec.get('season'))
	if text:
		coverage._warn(text)
	not_whole = {(r['name'], r['date']) for r in marked if r.get('partial')} | {
		(r['name'], r['date']) for r in series if r['date'] in {a for a, _ in cut} and r['value'] is not None}
	seen_less = {(p['region'], p['step']) for p in partial_steps} - {(r['name'], r['date']) for r in series if r['value'] is None}
	for r in rows:
		r.update({k: 1 for k, those in (('partial', not_whole), ('low_coverage', seen_less)) if (r['region'], r['date']) in those})
	_few_pixels([{'region': r['name'], 'date': r['date'], 'n_pixels': (r['value'] or 0) * 1e4 / res ** 2} for r in series], spec,
	            res)
	title = f'Area of each class of {_title(spec)} | {step} {metric}'
	out = {'rows': rows, 'mode': 'breaks', 'step': step, **_own_season(spec), 'scale': res, 'unit': unit, 'title': title,
	       'csv': None, 'chart': None, 'summary': classes.summary(rows, step, spec.get('season')),
	       'n_steps': len(steps), 'classes': [{'class': c, 'label': label, 'colour': colours[label]} for c, label, _ in legend]}
	if partial_steps:
		out['partial_steps'] = partial_steps
	empty = classes.empty_steps(rows, step, spec.get('season'), {a for a, _ in coverage.not_filled(spec, steps)},
	                            (spec.get('quality') or {}).get('scene_clouds') is not None)
	if empty:
		out['empty_steps'] = empty
	if csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '', 'step': step, 'metric': metric, 'scale_m': res,
		        'period': '/'.join(spec['period'])}
		out['csv'] = timeseries.write_csv(rows, csv, meta, classes.COLUMNS['steps'] + [
			k for k in ('partial', 'low_coverage') if any(k in r for r in rows)])
	if chart and rows:
		try:
			charts.area_steps_png(rows, colours, chart, title, source=coverage.source(), step=step, season=spec.get('season'))
			out['chart'] = chart
		except ImportError:  # no matplotlib: the table and the CSV are still there
			pass
	return out


@_cited
def area_by_class(region, variable=None, sensor=None, start=None, end=None, metric=None, temporal='period',
                  interannual='mean', season=None, quality=None, landcover=None, year=None, breaks=None, trend=False,
                  step=None, part=None, alpha=0.05, test='mk', scale=None, csv=None, chart=None, other_year=None,
                  min_years=None, progress=None, fdr=None, **source):
	"""Hectares and % of each class over each feature of REGION (see monitoreo.classes), of one of:
	LANDCOVER, a land cover map of YEAR (see landcover_maps; default: its last year), each class of the map with its
	broad land cover; BREAKS, the map of a variable (as map_layer: METRIC, by default the median, TEMPORAL, INTERANNUAL;
	also the fixed layers) cut at those values, e.g. [0.2, 0.4, 0.6] (below 0.2, 0.2 to 0.4, 0.4 to 0.6, 0.6 or more);
	or TREND, the trend of a variable on each pixel (as trend_map: STEP, by default annual, PART and METRIC of each year, by
	default the mean), in significant
	decrease, no significant trend and significant increase (p-value below ALPHA of the trend test TEST: 'mk',
	'mk-ar1', 'hamed-rao' or 'tfpw', see trend_table), the pixels with data in fewer than MIN_YEARS years (see trend_map) counted
	as without data. With FDR (e.g. 0.1) instead of ALPHA, significant at that false discovery rate of Benjamini-Hochberg over all
	the pixels of the region, with the threshold p* of trend_map; or, for a categorical
	layer (ECOREGION, BIOME, sensor RESOLVE) without breaks nor trend, its own classes (mode 'classes'): those with area
	in some feature, the ecoregions with their biome (group, group_label) and the hectares of each biome
	('by_group'), with the colours of the classes. The area of each pixel is
	its true area, on pixels of SCALE metres (default: those of the data, bigger over big regions); the % is of the
	area with a class (the pixels without data are not counted). Writes the table to CSV and a bar chart to CHART (PNG).
	With a land cover map and OTHER_YEAR, its changes from YEAR to OTHER_YEAR instead (see monitoreo.classes): the
	hectares of each pair of classes (mode 'transitions'), 'by_landcover' (those of each pair of broad land covers),
	'changed_ha' and 'unchanged_ha' of each region, and a Sankey diagram of the broad land covers in CHART (of the
	first feature of the region, named in its title, when it has several); features with the same name are numbered
	('Sierra Nevada (2)'). Those of CORINE mix changes on the ground with changes of method of its maps: a warning says it, and
	'by_pair' has the hectares that differ between each two consecutive maps of the period ([{region, year, other_year, ha,
	percent}]), to see in which pair most of the change is.
	With BREAKS and a STEP ('annual', 'monthly' or '16-day'), the classes through time, e.g. the hectares of the open water of a
	reservoir each September (NDWI, BREAKS [0], STEP 'annual', SEASON ['09-01', '09-30']): the METRIC of the images of each
	step of the period (and SEASON) on each pixel, cut at the breaks. The rows have also date (the first day of the step),
	no_data_ha (the hectares of the region without data in it) and n_images, and partial (1) in those of an incomplete step
	and low_coverage (1) in those of a step that sees less than 0.8 of what the best step of their region sees, or few of its days;
	the features with the same name are numbered. The answer has also 'step', 'season', 'summary' (the first, lowest, highest
	and last step of each class, the changes between them and, with the step 'annual' and classes.TREND_YEARS years or more, the trend of
	its hectares: monitoreo.classes.summary) and 'partial_steps' (those of
	low_coverage or without data, as in time_series) and 'empty_steps' (why those without hectares have none:
	monitoreo.classes.empty_steps); give the changes of the summary in ha and in %; the summary leaves out the partial and the low_coverage ones; CHART is a line of the hectares per class. PROGRESS(done, total): the steps computed. Without a STEP, a
	single table of the whole period.
	With TREND, the answer has also by_chance (monitoreo.classes.by_chance): the hectares that would be significant if no pixel had
	a trend, ALPHA of those tested (less with few years: classes.chance_share), half of them in each direction (also by_chance_ha, in the rows of both) or, with FDR, those
	of the significant ones expected to be false; its 'text' says it in a line. And, with FDR, fdr (the threshold, as trend_map).
	With BREAKS or TREND, each row also has coverage: the fraction of the area of the feature (what where and
	exclude_landcover keep) that has data. Below classes.MIN_COVERAGE a warning says so, since the hectares are only those
	of that part; without any data, ha is None, not 0.
	Returns {'rows': [{region, class, label, ..., ha, percent}] (every class in each feature, also in the features with
	the same name), 'mode', 'classes': [{class, label, colour}], 'scale', 'unit', 'title', 'csv', 'chart'} and, for a
	land cover map, 'by_landcover' (the hectares of each broad land cover in each feature)."""
	klass = None if landcover else _categorical(variable, sensor, source)
	mode = classes.mode_of(landcover, breaks, trend, klass)
	step = step or None
	if mode != 'trend':  # an option that the classes do not take is an error, never ignored
		_check_area_step(mode, step, temporal, interannual)
		given = [k for k, v in (('part', part), ('min_years', min_years), ('fdr', fdr)) if v is not None and v is not False and v != ''] + [
			k for k, v, usual in (('alpha', alpha, 0.05), ('test', test, 'mk')) if v not in (None, '', usual)]
		if given:
			raise ValueError(f"{' and '.join(given)}: only for the classes of the trend (trend)"
			                 + ('; for a part of the year, give a season' if 'part' in given and mode == 'breaks' else ''))
	if mode != 'landcover' and year not in (None, ''):
		raise ValueError('year is for the classes of a land cover map (landcover): for a variable, give start and end')
	if mode == 'landcover' and (variable or sensor or source.get('collection') or source.get('image')):
		raise ValueError('a land cover map has its own classes: give landcover and year, without a variable nor sensor')
	if other_year not in (None, ''):
		if mode != 'landcover':
			raise ValueError('other_year is for the changes of a land cover map between two years (with landcover)')
		return _transitions(region, landcover, year, other_year, scale, csv, chart, source)  # the map, by its key
	if step and mode == 'breaks':
		return _areas_by_step(region, variable, sensor, start, end, metric or 'median', season, quality, breaks, step, scale, csv,
		                      chart, progress, source)
	made = _class_image(region, variable, sensor, start, end, metric, temporal, interannual, season, quality, landcover, year,
	                    breaks, trend, step, part, alpha, test, scale, min_years, fdr, **source)
	spec, regions, img, legend, colours, extra, unit, title, res = (made[k] for k in (
		'spec', 'regions', 'image', 'legend', 'colours', 'extra', 'unit', 'title', 'scale'))
	crs = timeseries.region_crs(regions)
	coarse = mode != 'landcover' and timeseries.is_coarse(spec, res)  # the climate: on finer pixels, as region_stats
	covered = mode in ('breaks', 'trend')  # the area without data too, to tell it from that of no class
	if covered:
		img = classes.with_no_data(img, variables.mask(spec, regions.geometry(), res)
		                           if variables.kind(spec) == 'catalog' or spec.get('where') or spec.get('exclude_landcover') else None)
	ha = classes.hectares(img, regions, timeseries.fine_pixel(res, areas.max_area(regions)) if coarse else res, crs)
	ha, cover = classes.split_no_data(ha) if covered else (ha, None)
	group = None
	if mode == 'classes':  # the classes with area in some feature, each with its colour (and its group: the biome)
		group = categorical.group_entry(klass)
		present = sorted({c for _, by in ha for c, h in by.items() if h})
		legend = [(c, categorical.label(klass, c), {} if group is None else
		           {'group': categorical.group_of(klass, c),
		            'group_label': categorical.label(group, categorical.group_of(klass, c))}) for c in present]
		colours = {label: categorical.colour(klass, c) for c, label, _ in legend}
	rows = classes.rows(ha, legend, extra, cover)
	chance = None
	if mode == 'trend':
		chance = classes.by_chance(ha, alpha, str(test or 'mk').lower(), made['years'], made.get('fdr'))
		if not made.get('fdr'):
			rows = classes.add_chance(rows, classes.chance_share(alpha, str(test or 'mk').lower(), made['years']))
	if covered:
		text = classes.low_coverage([(name, c) for (name, _), c in zip(ha, cover)])
		if text:
			coverage._warn(text, coverage.LowCoverageWarning)
	if mode != 'landcover':  # the area with data of each feature, in pixels
		_few_pixels([{'region': name, 'n_pixels': sum(by.values()) * 1e4 / res ** 2} for name, by in ha], spec, res)
	out = {'rows': rows, 'mode': mode, 'scale': res, 'unit': unit, 'title': title, 'csv': None, 'chart': None,
	       'classes': [{'class': c, 'label': label, 'colour': colours.get(label)} for c, label, _ in legend]}
	if mode == 'landcover':
		out['by_landcover'] = classes.by_landcover(ha, legend)
	if group is not None:
		out['by_group'] = classes.by_group(ha, legend, group)
	if chance:
		out['by_chance'] = dict(chance, text=classes.chance_text(chance))
	if made.get('fdr'):
		out['fdr'] = made['fdr']
	if csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '', 'scale_m': res}
		if mode != 'landcover' and spec.get('period') and not variables.is_static(spec):
			meta['period'] = '/'.join(spec['period'])
		columns = [c for c in classes.COLUMNS[mode] if (group is not None or c not in ('group', 'group_label')) and (
			c != 'by_chance_ha' or not made.get('fdr'))]
		out['csv'] = timeseries.write_csv(rows, csv, meta if mode != 'landcover' else {'scale_m': res}, columns)
	if chart and rows:
		try:
			charts.areas_png(rows, colours, chart, title, source=coverage.source())
			out['chart'] = chart
		except ImportError:  # no matplotlib: the table and the CSV are still there
			pass
	return out


def _transitions(region, key, year, other_year, scale, csv, chart, source):
	"""The changes of the land cover map KEY from YEAR to OTHER_YEAR (see area_by_class)."""
	if source.get('where') or source.get('exclude_landcover') or source.get('collection') or source.get('image'):
		raise ValueError('the changes of a land cover map take no variable nor where')
	m, year = classes.landcover_map(key, year)
	_, other = classes.landcover_map(key, other_year)
	if other == year:
		raise ValueError(f'give two different years of {m["name"]}: year and other_year')
	_landcover_used(m, year)
	_landcover_used(m, other)
	regions = areas.region(region)
	res = scale or classes.scale_for(float(m['m']), regions)
	geom = regions.geometry()
	first, last = classes.source(m, year, geom), classes.source(m, other, geom)
	img = classes.pairs(first, last)
	years = classes.maps_between(m, year, other) if m['key'] in landcover.METHOD_CHANGES else []
	if years:  # also in which pairs of consecutive maps each pixel differs, in the same request
		img = classes.with_steps(img, [{year: first, other: last}[y] if y in (year, other) else classes.source(m, y, geom)
		                               for y in years])
	ha = classes.hectares(img, regions, res, timeseries.region_crs(regions))
	by_pair = None
	if years:
		ha, by_pair = classes.split_steps(ha, years)
	rows = classes.transition_rows(ha, m, year, other)
	broad = classes.broad_transitions(rows)
	change = classes.changed(rows)
	title = f"Changes of the classes of {m['name']} from {year} to {other}"
	labels = {c['key']: landcover.label(c['key']) for c in landcover.classes()}  # the module: no argument hides it
	out = {'rows': rows, 'mode': 'transitions', 'by_landcover': broad, 'scale': res, 'unit': '', 'title': title,
	       'csv': None, 'chart': None, 'year': year, 'other_year': other,
	       'changed_ha': {k: v[0] for k, v in change.items()}, 'unchanged_ha': {k: v[1] for k, v in change.items()},
	       'classes': [{'class': k, 'label': labels[k], 'colour': classes.LANDCOVER_COLOURS.get(k)} for k in labels]}
	if years:
		out.update(by_pair=by_pair, _methods=['landcover_changes'])
		mixed = classes.method_warning(m, year, other, by_pair, change)
		if mixed:
			coverage._warn(mixed, coverage.LandcoverMethodWarning)
	if csv:
		out['csv'] = timeseries.write_csv(rows, csv, {'scale_m': res}, classes.COLUMNS['transitions'])
	first = next(iter(change), None)  # the first feature of the region with data (the first rows of the CSV)
	if chart and first is not None:
		try:
			charts.sankey_png([(r['from_label'], r['to_label'], r['ha']) for r in broad if r['region'] == first],
			                  {labels[k]: c for k, c in classes.LANDCOVER_COLOURS.items() if k in labels}, chart,
			                  f'{title}: broad land covers' + (f' ({first})' if len(change) > 1 else ''),
			                  (str(year), str(other)), source=coverage.source(), note=classes.chart_note(by_pair, first))
			out['chart'] = chart
		except ImportError:
			pass
	return out


def _landcover_used(m, year):
	"""Note that the values of the call come from the land cover map M of YEAR (its dataset of that year, see
	landcover.dataset): its data_source and the line «Data: ...» of its chart (see monitoreo.coverage)."""
	coverage.used({'image': landcover.dataset(m, year)})


@_cited
def class_map(region, variable=None, sensor=None, start=None, end=None, metric=None, temporal='period',
              interannual='mean', season=None, quality=None, landcover=None, year=None, breaks=None, trend=False,
              step=None, part=None, alpha=0.05, test='mk', scale=None, min_years=None, clip=True, thumbnail=None,
              fdr=None, **source):
	"""Map of the classes whose hectares area_by_class gives over REGION, with its arguments and its colours (of one
	period: not by steps, nor the changes of a land cover map, which are the maps of its two years), to check that the
	hectares are those of what they should be: the water of a reservoir and not the shadows of its hills.
	Returns {'url' (its Earth Engine tiles, as map_layer), 'classes' ([{'value', 'label', 'color'}]: its legend, every
	class of the breaks, of the trend or of the land cover map), 'bounds', 'mode', 'name', 'unit', 'scale' (the pixel of
	the hectares), 'thumbnail' (its PNG preview, written to THUMBNAIL if given)}. From afar, Earth Engine draws the map
	with bigger pixels than those of the hectares: zoom in to see each one. A categorical layer without breaks nor
	trend (ECOREGION, BIOME) is the map of map_layer."""
	c = _class_image(region, variable, sensor, start, end, metric, temporal, interannual, season, quality, landcover, year,
	                 breaks, trend, step, part, alpha, test, scale, min_years, fdr, **source)
	if c['mode'] == 'classes':
		return map_layer(region, variable, sensor, start, end, metric or 'mode', temporal, interannual, season, quality,
		                 clip=clip, thumbnail=thumbnail, **source)
	codes = [code for code, _, _ in c['legend']]
	palette = [str(c['colours'].get(label) or '9e9e9e').lstrip('#') for _, label, _ in c['legend']]
	img = c['image'].remap(codes, list(range(len(codes)))).rename('class')  # the codes of a land cover map have gaps
	vis = {'min': 0, 'max': max(1, len(codes) - 1), 'palette': palette if len(palette) > 1 else palette * 2}
	regions = c['regions']
	shown = img.clipToCollection(regions) if clip else img
	out = {'url': maps.tile_url(shown, vis), 'classes': [
		{'value': code, 'label': label, 'color': f'#{colour}'} for (code, label, _), colour in zip(c['legend'], palette)],
		**_extent(regions), 'mode': c['mode'], 'name': c['title'], 'unit': c['unit'], 'scale': c['scale'],
		'thumbnail': None, **({'fdr': c['fdr']} if c.get('fdr') else {})}
	return _preview(out, img, vis, regions, c['scale'], thumbnail, clip)


# Exports -----------------------------------------------------------------------------------------------------------
# Exports -----------------------------------------------------------------------------------------------------------

@_cited
def export_image(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
                 interannual='mean', season=None, quality=None, resolution=None, crs='auto', folder='MonitorEO',
                 name=None, clip=True, **source):
	"""Export the map of a variable over REGION to a GeoTIFF in FOLDER of Google Drive, on a grid of RESOLUTION
	metres (default: that of the data) in CRS ('auto' = WGS 84 / UTM of the centre of the region, or EPSG:6933 for a
	region wider than 40 degrees of longitude: see areas.auto_crs).
	Returns {'operation', 'file', 'folder', 'grid'}."""
	spec, regions, img, res = _build(region, variable, sensor, start, end, metric, temporal, interannual, season,
	                                 quality, clip, resolution, source)
	grid = _grid(regions, res, crs)
	name = _slug(name or _file_stem(variable, sensor, metric, start, end, source))
	op = drive.export(img, grid, name, folder, _project)
	return {'operation': op, 'file': name + '.tif', 'folder': folder, 'grid': grid.describe()}


def _grid(regions, res, crs):
	"""Grid of RES metres in CRS ('auto' = WGS 84 / UTM of the centre or, for regions too wide for one, an equal-area
	CRS in metres: areas.auto_crs) that covers REGIONS."""
	geom = regions.geometry()
	if str(crs).lower() == 'auto':
		crs = areas.auto_crs(geom, 1)
	ring = geom.bounds(res, crs).getInfo()['coordinates'][0]
	xs, ys = [p[0] for p in ring], [p[1] for p in ring]
	return Grid.around(crs, res, min(xs), min(ys), max(xs), max(ys))


def _what(variable, sensor, source):
	"""The variable of a file name: 'NDVI_Modis', or the end of the ID of the data of Earth Engine and its band
	('TERRACLIMATE_pr'), or the reducer of its bands ('TERRACLIMATE_sum_aet_def': see variable.band_stem)."""
	if not variable and (source.get('collection') or source.get('image')):
		from . import assets  # the ID as the tools take it (ee.ImageCollection("X") is X), as the MCP server names it
		asset = assets.normalize(source.get('collection') or source.get('image')).rstrip('/').split('/')[-1]
		return '_'.join(str(x) for x in (asset, variables.band_stem(source), source.get('terrain')) if x)
	return f"{variable}_{sensor or ''}"


def _file_stem(variable, sensor, metric, start, end, source):
	if not variable and (source.get('collection') or source.get('image')):  # data of Earth Engine: the end of the ID
		what = _what(variable, sensor, source)
		return what if source.get('image') else f'{what}_{metric}_{start}_{end}'  # a fixed image: no metric nor period
	try:
		static = bool(variable) and bool(catalog.find(variable, sensor, source.get('collection'), source.get('ref'))
		                                 .get('static'))
	except KeyError:
		static = False
	if static:  # a fixed layer (elevation, slope): no metric nor period
		return f'{variable}_{sensor}'
	return f"{variable}_{sensor or ''}_{metric}_{start}_{end}"


@_cited
def download_image(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
                   interannual='mean', season=None, quality=None, resolution=None, crs='auto', path=None, clip=True,
                   max_pixels=None, tile=512, workers=8, progress=None, vmin=None, vmax=None, percentiles=None,
                   **source):
	"""Download the map of a variable over REGION to the GeoTIFF PATH (float32, NoData -9999) on a grid of RESOLUTION
	metres (default: that of the data; in a large area, 1 to 10 km, see areas.default_scale) in CRS ('auto' = WGS 84 /
	UTM of the centre of the region, or EPSG:6933 for a region wider than 40 degrees of longitude), directly: Earth Engine computes it in tiles of TILE pixels, WORKERS at
	a time (PROGRESS(done, total) after each one). With MAX_PIXELS, a grid with more pixels gets a pixel 2, 3, ... times
	bigger. Fine for small regions; for big ones at full resolution, export_image (Google Drive).
	A categorical layer (ECOREGION, BIOME) has class codes: on pixels more than twice as big as those of the data, the
	majority class (see monitoreo.categorical), and classes (the legend of the classes in the file, [{'value', 'label',
	'color'}]) instead of min, max and palette (None).
	The colours to show it (min, max: those of its preview, its README and the style of QGIS), as the maps of
	MonitorEO: the PERCENTILES (default [1, 99]) of the values of the file, or VMIN and VMAX; stretch says how.
	Returns {'file', 'grid', 'resolution', 'native_resolution' (that of the data), 'images', 'name', 'unit', 'min',
	'max', 'palette', 'stretch', 'no_data' (with CLIP; see map_layer)}."""
	areas.need_gdal()  # before Earth Engine
	pct = maps.check_percentiles(percentiles)
	spec = make_spec(variable, sensor, start, end, metric=metric, temporal=temporal, interannual=interannual,
	                 season=season, quality=quality, **source)
	regions = areas.region(region)
	native = float(variables.native_scale(spec))
	grid, res = _fit_grid(regions, resolution, crs, max_pixels, native)
	img = variables.image(spec, regions.geometry(), res)
	if clip:
		img = img.clipToCollection(regions)
	path = path or _slug(_file_stem(variable, sensor, metric, start, end, source)) + '.tif'
	desc = variables.describe(spec)
	download(img, grid, path, tile=tile, workers=workers, progress=progress,
	         metadata={'source': 'Google Earth Engine', 'monitoreo': json.dumps(desc, default=str)})
	out = {'file': path, 'grid': grid.describe(), 'resolution': res, 'native_resolution': native,
	       'images': variables.n_images(spec, regions.geometry()), 'name': _named(spec, metric), 'unit': _unit(spec),
	       **(_file_no_data(spec, path, grid, regions, res) if clip else {})}
	if variables.is_categorical(spec):  # class codes: the legend of the classes in the file
		return dict(out, min=None, max=None, palette=None,
		            classes=categorical.legend(variables.entry_of(spec), _values(path)))
	colours, stretch = _file_colours(path, pct, vmin, vmax)
	entry = ramp_entry(spec)
	palette, log = maps.ramp_between(entry, colours['min'], colours['max'])
	if (entry or {}).get('blue_below') is not None and stretch and colours['min'] is not None:
		stretch = dict(stretch, blue_below=entry['blue_below'])  # the palette is made for this range (QGIS)
	if log:
		stretch = maps.stretch_of(stretch.get('over'), pct, vmin is not None, vmax is not None, log=True)
	return dict(out, **colours, palette=palette, stretch=stretch)


@_cited
def download_rgb(region, variable=None, sensor=None, start=None, end=None, metric='median', temporal='period',
                 interannual='mean', season=None, quality=None, resolution=None, crs='auto', path=None, clip=True,
                 max_pixels=None, tile=512, workers=8, progress=None, percentiles=None, vmin=None, vmax=None,
                 **source):
	"""Download the true colour of the images of a variable over REGION (see rgb_map: the red, green and blue surface
	reflectance of the same images and pixels as its map, with the same metric) to the GeoTIFF PATH: three bands, red,
	green and blue (float32 reflectance, NoData -9999), on the same grid as download_image with the same arguments
	(RESOLUTION, CRS, MAX_PIXELS: see download_image).
	Returns {'file', 'grid', 'resolution', 'native_resolution', 'images', 'name', 'unit', 'bands', 'min', 'max' (the
	lowest percentile 2 and the highest percentile 98 of the three bands, or of the PERCENTILES given, or VMIN and VMAX
	(reflectance): the range to show them together), 'stretch'}."""
	areas.need_gdal()  # before Earth Engine
	lo_p, hi_p = maps.check_percentiles(percentiles, maps.RGB_STRETCH)
	spec = make_spec(variable, sensor, start, end, metric=metric, temporal=temporal, interannual=interannual,
	                 season=season, quality=quality, **source)
	variables.check_rgb(spec)  # before Earth Engine
	regions = areas.region(region)
	native = float(variables.native_scale(spec))
	grid, res = _fit_grid(regions, resolution, crs, max_pixels, native)
	img = variables.image(spec, regions.geometry(), res, rgb=True)
	if clip:
		img = img.clipToCollection(regions)
	path = path or _slug(_file_stem(variable, sensor, metric, start, end, source) + '_RGB') + '.tif'
	desc = variables.describe(spec, rgb=True)
	download(img, grid, path, tile=tile, workers=workers, progress=progress, bands=sensors.RGB_BANDS,
	         metadata={'source': 'Google Earth Engine', 'monitoreo': json.dumps(desc, default=str)})
	stretch = [_percentiles(path, lo_p, hi_p, b) for b in (1, 2, 3)] if vmin is None or vmax is None else []
	lows, highs = [lo for lo, _ in stretch if lo is not None], [hi for _, hi in stretch if hi is not None]
	lows, highs = ([float(vmin)] if vmin is not None else lows), ([float(vmax)] if vmax is not None else highs)
	return {'file': path, 'grid': grid.describe(), 'resolution': res, 'native_resolution': native,
	        'images': variables.n_images(spec, regions.geometry()), 'name': _rgb_name(spec, metric),
	        'unit': catalog.RGB_UNIT, 'bands': list(sensors.RGB_BANDS), 'min': min(lows) if lows else None,
	        'max': max(highs) if highs else None,
	        'stretch': maps.stretch_of('the red, green and blue reflectance of the file (one range for the three bands)',
	                                   (lo_p, hi_p), vmin is not None, vmax is not None)}


def _default_grid(regions, resolution, crs, native):
	"""(grid, pixel size) of a map of REGIONS: pixels of RESOLUTION m if given; else those of the data, NATIVE, or for a
	large area (more than areas.LARGE_AREA_KM2), 1 to 10 km, as its statistics (areas.default_scale). The area of its
	biggest feature is asked of Earth Engine only when the bounds of the region (those of the grid) are of a large area:
	a region is never bigger than its bounds."""
	res = float(resolution or native)
	grid = _grid(regions, res, crs)
	if not resolution and areas.is_large(grid.pixels * res ** 2):
		area = areas.max_area(regions)
		if areas.is_large(area):
			res = areas.default_scale(res, area, timeseries.TARGET_PIXELS)
			grid = _grid(regions, res, grid.crs)
	return grid, res


def _fit_grid(regions, resolution, crs, max_pixels=None, native=None):
	"""(grid, pixel size) of REGIONS: pixels of RESOLUTION m (default: those of the data, NATIVE, or 1 to 10 km in a
	large area, see _default_grid), or 2, 3, ... times bigger if the grid has more than MAX_PIXELS."""
	grid, res = _default_grid(regions, resolution, crs, native)
	if max_pixels and grid.pixels > max_pixels:
		res *= math.ceil(math.sqrt(grid.pixels / max_pixels))
		grid = _grid(regions, res, grid.crs)
	return grid, res


class TooManyPixels(ValueError):
	"""The map of a region on the pixels of the data would have more pixels than a tool downloads (see check_pixels).
	Its attributes: pixels (of the grid), max_pixels, resolution (m), excess (% over max_pixels), share (the % of
	the extent of the region that would fit) and sensors ([{'sensor', 'resolution', 'pixels'}] of the same variable whose
	map fits, from the finest pixels)."""

	def __init__(self, pixels, max_pixels, resolution, sensors=()):
		self.pixels, self.max_pixels, self.resolution, self.sensors = pixels, max_pixels, resolution, list(sensors)
		self.excess = -(-100 * (pixels - max_pixels) // max_pixels)  # rounded up, in integers (no floating error)
		share = 100 * max_pixels / pixels  # rounded down to 2 significant digits: a region of that share fits
		step = 10 ** (math.floor(math.log10(share)) - 1)
		self.share = math.floor(share / step + 1e-9) * step
		fit = ', '.join(f"{s['sensor']} ({s['resolution']:g} m)" for s in self.sensors)
		super().__init__(
			f'the map at {resolution:g} m, the pixels of the data, would have {pixels:,} pixels: {self.excess:,}% more '
			f'than the {max_pixels:,} that can be downloaded. Choose '
			+ (f'another sensor ({fit}), ' if fit else '')
			+ f'a region with at most {self.share:g}% of its extent, or export the map to Google Drive (no limit)')


def check_pixels(region, max_pixels, variable=None, sensor=None, resolution=None, crs='auto', sensors=None, rgb=False,
                 **opts):
	"""Before computing the map of REGION to download (download_image, download_rgb, download_trend,
	download_comparison, burn_severity), whether its grid with pixels of RESOLUTION m (default: those of the data;
	in a large area, 1 to 10 km, see areas.default_scale) has at most MAX_PIXELS pixels. Only the bounds of the region
	(and, when they are of a large area, the area of its biggest feature) are asked of Earth Engine, nothing is
	computed.
	OPTS: the other arguments of the variable (those of make_spec; the rest are ignored). If it fits, returns
	{'pixels', 'max_pixels', 'resolution'}; if not, raises TooManyPixels, which says by how much the map exceeds the
	limit and what to change: the other sensors of the same variable (only those of SENSORS, if given, and with RGB
	only those with a true colour) whose map fits, a smaller region or the export to Google Drive. The period does not
	change the pixels of a map."""
	known = inspect.signature(make_spec).parameters
	spec = make_spec(variable, sensor, **{k: v for k, v in opts.items() if k in known})
	grid, res = _default_grid(areas.region(region), resolution, crs, variables.native_scale(spec))
	if grid.pixels <= max_pixels:
		return {'pixels': grid.pixels, 'max_pixels': max_pixels, 'resolution': res}
	fit = {}  # of each other sensor of the variable, its finest pixels whose map fits
	if variables.kind(spec) == 'catalog':
		from . import sensors as sensors_  # (SENSORS, the argument, hides the module)
		entry = variables.entry_of(spec)
		allowed = {catalog.name_key(s) for s in sensors} if sensors else None
		for e in catalog.variables():
			key = catalog.name_key(e['sensor'])
			if (e['index'] != entry['index'] or key == catalog.name_key(entry['sensor']) or not e.get('m')
			        or (allowed is not None and key not in allowed) or (rgb and sensors_.rgb_of(e) is None)):
				continue
			other = {'sensor': e['sensor'], 'resolution': float(e['m']),
			         'pixels': math.ceil(grid.pixels * (res / float(e['m'])) ** 2)}
			if other['pixels'] <= max_pixels and (key not in fit or other['resolution'] < fit[key]['resolution']):
				fit[key] = other
	raise TooManyPixels(grid.pixels, max_pixels, res, sorted(fit.values(), key=lambda o: o['resolution']))


def _values(path, band=1):
	"""The different valid values of a band of a GeoTIFF (the codes of the classes of a categorical layer), as whole
	numbers, from the lowest."""
	import numpy as np
	from osgeo import gdal
	gdal.UseExceptions()
	ds = gdal.Open(path)
	b = ds.GetRasterBand(band)
	a = b.ReadAsArray()
	a = a[(a != b.GetNoDataValue()) & np.isfinite(a)]
	ds = None
	return [int(v) for v in np.unique(np.round(a))]


def _percentiles(path, lo=maps.STRETCH[0], hi=maps.STRETCH[1], band=1):
	"""Percentiles LO and HI of the valid values of a band of a GeoTIFF (None, None if it has none)."""
	import numpy as np
	from osgeo import gdal
	gdal.UseExceptions()
	ds = gdal.Open(path)
	band = ds.GetRasterBand(band)
	a = band.ReadAsArray()
	a = a[(a != band.GetNoDataValue()) & np.isfinite(a)]
	ds = None
	if not a.size:
		return None, None
	return float(np.percentile(a, lo)), float(np.percentile(a, hi))


def _file_colours(path, pct, vmin=None, vmax=None, symmetric=False, over='the values of the file', band=1):
	"""The colours of the band BAND of the GeoTIFF PATH, as those of the maps of MonitorEO: ({'min', 'max'}, stretch):
	between its percentiles PCT (see maps.check_percentiles), or from VMIN to VMAX (either of them, the other end from
	its percentile); with SYMMETRIC (a trend, a difference), around 0 up to the largest of the ends in absolute
	value. Without valid values, min, max and stretch None, also with one end given: there are no colours to say."""
	given = (vmin is not None, vmax is not None)
	lo, hi = _percentiles(path, *pct, band=band) if not all(given) else (None, None)
	if lo is None and not all(given):
		return {'min': None, 'max': None}, None
	if symmetric and not all(given):
		m = max(abs(lo or 0), abs(hi or 0)) or 1e-6
		lo, hi = -m, m
	lo, hi = (float(vmin) if given[0] else lo), (float(vmax) if given[1] else hi)
	lo, hi = maps.ordered(lo, hi, given, over)
	return {'min': lo, 'max': hi}, maps.stretch_of(over, pct, *given, symmetric=symmetric)


@_cited
def download_variables(recipe, area, folder, layer=None, buffer=None, only=None, dry_run=False, overwrite=False,
                       drive_all=False, drive_dir=None, wait=True, record=recipes.RECORD, tile=512, workers=8, log=None,
                       progress=None):
	"""Download the variables of RECIPE (a dictionary or a YAML file, see monitoreo.recipe: variables with one or
	several metrics, period, pixel filters and pixel sizes) as GeoTIFFs on aligned grids over the study AREA (a vector
	file, or a region such as {'wdpa_id': 555513}) in FOLDER and, if the recipe has ecoregion: resolution, over the
	ecoregions of RESOLVE 2017 that it touches in FOLDER/ecoregion. Running it again downloads only what changed
	(OVERWRITE: everything) and imports the finished exports to Google Drive (WAIT: wait for them). DRY_RUN: only the
	plan and the number of images. LOG(message) and PROGRESS(file, done, total) follow it.
	Returns {'area', 'grids', 'ecoregions', 'files', ...} and, unless DRY_RUN, {'done', 'folders', 'pending',
	'in_drive', 'failed'}."""
	if not dry_run and not drive_all:  # (Google Drive writes its files)
		areas.need_gdal()  # before Earth Engine
	log = log or recipes._quiet
	p = recipes.plan(recipe, area, layer, buffer, only, warn=log)
	out = p.summary()
	_recipe_warnings(p)
	if dry_run:
		images = recipes.n_images(p)
		for f in out['files']:
			f['images'] = images[f['file']]
		return out
	res = recipes.run(p, folder, record, overwrite, drive_all, drive_dir, wait=wait, tile=tile, workers=workers,
	                  project=_project or p.recipe.get('project'), log=log, progress=progress)
	out.update({k: v for k, v in res.items() if k != 'files'})
	return out


# Seasonal trends and comparison of periods ---------------------------------------------------------------------------

def _seasonal_rows(spec, regions, step, metric, stat, scale, progress, common=None, days=True):
	"""Regional values of each part of the year of STEP in each year: ([{region, part, year, date, value, n_pixels,
	n_images, coverage}], scale), without the total of a part of its days or images. The steps that see a part of the region
	are left out apart (_seen_in_part). With COMMON, on common pixels: against the steps of each part of COMMON, the spec of
	the reference (SPEC itself in a trend). DAYS: with those that each step has data on (timeseries.days_seen)."""
	bins = trends.seasonal_bins(spec, step)
	part_year = {a: (p, y) for p, y, a, _ in bins}
	rows, used = timeseries.series(spec, regions, step, metric, stat, scale, progress,
	                               steps=[(a, b) for _, _, a, b in bins], coverage=True, days=days,
	                               **(_common_parts(spec, common, step) if common else {}))
	left = {a for a, _ in coverage.partial_sums(spec, [(a, b) for _, _, a, b in bins], metric, left_out=True,
	                                           step=step)}
	# the total of a part of its days, or of its images, is not that of a year
	rows = coverage.mark_partial(spec, rows, [(a, b) for _, _, a, b in bins], left, left_out=True)
	for r in rows:
		r['part'], r['year'] = part_year[r['date']]
	return rows, used


def _common_parts(spec, reference, step):
	"""_common of the steps of STEP of SPEC (trends.seasonal_bins) against those of the spec REFERENCE."""
	bins, of = trends.seasonal_bins(spec, step), trends.seasonal_bins(reference, step)
	return _common(reference, [(a, b) for _, _, a, b in bins], [(a, b) for _, _, a, b in of],
	               {a: p for p, _, a, _ in bins + of}, step)


def _part(step, part):
	"""The part of the year to map: PART, or the year for 'annual'."""
	if step == 'annual':
		return 0
	if part is None or int(part) not in trends.parts(step):
		raise ValueError(f"give the part of the year: 1-12 (monthly) or 1-23 (16-day), not {part}")
	return int(part)


TREND_COLUMNS = ['region', 'part', 'key', 'label', 'n', 'tau', 'z', 'p_value', 'significant', 'slope', 'intercept',
                 'first_year', 'last_year', 'n_ratio', 'r1', 'p_ar1', 'phi', *trends.CHANGE_COLUMNS, *trends.METRIC_COLUMNS]
TREND_ZONE_COLUMNS = ['region', 'feature', 'zone', 'zone_label', 'zone_from', 'zone_to', 'zone_ha', 'zone_percent'] + TREND_COLUMNS[1:]
ZONE_DIFFERENCE_COLUMNS = ['region', 'part', 'key', 'label', 'zone', 'zone_label', 'other_zone', 'other_zone_label', 'n',
                           'tau', 'z', 'p_value', 'p_adjusted', 'significant', 'slope', 'intercept', 'first_year',
                           'last_year', 'n_ratio', 'r1', 'p_ar1', 'phi', 'p_ar1_adjusted']
REGION_DIFFERENCE_COLUMNS = ['region', 'other_region'] + [c for c in ZONE_DIFFERENCE_COLUMNS[1:] if 'zone' not in c]
COMPARISON_COLUMNS = ['region', 'key', 'label', 'reference', 'other', 'difference', 'std_reference', 'std_other',
                      'n_reference', 'n_other', 'coverage_reference', 'coverage_other']


def _renamed(regions, names):
	"""REGIONS with the NAMES, in their order."""
	features = regions.toList(len(names))
	return ee.FeatureCollection(ee.List.sequence(0, len(names) - 1).map(
		lambda i: ee.Feature(features.get(i)).set('name', ee.List(names).get(i))))


def _trend_zones(zones, spec, regions, scale):
	"""The ZONES (see region_stats) of a trend of SPEC over the features of REGIONS on pixels of SCALE metres:
	([(zone, label, from, to, its condition of where)], {feature: {zone: hectares} of those with pixels in it}, the regions, with the names
	of those features: those of the same name numbered from the second one, 'Baza (2)'), the same zones as those of
	region_stats, on its grid, of the pixels that the conditions of SPEC keep. Those of a variable with dates are of the whole period, the
	same pixels every year."""
	cuts, cover, geom = zones_of(zones), None, regions.geometry()
	if isinstance(cuts, dict) and cuts.get('landcover'):
		cover, year, keys = cuts['landcover']
		_landcover_used(cover, year)
		legend = [(i, landcover.label(k), None, None) for i, k in landcover.zone_codes(keys).items()]

		def image(region, res):
			return landcover.zone(cover, year, keys, region, res)
	else:
		zspec = _zone_spec(zones, spec)
		legend = None if isinstance(cuts, dict) else classes.break_classes(cuts, unit_text_of(_unit(zspec)))

		def image(region, res):
			return _class_zone(zspec, region, res, cuts['classes']) if isinstance(cuts, dict) else \
				classes.classify_breaks(variables.image(zspec, region, res), cuts).rename('zone')
	zone, kept = image(geom, scale), variables.mask(spec, geom, scale)
	native = timeseries.native_grid(spec, scale)  # the grid of the values (region_stats): a band of a few pixels of the
	grid = {'crs': native[0], 'crsTransform': native[1]} if native else {  # climate is only seen on the finer ones
		'scale': timeseries.fine_pixel(scale, areas.max_area(regions)) if timeseries.is_coarse(spec, scale) else scale,
		'crs': timeseries.region_crs(regions)}
	zone = zone if kept is None else zone.updateMask(kept)
	fc = ee.Image.pixelArea().divide(1e4).updateMask(zone.mask()).addBands(zone).reduceRegions(
		collection=regions, reducer=ee.Reducer.sum().group(1, 'zone'),
		tileScale=landcover.zone_tiles(cover, scale) if cover else 4, **grid)
	try:
		features = fc.getInfo()['features']
	except ee.EEException as e:
		text = landcover.zone_error(e, cover, scale) if cover else None
		if text:
			raise ValueError(text) from e
		raise
	found = {}
	for f in features:
		name = own = str(f['properties'].get('name'))
		k = 1
		while name in found:
			k += 1
			name = f'{own} ({k})'
		found[name] = {int(round(float(g['zone']))): g['sum'] for g in f['properties'].get('groups') or []}
	if [f['properties'].get('name') for f in features] != list(found):  # repeated, or numbers
		regions = _renamed(regions, list(found))
	codes = sorted(set().union(*found.values()))
	if legend is None:  # a categorical layer: its classes with pixels
		legend = [(z, categorical.label(variables.entry_of(zspec), z), None, None) for z in codes]

	def condition(code):
		return {'zone_mask': lambda region, res: image(region, res).eq(code)}
	return [(*z, condition(z[0])) for z in legend if z[0] in codes], found, regions


def _zone_pixel(zones, cuts, spec):
	"""The pixel (m) of the map of ZONES (their CUTS: zones_of) of a result of SPEC."""
	if isinstance(cuts, dict) and cuts.get('landcover'):
		return float(cuts['landcover'][0]['m'])
	return float(variables.native_scale(_zone_spec(zones, spec)))


@_cited
def trend_table(region, variable=None, sensor=None, start=None, end=None, step='annual', metric='mean', stat='mean',
                season=None, quality=None, scale=None, alpha=0.05, test='mk', csv=None, chart=None, progress=None,
                min_coverage=None, deseasonalize=False, common_pixels=False, zones=None, tide=None, check_metric=None, **source):
	"""Seasonal trends of a variable over each feature of REGION (see monitoreo.trends): the spatial STAT of the
	METRIC of each part of the year of STEP ('monthly': 12 months, '16-day': 23 parts of 16 days, 'annual': the
	year) in each year, and the trend of each part over the years (Mann-Kendall tau, Z and p-value, Sen's slope per
	year). MIN_COVERAGE: without the values of the steps with data on less than that fraction of the region; by
	default those under 0.8 of what its best step sees (coverage.seen_in_part), 0 to keep them all, with a warning
	that names them, also in partial_steps ([{region, step, label, coverage, n_images, satellites, left_out}]).
	COMMON_PIXELS: each pixel minus its own mean of the years of the period before the mean of the region
	(timeseries.common_reference), so that a step that sees a part of the region is compared with that part; the
	values keep the unit and the level of the variable. TEST: 'mk' (the Mann-Kendall test), 'mk-ar1' (corrected
	for years that depend on the one before, an AR(1)), 'hamed-rao' (its variance
	corrected for the autocorrelation of the
	yearly values, Hamed & Rao 1998) or 'tfpw' (on the yearly values pre-whitened without their trend, Yue et al.
	2002): see monitoreo.trends. Whatever TEST, each row has the p-value of mk-ar1 (p_ar1) and its phi, and a warning names the
	trends significant with TEST that are not with mk-ar1. With 20 years with data or more, each row also says whether the
	slope changes within the period (a trend that stopped): p_change and, below ALPHA, change_year and the trend until and since
	it (slope_until, p_until, slope_since, p_since), with a warning in words (trends.slope_change). With the step 'annual' and the
	METRIC mean or median, each row also has the trend with the other of the two (other_metric) on the same years, slope_other and p_other,
	whether or not the first one is significant, and a warning says if the sign or the significance changes (trends.metric_warning). CHECK_METRIC:
	False does not compute it (half of the computation); None (default) does for the satellite variables of the catalog, not for
	the climate data nor the data given by their ID, which may be totals, and True for those too. DESEASONALIZE (step 'annual' only): the value of each year is the mean of its monthly
	values as anomalies of each month (see trends.deseasonalized_years), not that of all its images, which weighs more
	the months with more clear images (summer, for the LST of a mountain) and turns a change of the clear days into a
	trend. Writes the trends to CSV and the chart of the yearly values with their Sen lines to CHART if given.
	Returns {'rows': [{region, part, key, label, n, tau, z, p_value, significant (p < ALPHA), slope, intercept,
	first_year, last_year, n_ratio (hamed-rao, mk-ar1), r1 (tfpw), p_ar1, phi, p_change, change_year, slope_until, p_until,
	value_until, slope_since, p_since, value_since, step_year, other_metric, slope_other, p_other}], 'yearly': [{region, part, year, value, n_pixels, n_images,
	coverage}],
	'seasonal': the seasonal Kendall test of each region over the parts of a monthly or 16-day STEP (Hirsch et al. 1982,
	with the covariance of the parts of Hirsch & Slack 1984), 'regional': the regional Kendall test of each part over
	the features of REGION (Helsel & Frans 2006) (see trends.combined_rows: whatever TEST, the Mann-Kendall test of
	each series combined; homogeneous False, with a warning, when the series do not share the trend, by the homogeneity
	test of van Belle & Hughes 1984; of 2 to 4 features, worded by the differences that follow), 'csv', 'chart', 'scale', 'unit',
	'title'}. With 2 to 4 features (a place and its control), also 'region_differences': the trend of the yearly difference
	between each pair of them (region minus other_region; as zone_differences below), 'regions_note', what they let say, and
	'differences_csv'.
	ZONES (as region_stats: the bands of a variable, {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [2000,
	2400]}, the classes of a categorical layer or the land covers of a map, {'landcover': 'CORINE', 'year': 2018}): the
	trend of each zone of each feature instead, to know whether it depends on the zone. A row per zone with pixels (region:
	the feature and its zone; feature, zone, zone_label, zone_from, zone_to; also in yearly) and, instead of the regional
	test, 'zone_differences': the trend of the yearly difference between each pair of zones (region: the feature; zone,
	zone_label, other_zone, other_zone_label; the slope is that of zone minus other_zone; p_adjusted, corrected for the
	number of pairs with Holm 1979; significant, p_adjusted < ALPHA; see trends.zone_differences), 'zones_note', what they
	let say, and 'differences_csv'. The trends of two zones are different only if their difference is significant: one
	significant and the other not is not evidence of it (Gelman & Stern 2006). Each row has the hectares of its zone (zone_ha) and
	their % of those of the zones of its feature (zone_percent). The zones under 1 % or under 30 pixels of the map of the zones
	(trends.zone_sizes) have their trend but are left out of the pairs, with a warning and in 'small_zones' ([{region, zone,
	zone_label, zone_ha, zone_percent, compared}]); 'all_pairs': True in ZONES compares them too.
	TIDE ('m2'; step annual, metric mean, Sentinel-2 or Landsat): the trends of the yearly values without the tide, as in
	time_series (the answer has 'tide' and 'tide_note' too, and yearly value_images); not with DESEASONALIZE, COMMON_PIXELS nor
	MIN_COVERAGE, and without the trend with the other metric (CHECK_METRIC), since the median of the images has the tide."""
	check_stat(stat)  # before Earth Engine
	test = trends.check_test(test)  # before computing
	trends.check_deseasonalize(deseasonalize, step)
	coverage.check_least(min_coverage)
	common_pixels = timeseries.check_common(common_pixels, stat, metric, step)
	tide = check_tide(tide, variable, sensor, step, metric, source, (start, end), season, quality, deseasonalize=deseasonalize, common_pixels=common_pixels,
	                  min_coverage=min_coverage, check_metric=variables.truthy(check_metric or False, 'check_metric'))
	tidal = []
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_step(spec, 'monthly' if deseasonalize else step, metric)  # the melt-out day: one per year, as the GPP
	variables.check_dates(spec, 'trends')
	zone_cuts = zones_of(zones)
	if zone_cuts and not (isinstance(zone_cuts, dict) and zone_cuts.get('landcover')):
		_zone_spec(zones, spec)  # refused before Earth Engine too
	other = None if tide else _checked_metric(spec, metric, step, check_metric)  # (the median of the images has the tide)
	regions = areas.region(region)
	unit_step = 'monthly' if deseasonalize else step
	beside = _Beside()  # the values with the other metric, computed at the same time

	def values(spec, regions, scale, progress, keep=None):
		if tide:
			if keep is not None:
				regions = regions.filter(ee.Filter.inList('name', list(keep)))
			rows, partial, used, found = _tide_rows(spec, regions, stat, scale, progress, left_out=True)
			tidal.extend(found)
			return [dict(r, part=0) for r in rows], partial, used
		if other:
			beside.add(_seasonal_rows, dict(spec, metric=other), regions, unit_step, other, stat, scale, None,
			           dict(spec, metric=other) if common_pixels else None, False)
		rows, used = _seasonal_rows(spec, regions, unit_step, metric, stat, scale, progress, spec if common_pixels else None)
		rows, partial = _seen_in_part(spec, [r for r in rows if keep is None or r['region'] in keep], unit_step, min_coverage,
		                              stat, regions, scale=used, common=common_pixels,
		                              steps=[(a, b) for _, _, a, b in trends.seasonal_bins(spec, unit_step)])
		return rows, partial, used

	def fill():  # quality landsat7 'fill'
		variables.filled(spec, regions, [(a, b) for _, _, a, b in trends.seasonal_bins(spec, unit_step)], unit_step)
	of_zone = {}  # {the name of a zone of a feature: its columns}
	small = []
	try:
		if zone_cuts:
			used, yearly, partial_steps = scale or timeseries.auto_scale(spec, regions), [], []
			legend, found, regions = _trend_zones(zones, spec, regions, used)
			if not legend:
				raise ValueError(f'no pixel of the region is in the zones ({zone_name(zones)}): give other zones or another region')
			sizes = trends.zone_sizes(found, _zone_pixel(zones, zone_cuts, spec), zones.get('all_pairs') in (True, 'true'))
			fill()  # the same steps in every zone, those of the whole region
			where = spec.get('where') or []
			every = {f'{feature}: {label}': label if len(found) == 1 else f'{feature}: {label}'
			         for z, label, *_ in legend for feature in found if z in found[feature]}
			with coverage.by_zones(every):  # a warning of each kind for all of them
				for i, (z, label, lo, hi, condition) in enumerate(legend):
					names = {f'{feature}: {label}': feature for feature in found if z in found[feature]}
					of_zone.update({k: {'feature': v, 'zone': z, 'zone_label': label, 'zone_from': lo, 'zone_to': hi,
					                    'zone_ha': sizes[v][z]['zone_ha'], 'zone_percent': sizes[v][z]['zone_percent']}
					                for k, v in names.items()})
					small += [dict({'region': v, 'zone': z, 'zone_label': label}, **{k: sizes[v][z][k] for k in (
						'zone_ha', 'zone_percent', 'compared')}) for v in names.values() if sizes[v][z]['small']]
					mine = regions.map(lambda f, label=label: f.set('name', ee.Algorithms.String(f.get('name')).cat(f': {label}')))
					rows, partial, _ = values(dict(spec, where=([where] if isinstance(where, dict) else list(where)) + [condition]),
					                          mine, used, progress and (lambda d, t, i=i: progress(i * t + d, len(legend) * t)), names)
					yearly += rows
					partial_steps += partial
			yearly = [dict(r, **of_zone[r['region']]) for r in yearly]
			units = yearly  # (deseasonalize: the months)
			if deseasonalize:
				yearly = [dict(r, **of_zone[r['region']]) for r in trends.deseasonalized_years(units)]
			yearly.sort(key=lambda r: (r['feature'], r['zone'], r['year'], r['part']))
		else:
			if other:
				fill()  # before the two computations, which share them, so that their warning is given
			yearly, partial_steps, used = values(spec, regions, scale, progress)
			units = yearly
			if deseasonalize:
				yearly = trends.deseasonalized_years(yearly)
	except BaseException:  # also if the user stops it
		beside.stop()
		raise
	first = composite.windows(spec['period'], spec['season'])[0][0]
	rows = trends.trend_rows(yearly, step, first, alpha=alpha, test=test)
	if zone_cuts:
		rows = sorted((dict(r, **of_zone[r['region']]) for r in rows), key=lambda r: (r['feature'], r['zone'], r['part']))
	_test_warning(test)
	unit = _unit(spec, stat)
	if other:
		rows = _with_other_metric(rows, beside, units, other, step, first, alpha, test, deseasonalize)
		depend = trends.metric_warning(rows, metric, alpha, unit)
		if depend:
			coverage._warn(depend, coverage.MetricWarning)
	changed = trends.change_warning(rows, alpha, unit, spec.get('season'))
	if changed:
		coverage._warn(changed, coverage.TrendChangeWarning)
	depend = trends.ar1_warning(rows, alpha, test)
	if depend:
		coverage._warn(depend, coverage.AutocorrelationWarning)
	title = (_title(spec) + f" | trends of the {step}{' (from the months)' if deseasonalize else ''} {metric}, "
	         f"spatial {stat}{' on common pixels' if common_pixels else ''}{trends.test_note(test)}"
	         f"{f' by {zone_name(zones)}' if zone_cuts else ''}{tides.title(tidal)}")
	out = {'rows': rows, 'yearly': yearly, 'csv': None, 'chart': None, 'scale': used, 'unit': unit,
	       'ylabel': _ylabel(spec, stat), 'title': title, **_own_season(spec),
	       **({'partial_steps': partial_steps} if partial_steps else {})}
	if tide:
		out.update(tide=tidal, tide_note=tides.note(tidal))
	out.update(trends.combined_rows(yearly, step, alpha=alpha))  # the seasonal and the regional Kendall tests
	if zone_cuts:  # the difference between the zones, instead of their common trend
		out['regional'] = []
		out['zone_differences'] = trends.zone_differences(
			[r for r in units if sizes[r['feature']][r['zone']]['compared']], step, first, alpha=alpha, test=test, deseasonalize=deseasonalize)
		out['zones_note'] = trends.zones_note(out['zone_differences'], alpha)
		if small:
			out['small_zones'] = small
			for compared in (False, True):  # (in a feature with no other pair, they are)
				text = trends.small_zones_warning([r for r in small if r['compared'] == compared], app() not in ('qgis', 'assistant'))
				if text:
					coverage._warn(text, coverage.SmallZonesWarning)
	else:  # a place and its control: whether their trends differ
		differences = trends.region_differences(units, step, first, alpha=alpha, test=test, deseasonalize=deseasonalize)
		if differences:
			out['region_differences'] = differences
			out['regions_note'] = trends.regions_note(out, alpha)
	few = trends.combined_warning(out)
	if few and app() not in ('qgis', 'assistant'):  # QGIS does not show these tests; the assistant, trends.regions_note
		coverage._warn(few, coverage.CombinedKendallWarning)
	differ = trends.homogeneity_warning(out, alpha)
	if differ and app() not in ('qgis', 'assistant'):
		coverage._warn(differ, coverage.CombinedKendallWarning)
	depend = trends.combined_ar1_warning(out, alpha)
	if depend and app() not in ('qgis', 'assistant'):
		coverage._warn(depend, coverage.AutocorrelationWarning)
	depend = trends.zones_ar1_warning(out.get('zone_differences') or [], alpha)
	if depend:
		coverage._warn(depend, coverage.AutocorrelationWarning)
	tested = any(r['p_change'] is not None for r in rows)
	out['_methods'] = (['tide'] if tide else []) + ['trends_mk-ar1'] + (['trends_change'] if tested else []) + [m for m, k in (('trends_seasonal', 'seasonal'), ('trends_regional', 'regional'),
	                               ('trends_zones', 'zone_differences'), ('trends_zones', 'region_differences')) if out.get(k)]
	if csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '',
		        'step': step, 'metric': metric, 'stat': stat, 'test': test, 'unit': catalog.udunits(unit),
		        'slope_unit': catalog.udunits(unit, per_year=True),
		        'scale_m': used, **({'deseasonalize': 'yes (the year from its monthly anomalies)'} if deseasonalize else {}),
		        **({'tide': tide} if tide else {})}
		out['csv'] = timeseries.write_csv(tides.columns(rows, tidal) if tide else rows, csv, meta, (
			TREND_ZONE_COLUMNS if zone_cuts else TREND_COLUMNS) + (list(tides.COLUMNS[1:]) if tide else []))
		if zone_cuts or out.get('region_differences'):
			base, ext = os.path.splitext(csv)
			out['differences_csv'] = timeseries.write_csv(
				out['zone_differences'] if zone_cuts else out['region_differences'], f'{base}_differences{ext or ".csv"}', meta,
				ZONE_DIFFERENCE_COLUMNS if zone_cuts else REGION_DIFFERENCE_COLUMNS)
	if chart and any(r['slope'] is not None for r in rows):
		try:
			charts.trends_png(yearly, rows, chart, title=title, ylabel=out['ylabel'] or None, source=coverage.source(),
			                  season=spec.get('season'))
			out['chart'] = chart
		except ImportError:  # no matplotlib
			pass
	return out


def _checked_metric(spec, metric, step, check=None):
	"""The metric with which trend_table also computes the trend of the METRIC of each year of SPEC (trends.other_metric), or None:
	only with the step annual, and with CHECK None not for the climate data (a mean of days or months that are all there, not of the images
	that the clouds leave), nor for the data outside the catalog, which may be totals. Never with one image or one metric per year."""
	other = trends.other_metric(metric)
	check = None if check is None else variables.truthy(check, 'check_metric')
	if not other or step != 'annual' or check is False:
		return None
	if variables.kind(spec) != 'catalog':
		return other if check else None
	entry = variables.entry_of(spec)
	if composite.is_yearly(entry) or entry.get('metric'):
		return None
	return other if check or entry.get('type_en') != 'Climate' else None


class _Beside:
	"""Computations made in another thread while the main ones go on, without their warnings (coverage.Quiet)."""

	def __init__(self):
		self.pool, self.tasks = None, []

	def add(self, fn, *args):
		import contextvars
		from concurrent.futures import ThreadPoolExecutor
		self.pool = self.pool or ThreadPoolExecutor(2)

		def run():
			coverage._notes.set(coverage.Quiet())
			return fn(*args)
		self.tasks.append(self.pool.submit(contextvars.copy_context().run, run))

	def results(self):
		"""Their answers, in order; the error of the first that failed."""
		try:
			return [t.result() for t in self.tasks]
		finally:
			self.stop()

	def stop(self):
		"""Do not start those that wait."""
		if self.pool:
			self.pool.shutdown(wait=False, cancel_futures=True)


def _with_other_metric(rows, beside, units, other, step, first, alpha, test, deseasonalize):
	"""The trends ROWS with those of the metric OTHER (trends.metric_columns), from the values of BESIDE in the same regions, parts
	and years as UNITS, the values of ROWS that count; without them, and a warning, if Earth Engine could not compute them."""
	kept = {(r['region'], r['part'], r['year']) for r in units if r['value'] is not None}
	try:
		found = [r for some, _ in beside.results() for r in some if (r['region'], r['part'], r['year']) in kept]
	except Exception as e:  # the trend asked for is still there
		coverage._warn(f'it could not be checked whether the trend depends on the metric: the {other} of each year could not be '
		               f'computed ({_sentence(e)})', coverage.MetricWarning)
		return rows
	if deseasonalize:
		found = trends.deseasonalized_years(found)
	return trends.metric_columns(rows, trends.trend_rows(found, step, first, alpha=alpha, test=test, change=False), other)


def _test_warning(test):
	"""Warns of the trend TESTs that do not mend Mann-Kendall with few years (trends.test_warning)."""
	text = trends.test_warning(test)
	if text:
		coverage._warn(text, coverage.AutocorrelationWarning)


def _trend(region, variable, sensor, start, end, step, part, metric, season, quality, res, source, clip=True,
           test='mk', deseasonalize=False, min_years=None):
	"""(spec, regions, the image of the trend, part, native scale, its name, the image with every pixel, the years that
	each pixel needs, those with data that it can have)."""
	test = trends.check_test(test)
	trends.check_deseasonalize(deseasonalize, step)
	spec = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_step(spec, 'monthly' if deseasonalize else step, metric)  # the snow melt-out day: one per year, as the GPP
	variables.check_dates(spec, 'trends')
	regions = areas.region(region)
	part = _part(step, part)
	trends.check_min_years(min_years, trends.years_of(spec, step, part, deseasonalize=deseasonalize))  # before Earth Engine
	unit = 'monthly' if deseasonalize else step
	bins = [(a, b) for u, _, a, b in trends.seasonal_bins(spec, unit) if deseasonalize or u == part]
	with coverage.collect(), warnings.catch_warnings():  # trend_image gives its warnings
		warnings.simplefilter('ignore')
		left = {a for a, _ in coverage.partial_sums(spec, bins, metric, left_out=True, step=unit)}
	left |= _gaps(spec, regions.geometry(), [s for s in bins if s[0] not in left], metric)
	years = trends.years_of(spec, step, part, left, deseasonalize)  # those that a pixel can have
	if left and years < trends.MIN_YEARS:
		raise ValueError(f"the period has {years} year{'' if years == 1 else 's'} with all their images (the others have a gap of "
		                 'the collection or are not whole), and a trend needs 2 at least, better 8 or more: choose a longer period, '
		                 'or a season without the gap')
	min_years = trends.check_min_years(min_years, years)
	short = trends.short_text(years)
	if short:
		coverage._warn(short, coverage.FewYearsWarning)
	_test_warning(test)
	native = float(variables.native_scale(spec))
	kw = {'test': test, 'deseasonalize': deseasonalize}
	img = trends.trend_image(spec, regions.geometry(), res or native, step, part, metric, min_years, **kw)
	every = trends.trend_image(spec, regions.geometry(), res or native, step, part, metric, 1, **kw)
	name = (f"{_title(spec)} | trend {trends.part_key(step, part)}{' (from the months)' if deseasonalize else ''} "
	        f"({metric}{trends.test_note(test)})")
	return (spec, regions, img.clipToCollection(regions) if clip else img, part, native, name, every, min_years, years)


def _few_years(every, regions, scale, min_years, years, quick=False, **pixels):
	"""{'few_years': trends.few_years} of the map of a trend whose pixels need MIN_YEARS of YEARS, with its warning when it
	leaves some out; EVERY: its image without that limit. Not counted if QUICK, nor if Earth Engine cannot."""
	info = {'min_years': min_years}
	if not quick:
		try:
			geometry = regions.geometry()
			if not pixels.get('sample'):  # the map, cut to the regions, has the pixels of their edges too
				every, geometry = every.clipToCollection(regions), geometry.buffer(2 * scale, scale)
			info = trends.few_years(every, geometry, scale, min_years, **pixels)
		except ee.EEException:  # the map is still there
			pass
	text = trends.few_years_text(info, years)
	if text:
		coverage._warn(text, coverage.FewYearsWarning)
	return {'few_years': info}


@_cited
def trend_map(region, variable=None, sensor=None, start=None, end=None, step='annual', part=None, output='slope',
              metric='mean', season=None, quality=None, alpha=None, test='mk', vmin=None, vmax=None, palette=None,
              thumbnail=None, quick=False, percentiles=None, fdr=None, deseasonalize=False, min_years=None, **source):
	"""Map of the trend of a part of the year (PART: month 1-12 with STEP 'monthly', 1-23 with '16-day', none with
	'annual') of a variable over REGION, computed on each pixel: OUTPUT is 'slope' (Sen, per year), 'tau', 'z',
	'p_value', 'intercept' or 'n' (years with data); ALPHA (e.g. 0.05) leaves only the pixels with p_value < ALPHA;
	FDR (e.g. 0.1; off by default, not with ALPHA) leaves instead those significant at that false discovery rate of
	Benjamini-Hochberg over all the pixels of the region (p_value <= p*, see trends: Earth Engine computes a histogram
	of the p-values first, on every pixel of the data, or in a region with more than trends.FDR_PIXELS of them
	on those under trends.FDR_POINTS random points; Wilks 2016 recommends FDR = 2 alpha); the result says it in fdr: {q, p_star, m, significant, scale and,
	with a sample, sampled};
	TEST: the trend test, 'mk', 'mk-ar1', 'hamed-rao' or 'tfpw' (see trend_table; mk-ar1 takes 4 to 8 times as long); DESEASONALIZE (STEP 'annual'): the value of
	each year on each pixel from its monthly anomalies, every month weighing the same (as trend_table).
	MIN_YEARS: the pixels with a value in fewer years are left out (default: 8, or half of the years of a period of fewer
	than 16, at least 3: trends.default_min_years; for the output n, 2), and a warning says how many, also in few_years:
	{min_years, left_out, m (the pixels with data), scale and, with a sample, sampled}.
	Earth Engine tiles (the values cannot be queried: download_trend for that). QUICK: with a fixed colour ramp
	(slope: ±2 % of the range of the variable in the catalog per year) instead of that of the map, which takes
	minutes over big regions and long periods. The colour ramp of the slope and z: symmetric around 0, up to the
	largest in absolute value of the PERCENTILES (default [1, 99]) of the map over the region; of n and the intercept,
	between those percentiles; tau (-1 to 1) and p_value (0 to 0.1) have fixed ramps. VMIN and VMAX give its ends.
	Without any significant pixel (with ALPHA or FDR; with ALPHA, not checked if QUICK), a warning, min, max and stretch
	None, and none_significant: {q or alpha, m (the pixels with a p-value), min_q (the smallest FDR that keeps pixels,
	None if only 1), min_p (the smallest p-value), scale and, with a sample, sampled}.
	Returns {'url', 'min', 'max', 'palette', 'stretch', 'name', 'unit', 'bounds', 'thumbnail'} (thumbnail None, and the
	reason in thumbnail_error, if Earth Engine cannot make the PNG preview)."""
	pct = maps.check_percentiles(percentiles)
	if output not in trends.OUTPUTS:
		raise ValueError(f"unknown output {output}: use {', '.join(trends.OUTPUTS)}")
	fdr = trends.check_fdr(fdr, alpha)  # before Earth Engine
	if output == 'n' and min_years in (None, ''):  # the map of the years with data itself
		min_years = trends.MIN_YEARS
	spec, regions, img, part, native, name, unlimited, min_years, years = _trend(
		region, variable, sensor, start, end, step, part, metric, season, quality, None, source, clip=False, test=test,
		deseasonalize=deseasonalize, min_years=min_years)
	few = _few_years(unlimited, regions, native, min_years, years, quick, sample=_p_sample(regions, native)) if (
		min_years > trends.MIN_YEARS) else {}
	fdr_info, nothing, every, counted = None, None, img, {}
	if fdr:
		img, fdr_info = trends.fdr_mask(img, regions.geometry(), native, fdr, sample=_p_sample(regions, native))
		name = f'{name}, {trends.fdr_note(fdr_info)}'
		nothing = _nothing(fdr_info)
	elif alpha:
		img = img.updateMask(img.select('p_value').lt(alpha))
	whole = img.select(output)  # the preview is clipped on its own pixels (see _preview)
	band = whole.clipToCollection(regions)
	ramp = diverging(spec)
	vis = trends.vis(output, palette=ramp)
	stretch = {'method': 'fixed', 'text': f'fixed range of the {output}'} if vis else None
	quick = quick and variable_entry(spec) is not None  # the data outside the catalog have no range in it
	if nothing:  # no colours to compute
		vis = vis or trends.vis(output, palette=ramp) or {'min': 0, 'max': 1, 'palette': ramp}
	elif quick and (vis is None or (output in ('slope', 'z', 'n') and (vmin is None or vmax is None))):
		entry = maps.neutral(ramp_entry(spec) or {})  # the range of the yearly values (0 to 100 % for the coefficient of variation)
		span = entry.get('maxp', 1) - entry.get('minp', 0) if all(
			isinstance(entry.get(k), (int, float)) for k in ('minp', 'maxp')) else 1
		years = int(str(end)[:4]) - int(str(start)[:4]) + 1
		lo, hi = {'slope': (-0.02 * span, 0.02 * span), 'n': (0, years)}.get(output, (None, None))
		vis = trends.vis(output, lo, hi, ramp) or maps.vis_params(band.rename('value'), None, entry, native, compute=False)
		stretch = {'method': 'catalog', 'text': 'range from that of the variable in the catalog of MonitorEO (quick map: '
		                                        'the percentiles of the map were not computed)'}
	elif vis is None or (output in ('slope', 'z', 'n') and (vmin is None or vmax is None)):
		entry = maps.neutral(ramp_entry(spec) or {})  # its ends may be given below: a linear scale
		auto, stretch = maps.vis_params(band.rename('value'), regions.geometry(), entry, native,
		                                percentiles=pct, describe=True, counted=counted, kept=_kept_mask(spec, regions, native))
		vis = trends.vis(output, auto['min'], auto['max'], ramp) or auto
		if output in ('slope', 'z') and stretch.get('method') == 'percentiles':
			stretch = maps.stretch_of(None, pct, False, False, symmetric=True)
	if alpha and not quick and (stretch or {}).get('method') != 'percentiles':  # no value found, or not looked for
		nothing = trends.nothing_significant(every, regions.geometry(), native, alpha, sample=_p_sample(regions, native))
	given = (vmin is not None, vmax is not None)
	if any(given) and not nothing:  # the ends given, the other (if any) that of the ramp of the map
		vis = dict(vis, **({'min': float(vmin)} if given[0] else {}), **({'max': float(vmax)} if given[1] else {}))
		vis['min'], vis['max'] = maps.ordered(vis['min'], vis['max'], given, f'the {output}')
		if all(given):
			stretch = maps.stretch_of(None, pct, True, True)
		elif stretch and stretch.get('method') in ('percentiles', 'catalog'):
			stretch = maps.stretch_of(None, pct, *given, catalog=stretch['method'] == 'catalog',
			                          symmetric=bool(stretch.get('symmetric')))
		else:  # a fixed ramp (tau, p_value) or that of a quick map
			stretch = {'method': 'mixed', 'given': 'min' if given[0] else 'max',
			           'text': f"{'minimum' if given[0] else 'maximum'} given by the user, the other end that of the "
			                   f"{(stretch or {}).get('text') or 'ramp of the map'}"}
	if palette:
		vis['palette'] = maps.ramp(None, palette)
	unit = _unit(spec)
	out = dict(vis, url=maps.tile_url(band, vis), stretch=stretch, name=f'{name}: {output}', **_extent(regions),
	           thumbnail=None, **({'fdr': fdr_info} if fdr_info else {}), **few,
	           unit=(f'{unit} / year' if unit else '') if output == 'slope' else unit if output == 'intercept' else '')
	out.update(_no_colours(nothing))
	every_pixel = not (fdr or alpha)  # with them, the pixels that are not significant have no colour either
	if every_pixel and not quick:
		out.update(_no_data(spec, band, regions, native, counted, 'trend'))
	return _preview(out, whole, vis, regions, native, thumbnail, grey=spec if every_pixel else None)


def _p_sample(regions, native):
	"""The random points of the histogram of the p-values of a map of tiles over REGIONS: None (every pixel of the data,
	of NATIVE m), or in a region of more than trends.FDR_PIXELS of them, trends.FDR_POINTS (as the Earth Engine app)."""
	_, fit = _fit_grid(regions, None, 'auto', trends.FDR_PIXELS, native)
	return trends.FDR_POINTS if fit > native else None


def _nothing(fdr_info):
	"""The FDR_INFO of a map (trends.fdr_mask) when none of its pixels with a p-value is significant, else None."""
	return fdr_info if fdr_info.get('m') and not fdr_info.get('p_star') else None


def _no_colours(nothing, what='trend'):
	"""What changes in the result of a map of WHAT ('trend', 'difference') without any significant pixel, NOTHING (see
	_nothing and trends.nothing_significant), with its warning: no range of colours and none_significant; {} for the
	other maps (NOTHING None)."""
	if not nothing:
		return {}
	coverage._warn(trends.nothing_text(nothing, what), coverage.NothingSignificantWarning)
	return {'min': None, 'max': None, 'stretch': None, 'none_significant': {
		k: nothing[k] for k in ('q', 'alpha', 'm', 'min_q', 'min_p', 'scale', 'sampled') if k in nothing}}


@_cited
def download_trend(region, variable=None, sensor=None, start=None, end=None, step='annual', part=None, metric='mean',
                   season=None, quality=None, alpha=None, test='mk', resolution=None, crs='auto', path=None,
                   max_pixels=None,
                   tile=512, workers=8, progress=None, vmin=None, vmax=None, percentiles=None, fdr=None,
                   deseasonalize=False, min_years=None, **source):
	"""Download the trend of a part of the year of a variable over REGION (see trend_map) to the GeoTIFF PATH, with a
	band per output: slope, tau, z, p_value, intercept, n (NoData -9999 where there are fewer than MIN_YEARS years, see trend_map, or, with
	ALPHA, p_value >= ALPHA of the trend test TEST, or with FDR, p_value > p* of Benjamini-Hochberg over the pixels of
	the grid: see trend_map; DESEASONALIZE: see trend_map), on a grid of RESOLUTION metres (default: that of the data, or 1 to 10 km in a large area;
	2, 3, ... times bigger if the grid has more than MAX_PIXELS).
	Returns {'file', 'bands', 'grid', 'resolution', 'native_resolution', 'name', 'unit' (of the slope), 'min', 'max'
	(the colours of the slope: symmetric around 0, up to the largest in absolute value of its PERCENTILES, default
	[1, 99], or VMIN and VMAX), 'palette', 'stretch'} and, with FDR, 'fdr' ({q, p_star, m, significant}, also in the
	metadata of the GeoTIFF), or without ALPHA nor FDR, no_data (see map_layer). Without any significant pixel, a warning, no colours (min, max and stretch None) and
	none_significant, as trend_map."""
	areas.need_gdal()  # before Earth Engine
	pct = maps.check_percentiles(percentiles)
	test = trends.check_test(test)
	fdr = trends.check_fdr(fdr, alpha)
	trends.check_deseasonalize(deseasonalize, step)
	regions_ = areas.region(region)
	spec0 = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	variables.check_dates(spec0, 'trends')
	variables.check_step(spec0, 'monthly' if deseasonalize else step, metric)
	native = float(variables.native_scale(spec0))
	grid, res = _fit_grid(regions_, resolution, crs, max_pixels, native)
	spec, regions, img, part, native, name, unlimited, min_years, years = _trend(
		regions_, variable, sensor, start, end, step, part, metric, season, quality, res, source, test=test,
		deseasonalize=deseasonalize, min_years=min_years)
	few = _few_years(unlimited, regions, res, min_years, years, grid=grid) if min_years > trends.MIN_YEARS else {}
	fdr_info, nothing, every = None, None, img
	if alpha:
		img = img.updateMask(img.select('p_value').lt(alpha))
	if fdr:  # the p-values of the pixels of the grid (its resolution): those of the file
		img, fdr_info = trends.fdr_mask(img, regions.geometry(), res, fdr, grid=grid)
		name = f'{name}, {trends.fdr_note(fdr_info)}'
		nothing = _nothing(fdr_info)
	path = path or _slug(f"trend_{_file_stem(variable, sensor, metric, start, end, source)}_{trends.part_key(step, part)}"
	                     + ('' if test == 'mk' else f'_{test}') + ('_deseasonalized' if deseasonalize else '')
	                     + (f'_fdr{fdr:g}' if fdr else '')) + '.tif'
	download(img, grid, path, tile=tile, workers=workers, progress=progress, bands=list(trends.OUTPUTS),
	         metadata={'source': 'Google Earth Engine', 'monitoreo': json.dumps(dict(
	             variables.describe(spec), trend=step, part=trends.part_key(step, part), alpha=alpha,
	             test=test, min_years=min_years,
	             **({'deseasonalize': 'yes (the year from its monthly anomalies)'} if deseasonalize else {}),
	             **({'fdr': fdr_info} if fdr_info else {})), default=str)})
	colours, stretch = _file_colours(path, pct, vmin, vmax, symmetric=True, over='the slope in the file')
	if alpha and (_percentiles(path)[0] if None not in (vmin, vmax) else stretch) is None:  # it is empty
		nothing = trends.nothing_significant(every, regions.geometry(), res, alpha, grid=grid)
	vis = dict(trends.vis('slope', palette=diverging(spec)), **colours)
	out = dict(vis, stretch=stretch, file=path, bands=list(trends.OUTPUTS), grid=grid.describe(), resolution=res,
	           native_resolution=native, name=name, unit=f'{_unit(spec)} / year' if _unit(spec) else '',
	           **({'fdr': fdr_info} if fdr_info else {}), **few,
	           **({} if fdr or alpha else _file_no_data(spec, path, grid, regions, res, 'trend')))
	return {**out, **_no_colours(nothing)}


@_cited
def compare_series(region, variable=None, sensor=None, start=None, end=None, other_start=None, other_end=None,
                   step='monthly', metric='mean', stat='mean', season=None, quality=None, scale=None, csv=None,
                   chart=None, progress=None, min_coverage=None, common_pixels=False, **source):
	"""Comparison of a reference period (START to END) with another (OTHER_START to OTHER_END) over each feature of
	REGION: the spatial STAT of the METRIC of each part of the year of STEP ('monthly', '16-day' or 'annual') in each
	year of both periods, and the mean of each part in each period and their difference (other - reference).
	MIN_COVERAGE: without the values of the steps with data on less than that fraction of the region; by default those
	under 0.8 of what its best step sees (coverage.seen_in_part), 0 to keep them all, with a warning that names them,
	also in partial_steps ([{region, step, label, coverage, n_images, satellites, left_out, period}]). COMMON_PIXELS:
	each pixel minus its own mean of the years of the reference before the mean of the region
	(timeseries.common_reference), so that a step that sees a part of the region is compared with that part; the
	values keep the unit and the level of the variable. Writes
	the comparison to CSV and the chart of both periods by part of the year to CHART if given (with a single part, as
	the step 'annual': the value of each year and the mean of each period).
	Returns {'profile': [{region, part, key, label, reference, other, difference, std_reference, std_other (the standard
	deviation between the years of each period), n_reference, n_other, coverage_reference, coverage_other (the mean
	fraction of the region with data in the years of each period)}], 'rows':
	[{period ('reference' or 'other'), region, part, year, date, value, n_pixels, n_images, coverage}], 'csv', 'chart',
	'scale', 'unit', 'title', 'periods': {'reference': [first, last day], 'other': [...]}, 'names' (short names
	of both periods, e.g. 2018-2021)}."""
	check_stat(stat)  # before Earth Engine
	if not other_start or not other_end:
		raise ValueError('give the other period: other_start and other_end')
	ref = make_spec(variable, sensor, start, end, metric=metric, season=season, quality=quality, **source)
	oth = make_spec(variable, sensor, other_start, other_end, metric=metric, season=season, quality=quality,
	                **same_area(source, start, end))
	variables.check_dates(ref, 'comparisons of periods')
	variables.check_step(ref, step, metric)  # one value per year (SMOD, GPP, NPP), before Earth Engine
	coverage.check_least(min_coverage)
	common_pixels = timeseries.check_common(common_pixels, stat, metric, step)
	regions = areas.region(region)
	scale = scale or timeseries.auto_scale(ref, regions)
	common = ref if common_pixels else None
	ref_rows, _ = _seasonal_rows(ref, regions, step, metric, stat, scale, progress, common)
	oth_rows, _ = _seasonal_rows(oth, regions, step, metric, stat, scale, progress, common)
	for rows, name in ((ref_rows, 'reference'), (oth_rows, 'other')):
		for r in rows:
			r['period'] = name
	# both periods at once: the best step of the region may be of the other one
	taken = [tuple(x) for s in (ref, oth) for x in s['quality'].get(sensors.LANDSAT7_STEPS) or []] if ref.get('quality') else []
	either = dict(ref, quality=dict(ref['quality'], **{sensors.LANDSAT7_STEPS: taken})) if taken else ref
	both, partial_steps = _seen_in_part(either, ref_rows + oth_rows, step, min_coverage, stat, regions, scale=scale, common=common_pixels, steps=[
		(a, b) for s in (ref, oth) for _, _, a, b in trends.seasonal_bins(s, step)])
	ref_rows, oth_rows = both[:len(ref_rows)], both[len(ref_rows):]
	for rows in (ref_rows, oth_rows):
		seen = {}  # the features of the same name, numbered from the second one (as in anomalies): each with its years
		for r in rows:
			k = seen[(r['region'], r['date'])] = seen.get((r['region'], r['date']), 0) + 1
			if k > 1:
				r['region'] = f"{r['region']} ({k})"
	profile = trends.profile(ref_rows, oth_rows)
	for r in profile:
		r['key'], r['label'] = trends.part_key(step, r['part']), trends.part_label(step, r['part'])
	unit = _unit(ref, stat)
	title = (f"{_title(dict(ref, period=None))} | {ref['period'][0]} / {ref['period'][1]} vs "
	         f"{oth['period'][0]} / {oth['period'][1]}{_season_text(ref)} | {step} {metric}, spatial {stat}{' on common pixels' if common_pixels else ''}")
	names = tuple(composite.years_name(s['period'], ref.get('season')) for s in (ref, oth))
	out = {'profile': profile, 'rows': ref_rows + oth_rows, 'csv': None, 'chart': None, 'scale': scale, 'unit': unit,
	       'ylabel': _ylabel(ref, stat), 'title': title, 'periods': {'reference': ref['period'], 'other': oth['period']},
	       'names': names, **_own_season(ref), **({'partial_steps': partial_steps} if partial_steps else {})}
	if csv:
		meta = {'variable': _source_name(variable, source), 'sensor': sensor or '',
		        'reference_period': '/'.join(ref['period']), 'other_period': '/'.join(oth['period']), 'step': step,
		        'metric': metric, 'stat': stat, 'unit': catalog.udunits(unit), 'scale_m': scale}
		out['csv'] = timeseries.write_csv(profile, csv, meta, COMPARISON_COLUMNS)
	if chart and any(r['reference'] is not None or r['other'] is not None for r in profile):
		try:
			labels = {r['part']: r['key'] if step == '16-day' else r['label'][:3] if step == 'monthly' else r['label']
			          for r in profile}
			charts.comparison_png(profile, labels, chart, title=title, ylabel=out['ylabel'] or None, names=names,
			                      source=coverage.source(), rows=out['rows'], season=ref.get('season'))
			out['chart'] = chart
		except ImportError:  # no matplotlib
			pass
	return out


def same_area(source, start, end):
	"""SOURCE (the arguments of the variable) for the other period of a comparison: its conditions on variables with
	dates (where) computed over the reference period, START to END, so both periods keep the same pixels."""
	where = source.get('where')
	return dict(source, where=variables.pin_where(where, start, end)) if where else source


def _z_check(z, start, end, temporal, min_years=anomaly.MIN_YEARS, interannual=None, detrend=False, other=None):
	"""Whether a comparison is in standardized anomalies (Z), after checking that its reference period (START to END)
	has at least MIN_YEARS years (trends.DETREND_MIN_YEARS with DETREND) and that TEMPORAL is not asked (the years make
	it: see _comparison); with DETREND, that the OTHER period (first and last day) does not overlap the reference (the
	p-value of the prediction is that of new years, not of years inside the line)."""
	if detrend and not z:
		raise ValueError('detrend is for the comparison in standardized anomalies (z true): it takes out the trend of '
		                 'the years of the reference')
	if not z:
		return False
	if detrend:
		min_years = max(min_years, trends.DETREND_MIN_YEARS)
	if interannual not in (None, 'mean'):
		raise ValueError('z takes the mean of the years of each period: give no interannual')
	if temporal not in (None, 'period'):
		raise ValueError('z compares the other period with the variation between the years of the reference: each '
		                 'period is aggregated by years (temporal annual) already; give no temporal')
	try:
		years = int(str(end)[:4]) - int(str(start)[:4]) + 1
	except (TypeError, ValueError):
		raise ValueError('give the reference period: start and end, YYYY-MM-DD') from None
	if years < min_years:
		raise ValueError(f'z needs a reference period of at least {min_years} years (its standard deviation between '
		                 f'years), not {start} / {end}')
	if detrend and other and other[0] and other[1] and str(other[0]) <= str(end) and str(other[1]) >= str(start):
		raise ValueError(f'detrend compares the other period with the line of the reference years carried to it: the '
		                 f'other period ({other[0]} / {other[1]}) must not overlap the reference ({start} / {end})')
	return True


def _whole(spec, temporal):
	"""SPEC of a period of a comparison in the aggregation TEMPORAL, without the first and the last seasons, years or
	months whose total (a sum, or the snow cover days) has data in only a part of their days (coverage.whole_period), on
	the same pixels (where). The sum of all the images of a period only has the warnings, as the mean of the SCF."""
	metric = spec.get('metric')
	if not metric or not spec.get('period') or variables.is_static(spec):
		return spec
	if temporal != 'period':  # nor those with a gap, nor, on each pixel, the sums without all their images
		spec = dict(spec, whole=True)
	season = spec.get('season')
	if temporal != 'period':
		steps, step = timeseries.bins(spec, temporal), temporal
	else:
		step = 'annual' if season else None
		if not composite.is_days(metric) and not composite.is_melt(metric):
			if coverage.is_sum(metric) or coverage._is_scf(spec, metric):  # the other means only by years or seasons
				coverage.partial_sums(spec, timeseries.bins(spec, 'annual'), metric, step=step)
			return spec
		steps = [(a.isoformat(), b.isoformat()) for a, b in composite.spans(spec['period'], season)]
	period = coverage.whole_period(dict(spec, metric=metric), steps, step)
	if list(period) == list(spec['period']):
		return spec
	return dict(spec, period=period, where=variables.pin_where(spec.get('where'), *spec['period']))


def _compared_gaps(specs, region, temporal, least=1):
	"""The warnings of the years (or months, with TEMPORAL) with a gap of the collection of the periods SPECS of a
	comparison, which leaves them out, except with TEMPORAL 'period' (one value of all the images): the first days of those
	of each period. ValueError if a period has no other ones, or the first one, the reference, fewer than LEAST: its map
	would be empty."""
	out = []
	for i, spec in enumerate(specs):
		if not spec.get('period') or variables.is_static(spec):
			continue
		steps = timeseries.bins(spec, 'annual' if temporal in (None, 'period') else temporal)
		whole = temporal not in (None, 'period')
		left = _gaps(spec, region, steps, spec['metric'], left_out=whole or 'period')
		out.append(left)
		rest = [a for a, b in steps if a not in left and coverage.in_dates(spec, a, b)]
		if whole and left and 0 < len(rest) < (1 if i else least):
			raise ValueError(f"the period {spec['period'][0]} to {spec['period'][1]} of {coverage._name_of(spec)} has {len(rest)} "
			                 'years without a gap of the collection, and the standardized anomaly needs at least '
			                 f'{least} in the reference: choose a longer period, or a season without the gap')
		if whole and left and not rest:
			raise ValueError(f"the period {spec['period'][0]} to {spec['period'][1]} of {coverage._name_of(spec)} has no year or "
			                 'month with at least '
			                 f'{coverage._whole_share(spec):.0%} of its images (a gap of the collection): choose another period, or a '
			                 'season without the gap')
	return out


def _comparison(region, variable, sensor, start, end, other_start, other_end, metric, temporal, interannual, season,
                quality, res, source, two_periods=False, clip=True, z=False, detrend=False):
	if not other_start or not other_end:
		raise ValueError('give the other period: other_start and other_end')
	if _z_check(z, start, end, temporal, interannual=interannual, detrend=detrend, other=(other_start, other_end)):
		return _z_comparison(region, variable, sensor, start, end, other_start, other_end, metric, season, quality, res,
		                     source, clip, detrend)
	ref = make_spec(variable, sensor, start, end, metric=metric, temporal=temporal, interannual=interannual,
	                season=season, quality=quality, two_periods=two_periods, **source)
	oth = make_spec(variable, sensor, other_start, other_end, metric=metric, temporal=temporal,
	                interannual=interannual, season=season, quality=quality, two_periods=two_periods,
	                **same_area(source, start, end))
	variables.check_dates(ref, 'comparisons of periods')
	if not two_periods:
		ref, oth = _whole(ref, temporal), _whole(oth, temporal)
	regions = areas.region(region)
	native = float(variables.native_scale(ref))
	geom = regions.geometry()
	if not two_periods:
		_compared_gaps((ref, oth), geom, temporal)
	a = variables.image(ref, geom, res or native)
	b = variables.image(oth, geom, res or native)
	img = ee.Image.cat([b.subtract(a), a, b]).rename(['difference', 'reference', 'other'])
	img = img.clipToCollection(regions) if clip else img
	name = (f"{_title(dict(ref, period=None))} ({metric}) | {oth['period'][0]} / {oth['period'][1]} - "
	        f"{ref['period'][0]} / {ref['period'][1]}{_season_text(ref)}")
	return ref, regions, img, native, name


def _z_fdr(fdr, z):
	"""FDR of a comparison of periods (trends.check_fdr), only with Z (the p-values of its standardized anomaly)."""
	q = trends.check_fdr(fdr)
	if q and not z:
		raise ValueError('fdr is for the comparison in standardized anomalies (z true): the p-values of the difference '
		                 'of the means of the years')
	return q


Z_BANDS = ['z', 'difference', 'reference', 'reference_std', 'other', 'p_value']


def _z_star(info, spec, other_start, other_end, detrend=False):
	"""Into the FDR INFO of a map of z of the reference SPEC against OTHER_START to OTHER_END: 'years' (those of the
	reference and of the other period, in its season) and 'z_star', the |z| that a pixel with all of them needs
	(trends.z_threshold, with DETREND that of the reference without its trend; None without a threshold)."""
	gaps = spec.get('gap_years') or (set(), set())  # those left out (_compared_gaps)
	ref = [y for y, a, _ in composite.windows(spec['period'], spec.get('season')) if a.isoformat() not in gaps[0]]
	period = _whole(dict(spec, period=[str(other_start), str(other_end)]), 'annual')['period']  # as _z_comparison
	other = [y for y, a, _ in composite.windows(period, spec.get('season')) if a.isoformat() not in gaps[1]]
	lever = trends.detrend_lever(ref, other) if detrend else None
	info.update(years=[len(ref), len(other)], z_star=trends.z_threshold(info.get('p_star'), len(ref), len(other), lever))
	return info


def _z_comparison(region, variable, sensor, start, end, other_start, other_end, metric, season, quality, res, source,
                  clip=True, detrend=False):
	"""The standardized anomaly (z) of each pixel: the METRIC of each year (in its SEASON) of the other period, their
	mean, minus the mean of the METRIC of each year of the reference period (START to END), divided by the sample
	standard deviation of those of the reference years (that of Earth Engine, of the population, × sqrt(n / (n - 1)),
	n the years with a value on the pixel, as anomalies does in the series); masked where that deviation is 0 or the
	pixel has fewer than anomalies.MIN_YEARS years. Bands Z_BANDS: z, the
	difference other - reference, the reference (mean of its years), its standard deviation between years, the
	other period (mean of its years) and the two-sided p-value of the difference of the means: Student's t =
	difference / (reference_std sqrt(1/k + 1/n)), n - 1 degrees of freedom (n and k the years with a value of the
	reference and of the other period on the pixel; years independent and normal, of the same variance), the test of
	whether the years of the other period belong to those of the reference (trends.student_p_image). With DETREND, the
	linear trend of the reference years is taken out (trends.detrended_z): reference is the prediction of their line
	for the mean year of the other period, reference_std the residual standard deviation around it, and the p-value
	that of that prediction (n - 2 degrees of freedom; at least trends.DETREND_MIN_YEARS years)."""
	ref = make_spec(variable, sensor, start, end, metric=metric, temporal='annual', interannual='mean', season=season,
	                quality=quality, **source)
	sd_spec = make_spec(variable, sensor, start, end, metric=metric, temporal='annual', interannual='std',
	                    season=season, quality=quality, **source)
	n_spec = make_spec(variable, sensor, start, end, metric=metric, temporal='annual', interannual='count',
	                   season=season, quality=quality, **source)
	oth = make_spec(variable, sensor, other_start, other_end, metric=metric, temporal='annual', interannual='mean',
	                season=season, quality=quality, **same_area(source, start, end))
	k_spec = make_spec(variable, sensor, other_start, other_end, metric=metric, temporal='annual',
	                   interannual='count', season=season, quality=quality, **same_area(source, start, end))
	variables.check_dates(ref, 'comparisons of periods')
	ref, sd_spec, n_spec, oth, k_spec = (_whole(s, 'annual') for s in (ref, sd_spec, n_spec, oth, k_spec))
	whole = len(composite.windows(ref['period'], ref.get('season')))
	least = max(anomaly.MIN_YEARS, trends.DETREND_MIN_YEARS if detrend else 0)
	if whole < least:  # without the seasons cut: the map would have no pixel
		raise ValueError(f"z needs a reference period of at least {least} whole {'seasons' if ref.get('season') else 'years'}, "
		                 f'and {start} to {end} has {whole}: choose a longer one')
	regions = areas.region(region)
	native = float(variables.native_scale(ref))
	geom = regions.geometry()
	a = variables.image(ref, geom, res or native)
	sd = variables.image(sd_spec, geom, res or native)
	n = variables.image(n_spec, geom, res or native)
	b = variables.image(oth, geom, res or native)
	k = variables.image(k_spec, geom, res or native)
	left = _compared_gaps((ref, oth), geom, 'annual', least)
	ref = dict(ref, gap_years=left)  # for _z_star
	years = composite.windows(ref['period'], ref.get('season'))  # at most the years of the reference
	if detrend:  # the years of each period, from their line (trends.yearly_collection: the same values as image)
		res_ = res or native
		img = trends.detrended_z(trends.yearly_collection(ref, geom, res_, 'annual', 0, ref['metric']),
		                         trends.yearly_collection(oth, geom, res_, 'annual', 0, ref['metric']), years[0][0],
		                         len(years) - 2).rename(Z_BANDS)
	else:
		sd = sd.multiply(n.divide(n.subtract(1)).sqrt())  # population -> sample
		sd = sd.updateMask(sd.gt(0).And(n.gte(anomaly.MIN_YEARS)))
		diff = b.subtract(a)
		t = diff.divide(sd.multiply(k.pow(-1).add(n.pow(-1)).sqrt()))
		p = trends.student_p_image(t, n.subtract(1).round(), len(years) - 1)
		img = ee.Image.cat([diff.divide(sd), diff, a, sd, b, p]).rename(Z_BANDS)
	img = img.clipToCollection(regions) if clip else img
	name = (f"{_title(dict(ref, period=None))} ({metric} of each year) | standardized anomaly of "
	        f"{oth['period'][0]} / {oth['period'][1]} against {ref['period'][0]} / {ref['period'][1]}"
	        f"{' without its trend' if detrend else ''}{_season_text(ref)}")
	return ref, regions, img, native, name


@_cited
def compare_map(region, variable=None, sensor=None, start=None, end=None, other_start=None, other_end=None,
                metric='median', temporal='period', interannual='mean', season=None, quality=None, vmin=None,
                vmax=None, palette=None, thumbnail=None, percentiles=None, z=False, fdr=None, detrend=False, **source):
	"""Map of the difference between the variable aggregated in time over another period (OTHER_START to OTHER_END)
	and over the reference period (START to END), over REGION (e.g. the median NDVI of 2023 minus that of
	2018-2021). Earth Engine tiles (the values cannot be queried: download_comparison for that). The colour ramp is
	symmetric around 0, up to the largest in absolute value of the PERCENTILES (default [1, 99]) of the difference
	over the region, or from VMIN to VMAX. With Z, the standardized anomaly instead (see _z_comparison): the METRIC of
	each year of the other period minus the mean of those of the years of the reference period (at least 3), divided
	by their standard deviation; its unit is the standard deviation (z, unitless), with the same symmetric ramp.
	FDR (e.g. 0.1; only with Z): only the pixels whose other period differs from the years of the reference at that
	false discovery rate of Benjamini-Hochberg over the pixels of the region (the p-values of Student's t of the
	difference of the means, see _z_comparison; as trend_map: every pixel of the data, or in a bigger region those
	under trends.FDR_POINTS random points); the result says it in fdr, and without any significant pixel in
	none_significant, with a warning, as trend_map.
	DETREND (only with Z, a reference of at least 4 years): the linear trend of the years of the reference taken out,
	so that a steady trend that goes on is not read as a change: the other period against the prediction of the line of
	the reference years for its mean year, in units of the residual standard deviation (see _z_comparison). The
	prediction is an extrapolation: it is more uncertain the farther the other period is, and the p-value says so.
	Returns {'url', 'min', 'max', 'palette', 'stretch', 'name', 'unit', 'bounds', 'thumbnail'} (thumbnail None, and the
	reason in thumbnail_error, if Earth Engine cannot make the PNG preview) and, without FDR, no_data (see map_layer)."""
	pct = maps.check_percentiles(percentiles)
	_z_check(z, start, end, temporal, interannual=interannual, detrend=detrend, other=(other_start, other_end))
	fdr = _z_fdr(fdr, z)
	spec, regions, img, native, name = _comparison(region, variable, sensor, start, end, other_start, other_end, metric,
	                                               temporal, interannual, season, quality, None, source, clip=False, z=z,
	                                               detrend=detrend)
	fdr_info, nothing, counted = None, None, {}
	if fdr:
		img, fdr_info = trends.fdr_mask(img, regions.geometry(), native, fdr, sample=_p_sample(regions, native))
		_z_star(fdr_info, spec, other_start, other_end, detrend)
		name = f'{name}, {trends.fdr_note(fdr_info)}'
		nothing = _nothing(fdr_info)
	whole = img.select('z' if z else 'difference')  # the preview is clipped on its own pixels (see _preview)
	diff = whole.clipToCollection(regions)
	if nothing:  # no colours to compute
		vis, stretch = trends.vis('difference', palette=diverging(spec)), None
	elif vmin is None or vmax is None:
		auto, computed = maps.vis_params(diff.rename('value'), regions.geometry(), None, native, percentiles=pct,
		                                 describe=True, counted=counted, kept=_kept_mask(spec, regions, native))
		vis = trends.vis('difference', auto['min'], auto['max'], diverging(spec))
		given = (vmin is not None, vmax is not None)
		if computed['method'] == 'catalog':  # no range in the catalog for a difference: -1 to 1
			fixed = ('-1 to 1 (the percentiles of the difference were not computed: Earth Engine could not compute '
			         'them)')
			stretch = {'method': 'catalog', 'text': f'from {fixed}'} if not any(given) else {
				'method': 'mixed', 'given': 'min' if given[0] else 'max', 'catalog': True,
				'text': f"{'minimum' if given[0] else 'maximum'} given by the user, the other end that of {fixed}"}
		else:
			stretch = maps.stretch_of(f"the {'z' if z else 'difference'} over the region", pct, *given, symmetric=True)
		if any(given):  # the end given, the other that of the symmetric range
			vis = dict(vis, **({'min': float(vmin)} if given[0] else {}), **({'max': float(vmax)} if given[1] else {}))
			vis['min'], vis['max'] = maps.ordered(vis['min'], vis['max'], given, 'the difference')
	else:
		vis = {'min': vmin, 'max': vmax, 'palette': diverging(spec)}
		stretch = maps.stretch_of(None, pct, True, True)
	if palette:
		vis['palette'] = maps.ramp(None, palette)
	out = dict(vis, url=maps.tile_url(diff, vis), stretch=stretch, name=name if z else f'{name}: difference',
	           unit='[unitless]' if z else _unit(spec), thumbnail=None, **_extent(regions),
	           **({'fdr': fdr_info} if fdr_info else {}))
	out.update(_no_colours(nothing, 'difference'))
	if not fdr:  # with it, the pixels that are not significant have no colour either
		out.update(_no_data(spec, diff, regions, native, counted, 'z' if z else 'periods'))
	return _preview(out, whole, vis, regions, native, thumbnail, grey=None if fdr else spec)


@_cited
def download_comparison(region, variable=None, sensor=None, start=None, end=None, other_start=None, other_end=None,
                        metric='median', temporal='period', interannual='mean', season=None, quality=None,
                        resolution=None, crs='auto', path=None, max_pixels=None, tile=512, workers=8, progress=None,
                        percentiles=None, vmin=None, vmax=None, z=False, fdr=None, detrend=False, **source):
	"""Download the comparison of two periods (see compare_map) to the GeoTIFF PATH, with the bands 'difference'
	(other - reference), 'reference' and 'other' (NoData -9999), on a grid of RESOLUTION metres (default: that of the
	data; 2, 3, ... times bigger if the grid has more than MAX_PIXELS).
	Returns {'file', 'bands', 'grid', 'resolution', 'native_resolution', 'name', 'unit', 'min', 'max' (symmetric
	range of the difference: up to the largest in absolute value of its PERCENTILES, default [1, 99]; or VMIN and
	VMAX), 'palette', 'stretch', 'no_data' (without FDR; see map_layer)}. With Z, the standardized anomaly (see compare_map): the bands z, difference,
	reference (mean of its years), reference_std (their standard deviation), other (mean of its years) and p_value
	(Student's t of the difference of the means, see _z_comparison), and the colours of the z; with FDR (only with
	Z), NoData where p_value > p* of Benjamini-Hochberg over the pixels of the grid, and 'fdr' in the result and in
	the metadata of the GeoTIFF. The 'unit' is then that of the z (none), and 'variable_unit' that of the variable, of
	the bands difference, reference, reference_std and other. With DETREND (only with Z), the trend of the reference taken out (see compare_map):
	reference is then the prediction of its line for the other period and reference_std the residual deviation."""
	areas.need_gdal()  # before Earth Engine
	pct = maps.check_percentiles(percentiles)
	z = _z_check(z, start, end, temporal, interannual=interannual, detrend=detrend, other=(other_start, other_end))
	fdr = _z_fdr(fdr, z)
	regions_ = areas.region(region)
	spec0 = make_spec(variable, sensor, start, end, metric=metric, temporal=temporal, interannual=interannual,
	                  season=season, quality=quality, **source)
	variables.check_dates(spec0, 'comparisons of periods')
	grid, res = _fit_grid(regions_, resolution, crs, max_pixels, variables.native_scale(spec0))
	spec, regions, img, native, name = _comparison(regions_, variable, sensor, start, end, other_start, other_end,
	                                               metric, temporal, interannual, season, quality, res, source, z=z,
	                                               detrend=detrend)
	fdr_info = None
	if fdr:  # the p-values of the pixels of the grid: those of the file
		img, fdr_info = trends.fdr_mask(img, regions.geometry(), res, fdr, grid=grid)
		_z_star(fdr_info, spec, other_start, other_end, detrend)
		name = f'{name}, {trends.fdr_note(fdr_info)}'
	path = path or _slug(f"{'anomaly' if z else 'comparison'}_{_what(variable, sensor, source)}_{metric}_{start}_{end}_"
	                     f"{other_start}_{other_end}" + ('_detrend' if detrend else '') + (f'_fdr{fdr:g}' if fdr else '')
	                     ) + '.tif'
	bands = Z_BANDS if z else ['difference', 'reference', 'other']
	download(img, grid, path, tile=tile, workers=workers, progress=progress, bands=bands,
	         metadata={'source': 'Google Earth Engine', 'monitoreo': json.dumps(dict(
	             variables.describe(spec), reference=[start, end], other=[other_start, other_end],
	             **({'z': True} if z else {}), **({'detrend': True} if detrend else {}),
	             **({'fdr': fdr_info} if fdr_info else {})), default=str)})
	colours, stretch = _file_colours(path, pct, vmin, vmax, symmetric=True,
	                                 over='the z in the file' if z else 'the difference in the file')
	vis = dict(trends.vis('difference', palette=diverging(spec)), **colours)
	out = dict(vis, stretch=stretch, file=path, bands=bands, grid=grid.describe(), resolution=res,
	           native_resolution=native, name=name, unit='[unitless]' if z else _unit(spec),
	           **({'variable_unit': _unit(spec)} if z else {}), **({'fdr': fdr_info} if fdr_info else
	                                                               _file_no_data(spec, path, grid, regions, res, 'z' if z else 'periods')))
	return {**out, **_no_colours(_nothing(fdr_info) if fdr_info else None, 'difference')}


BURN_COLUMNS = ['region', 'class', 'label', 'dnbr_min', 'dnbr_max', 'ha', 'no_data_ha', 'no_data_percent']
RBR_COLUMNS = ['region', 'mean', 'median', 'std', 'cv', 'p10', 'p90', 'min', 'max', 'ha', 'no_data_ha', 'no_data_percent']
RDNBR_COLUMNS = ['region', 'class', 'label', 'rdnbr_min', 'rdnbr_max', 'ha', 'no_data_ha', 'no_data_percent']
BURN_INDICES = ('dNBR', 'RBR', 'RdNBR')
# the sensors of each burn index (those of its entries of the catalog: NBR, RBR, RdNBR)
BURN_SENSORS = {'dNBR': ('Sentinel-2', 'Landsat'), 'RBR': ('Sentinel-2', 'Landsat'),
                'RdNBR': ('Sentinel-2', 'Landsat', 'Modis')}


@_cited
def burn_severity(region, sensor='Sentinel-2', start=None, end=None, other_start=None, other_end=None,
                  metric='median', season=None, quality=None, resolution=None, crs='auto', path=None, csv=None,
                  max_pixels=None, tile=512, workers=8, progress=None, index='dNBR', where=None, collection=None,
                  perimeter=None, burned_min=None, min_ha=None, offset_region=None, seed=None, largest=False):
	"""Burn severity of a fire over each feature of REGION (see monitoreo.fire): the dNBR, NBR of a period before the
	fire (START to END) minus NBR of a period after it (OTHER_START to OTHER_END), each the METRIC of the images of
	SENSOR ('Sentinel-2' or 'Landsat') in its period, and its classes of the USGS (Key & Benson 2006). The hectares of
	each class are computed by Earth Engine on pixels of RESOLUTION metres (default: those of the data; 1 to 10 km in a
	large area). Writes the
	table to CSV and, with PATH, a GeoTIFF with the bands dnbr, severity (class -2 to 4), nbr_before and nbr_after.
	Returns {'index': 'dNBR', 'classes': [{region, class, label, dnbr_min, dnbr_max, ha, no_data_ha, no_data_percent}],
	'burned_ha': {region: hectares with dNBR >= 0.1}, 'scale', 'title', 'csv', 'file', 'bands', 'grid', 'resolution',
	'native_resolution'}. no_data_ha and no_data_percent (also in the statistics of the RBR and the RdNBR): the part of the region
	without data in one of the periods or in both, the same in all its rows, which the hectares and the burned area do not count;
	from fire.NO_DATA_WARNED (5 %), a coverage.BurnNoDataWarning.

	With INDEX 'RBR', the Relativized Burn Ratio instead: RBR = dNBR / (NBR before + 1.001), with the NBR of the
	catalog entry RBR (bands B8A and B12 in Sentinel-2, as Silva-Cardoza et al. 2022; NIR and SWIR2 in Landsat),
	without phenological correction and on the scale of the dNBR (the articles multiply it by 1000). A continuous
	map, without classes: {'index': 'RBR', 'stats': [{region, mean, median, std (standard deviation), cv (coefficient
	of variation, %), p10, p90, min, max, ha (of the pixels with values)}], ...} and the GeoTIFF bands rbr, dnbr,
	nbr_before and nbr_after.

	With INDEX 'RdNBR', the relative dNBR of Miller & Thode 2007: RdNBR = dNBR / sqrt(|NBR before|), with |NBR
	before| at least 0.001 (Howe et al. 2022), with the NBR of the catalog entry RdNBR (B8A and B12 in Sentinel-2, as
	the dNBR and the RBR; NIR and SWIR2 in Landsat; bands 2 and 7 of the daily surface reflectance of MODIS, SENSOR
	'Modis': Terra, MOD09GA, or, with COLLECTION 'MODIS/061/MYD09GA', Aqua), without the offset of the dNBR of the
	unburned area around the fire unless OFFSET_REGION gives it (see below) and on the scale of the dNBR (the article multiplies it by 1000), and its classes
	of the article (its Table 4: 0 unchanged, RdNBR < 0.069; 1 low, 0.069 to 0.316; 2 moderate, 0.316 to 0.641; 3
	high, >= 0.641): {'index': 'RdNBR', 'classes': [{region, class, label, rdnbr_min, rdnbr_max, ha}], 'burned_ha':
	{region: hectares with RdNBR >= 0.069, those of the classes low to high}, 'stats': [{region, mean, median, p10,
	p90, min, max, ha}] of the RdNBR, ...}, the table of the classes in CSV and the GeoTIFF bands rdnbr, severity
	(class 0 to 3), dnbr, nbr_before and nbr_after.

	The median and the percentiles of the statistics of the RBR and the RdNBR come from a histogram of
	fire.PERCENTILE_BUCKETS buckets (see fire.stats_reducer): within about 0.001 of those of the pixels, even with a
	few extreme values.

	WHERE: only the pixels that pass these conditions on variables (as in the other tools), computed over the period
	before the fire.

	QUALITY: the pixel filters, as in the other tools, except the water: with it on (the default), the permanent water
	of the JRC Global Surface Water (fire.burn_quality), as the water flagged in each image takes burned pixels for
	water; {'water': 'qa'} keeps those flags, {'water': 'off'} (or False) none (sensors.water_mode).

	PERIMETER: the vector file (.gpkg, .geojson or .shp) where to write the perimeter of the burned area, to use
	it as the region of other analyses ({'file': PERIMETER, 'name_field': 'region'}): a feature for each feature of
	REGION, a MultiPolygon in EPSG:4326 of its burned pixels (index at least BURNED_MIN: by default the value from
	which a pixel is burned, dNBR 0.1, or changed, RdNBR 0.069; the RBR, without classes, needs it), joined when they
	touch, even by a corner, without the patches of less than MIN_HA hectares (default fire.PERIMETER_MIN_HA, 1 ha)
	and with the unburned islands of less than MIN_HA inside them filled (0: every burned pixel, every island). Its
	fields are those of fire.PERIMETER_FIELDS: region, ha (its area), patches (its burned patches of 8 connected
	pixels), index, burned_min, min_ha, sensor, before and after. The answer then has also 'perimeter' (its path),
	'perimeter_ha' ({region: hectares}), 'perimeter_patches' ({region: patches}), 'burned_min' and 'min_ha'. SEED (a
	point [lon, lat]) or LARGEST: the perimeter keeps only the burned patch nearest to SEED (the one that contains it, if
	any) or the largest one, in each feature of REGION: the fire alone in a large region, without the other patches
	that pass BURNED_MIN (other fires, harvests, the drying of pastures); 'perimeter_kept' says which. The classes and
	statistics are still those of the whole REGION: give the perimeter as the region of another burn_severity for those
	of the fire alone.

	OFFSET_REGION (a region, as REGION; e.g. an unburned area around the fire, of the same vegetation): the median dNBR
	of its pixels (the change between both periods that is not the fire: phenology, drought, the drying of pastures and
	heath) is subtracted from the dNBR before its classes, the RBR and the RdNBR, the offset of Miller & Thode (2007)
	and Parks et al. (2014): dNBR - offset, (dNBR - offset) / (NBR before + 1.001) and (dNBR - offset) / sqrt(|NBR
	before|). The answer has 'offset' (that median) and the band dnbr of the GeoTIFF is the dNBR without it."""
	if path or perimeter:
		areas.need_gdal('Writing a GeoTIFF or the perimeter of the burned area')  # before Earth Engine
	index = {i.lower(): i for i in BURN_INDICES}.get(str(index or 'dNBR').lower())
	if index is None:
		raise ValueError(f"unknown burn index: use {', '.join(BURN_INDICES[:-1])} or {BURN_INDICES[-1]}")
	quality = fire.burn_quality(quality)  # the permanent water, not the water flags that take burned pixels for water
	outline = _perimeter_args(index, perimeter, burned_min, min_ha, sensor, (start, end), (other_start, other_end),
	                          seed, largest)
	offset_regions = areas.region(offset_region) if offset_region else None
	known = {s.lower().replace(' ', ''): s for s in BURN_SENSORS[index]}
	if sensor is not None and str(sensor).lower().replace(' ', '') not in known:
		raise ValueError(f"the burn index {index} is computed with the sensors {', '.join(BURN_SENSORS[index])}, not "
		                 f"{sensor}" + (': MODIS only with index RdNBR' if str(sensor).lower() == 'modis' else ''))
	if collection and (index != 'RdNBR' or str(sensor or '').lower().replace(' ', '') != 'modis'):
		raise ValueError('collection is only for the index RdNBR with sensor Modis (MODIS/061/MOD09GA, Terra, or '
		                 'MODIS/061/MYD09GA, Aqua)')
	if index == 'RBR':
		return _rbr(region, sensor, start, end, other_start, other_end, metric, season, quality, resolution, crs, path,
		            csv, max_pixels, tile, workers, progress, where, outline=outline, **_offset_kw(offset_regions))
	if index == 'RdNBR':
		return _rdnbr(region, sensor, start, end, other_start, other_end, metric, season, quality, resolution, crs,
		              path, csv, max_pixels, tile, workers, progress, where, collection, outline=outline,
		              **_offset_kw(offset_regions))
	regions_ = areas.region(region)
	spec0 = make_spec('NBR', sensor, start, end, metric=metric, season=season, quality=quality)
	grid, res = _fit_grid(regions_, resolution, crs, max_pixels, variables.native_scale(spec0))
	spec, regions, img, native, name = _comparison(regions_, 'NBR', sensor, start, end, other_start, other_end,
	                                               metric, 'period', 'mean', season, quality, res,
	                                               {'where': where} if where else {})
	dnbr, offset = _offset(img.select('reference').subtract(img.select('other')).rename('dnbr'), offset_regions, res,
	                       grid.crs, lambda r: _comparison(r, 'NBR', sensor, start, end, other_start, other_end, metric,
	                                                       'period', 'mean', season, quality, res,
	                                                       {'where': where} if where else {})[2])
	severity = fire.classify(dnbr)
	kept = variables.mask(spec, regions.geometry(), res)
	stats = _class_hectares(severity, kept).reduceRegions(collection=regions, reducer=ee.Reducer.sum().group(1, 'class'), scale=res,
	                               crs=grid.crs, tileScale=4).getInfo()['features']
	classes = []
	for f in stats:
		classes += fire.table(f['properties'].get('groups'), str(f['properties'].get('name')))
	burned = {}
	for r in classes:
		burned[r['region']] = burned.get(r['region'], 0.0) + (r['ha'] if r['class'] >= 1 else 0.0)
	title = (f"Burn severity (dNBR, USGS) {sensor} ({metric}){_kept(where)} | before {spec['period'][0]} / {spec['period'][1]}, "
	         f"after {other_start} / {other_end}")
	out = {'index': 'dNBR', 'classes': classes, 'burned_ha': burned, 'scale': res, 'title': title, 'csv': None,
	       'file': None, 'bands': None, 'grid': grid.describe(), 'resolution': res, 'native_resolution': native,
	       **_offset_answer(offset)}
	if csv:
		meta = {'sensor': sensor, 'before': f'{start}/{end}', 'after': f'{other_start}/{other_end}', 'metric': metric,
		        'scale_m': res, **_offset_answer(offset)}
		out['csv'] = timeseries.write_csv(classes, csv, meta, BURN_COLUMNS)
	if path:
		bands = ['dnbr', 'severity', 'nbr_before', 'nbr_after']
		image = ee.Image.cat([dnbr, severity.toFloat(), img.select('reference'), img.select('other')]).rename(bands)
		download(image, grid, path, tile=tile, workers=workers, progress=progress, bands=bands,
		         metadata={'source': 'Google Earth Engine', 'monitoreo': json.dumps(dict(
		             variables.describe(spec), before=[start, end], after=[other_start, other_end],
		             severity='USGS, Key & Benson 2006', **_offset_answer(offset)), default=str)})
		out.update(file=path, bands=bands)
	if outline:
		out.update(_burn_perimeter(dnbr, regions, res, grid.crs, outline))
	_warn_burn_no_data(spec, out)
	return out


# the statistics of the RBR and the RdNBR: the standard deviation and the coefficient of variation (%) too
BURN_STATS = ('mean', 'median', 'std', 'cv', 'p10', 'p90', 'min', 'max')
_BURN_OUTPUTS = {'mean': 'mean', 'median': 'median', 'std': 'stdDev', 'p10': 'p10', 'p90': 'p90', 'min': 'min',
                 'max': 'max'}  # the outputs of fire.stats_reducer


def _class_hectares(severity, kept=None):
	"""The ee.Image of the hectares of each pixel and the class of the image SEVERITY, that of the pixels without data
	(classes.NO_DATA) too, only on the pixels of KEPT (the conditions of where: monitoreo.variable.mask; None: all)."""
	full = classes.with_no_data(severity.toInt16(), kept)
	return ee.Image.pixelArea().divide(1e4).updateMask(full.mask()).addBands(full)


def _warn_burn_no_data(spec, out):
	"""Warn of the regions of the answer OUT of burn_severity, of SPEC, with a large part without data (fire.no_data_warning)."""
	from . import sensors
	entry = variables.entry_of(spec)
	text = fire.no_data_warning(out, [f.replace('_', ' ') for f in coverage.removable(spec)],
	                            entry.get('col') == coverage.LANDSAT and bool(sensors.landsat7(spec.get('quality'))))
	if text:
		coverage._warn(text, coverage.BurnNoDataWarning)


def _burn_stats(index, band, regions, scale, crs, kept=None):
	"""The statistics of the burn index INDEX (an ee.Image of the band BAND, rbr or rdnbr) over each feature of REGIONS,
	with the percentiles of fire.stats_reducer: [{region, mean, median, std, cv, p10, p90, min, max, ha (of the pixels
	with values), no_data_ha, no_data_percent (of the others; only on the pixels of KEPT, the conditions of where, if given)}]."""
	area = ee.Image.pixelArea().divide(1e4)
	ha = area.updateMask(index.mask()).rename('ha')
	every = (area if kept is None else area.updateMask(kept)).rename('every')
	stats = index.addBands(ha).addBands(every).reduceRegions(
		collection=regions, reducer=fire.stats_reducer().combine(ee.Reducer.sum(), '', True), scale=scale, crs=crs,
		tileScale=4).getInfo()['features']
	rows = []
	for f in stats:
		p = f['properties']
		rows.append(dict({'region': str(p.get('name'))},
		                 **{k: composite.value_of(p, k, _BURN_OUTPUTS, f'{band}_') for k in BURN_STATS},
		                 ha=p.get('ha_sum') or 0.0,
		                 **fire.no_data_share(max(0.0, (p.get('every_sum') or 0.0) - (p.get('ha_sum') or 0.0)), p.get('every_sum'))))
	return rows


def _rbr(region, sensor, start, end, other_start, other_end, metric, season, quality, resolution, crs, path, csv,
         max_pixels, tile, workers, progress, where=None, outline=None, offset_regions=None):
	"""burn_severity with the index RBR."""
	regions_ = areas.region(region)
	spec0 = make_spec('RBR', sensor, start, end, metric=metric, season=season, quality=quality, two_periods=True)
	grid, res = _fit_grid(regions_, resolution, crs, max_pixels, variables.native_scale(spec0))
	spec, regions, img, native, name = _comparison(regions_, 'RBR', sensor, start, end, other_start, other_end,
	                                               metric, 'period', 'mean', season, quality, res,
	                                               {'where': where} if where else {}, two_periods=True)
	before, after = img.select('reference'), img.select('other')
	dnbr, offset = _offset(before.subtract(after).rename('dnbr'), offset_regions, res, grid.crs,
	                       lambda r: _comparison(r, 'RBR', sensor, start, end, other_start, other_end, metric, 'period',
	                                             'mean', season, quality, res, {'where': where} if where else {},
	                                             two_periods=True)[2])
	rbr = fire.rbr(dnbr, before)
	rows = _burn_stats(rbr, 'rbr', regions, res, grid.crs, variables.mask(spec, regions.geometry(), res))
	title = (f"Relativized Burn Ratio (RBR) {sensor} ({metric}){_kept(where)} | before {spec['period'][0]} / {spec['period'][1]}, "
	         f"after {other_start} / {other_end}")
	out = {'index': 'RBR', 'stats': rows, 'scale': res, 'title': title, 'csv': None, 'file': None, 'bands': None,
	       'grid': grid.describe(), 'resolution': res, 'native_resolution': native, **_offset_answer(offset)}
	if csv:
		meta = {'index': 'RBR', 'sensor': sensor, 'before': f'{start}/{end}', 'after': f'{other_start}/{other_end}',
		        'metric': metric, 'scale_m': res, **_offset_answer(offset)}
		out['csv'] = timeseries.write_csv(rows, csv, meta, RBR_COLUMNS)
	if path:
		bands = ['rbr', 'dnbr', 'nbr_before', 'nbr_after']
		image = ee.Image.cat([rbr, dnbr, before, after]).rename(bands)
		download(image, grid, path, tile=tile, workers=workers, progress=progress, bands=bands,
		         metadata={'source': 'Google Earth Engine', 'monitoreo': json.dumps(dict(
		             variables.describe(spec), before=[start, end], after=[other_start, other_end],
		             index='RBR = dNBR / (NBR before + 1.001)', **_offset_answer(offset)), default=str)})
		out.update(file=path, bands=bands)
	if outline:
		out.update(_burn_perimeter(rbr, regions, res, grid.crs, outline))
	_warn_burn_no_data(spec, out)
	return out


def _rdnbr(region, sensor, start, end, other_start, other_end, metric, season, quality, resolution, crs, path, csv,
           max_pixels, tile, workers, progress, where=None, collection=None, outline=None, offset_regions=None):
	"""burn_severity with the index RdNBR (Miller & Thode 2007), with the classes of the article."""
	regions_ = areas.region(region)
	source = dict({'where': where} if where else {}, **({'collection': collection} if collection else {}))
	spec0 = make_spec('RdNBR', sensor, start, end, metric=metric, season=season, quality=quality, two_periods=True,
	                  collection=collection)
	grid, res = _fit_grid(regions_, resolution, crs, max_pixels, variables.native_scale(spec0))
	spec, regions, img, native, name = _comparison(regions_, 'RdNBR', sensor, start, end, other_start, other_end,
	                                               metric, 'period', 'mean', season, quality, res, source,
	                                               two_periods=True)
	before, after = img.select('reference'), img.select('other')
	dnbr, offset = _offset(before.subtract(after).rename('dnbr'), offset_regions, res, grid.crs,
	                       lambda r: _comparison(r, 'RdNBR', sensor, start, end, other_start, other_end, metric,
	                                             'period', 'mean', season, quality, res, source, two_periods=True)[2])
	rdnbr = fire.rdnbr(dnbr, before)
	severity = fire.classify(rdnbr, 'RdNBR')
	kept = variables.mask(spec, regions.geometry(), res)
	groups = _class_hectares(severity, kept).reduceRegions(
		collection=regions, reducer=ee.Reducer.sum().group(1, 'class'), scale=res, crs=grid.crs, tileScale=4).getInfo()['features']
	classes = []
	for f in groups:
		classes += fire.table(f['properties'].get('groups'), str(f['properties'].get('name')), 'RdNBR')
	burned = {}
	for r in classes:
		burned[r['region']] = burned.get(r['region'], 0.0) + (r['ha'] if r['class'] >= 1 else 0.0)
	rows = _burn_stats(rdnbr, 'rdnbr', regions, res, grid.crs, kept)
	col = variables.entry_of(spec)['col']  # MODIS: its product, so that Terra (MOD09GA) and Aqua (MYD09GA) differ
	product = f" {col.split('/')[-1]}" if str(sensor).lower() == 'modis' else ''
	title = (f"Burn severity (RdNBR, Miller & Thode 2007) {sensor}{product} ({metric}){_kept(where)} | before {spec['period'][0]} / "
	         f"{spec['period'][1]}, after {other_start} / {other_end}")
	out = {'index': 'RdNBR', 'classes': classes, 'burned_ha': burned, 'stats': rows, 'scale': res, 'title': title,
	       'csv': None, 'file': None, 'bands': None, 'grid': grid.describe(), 'resolution': res,
	       'native_resolution': native, **_offset_answer(offset)}
	if csv:
		meta = {'index': 'RdNBR', 'sensor': sensor, 'before': f'{start}/{end}', 'after': f'{other_start}/{other_end}',
		        'metric': metric, 'scale_m': res, **_offset_answer(offset)}
		out['csv'] = timeseries.write_csv(classes, csv, meta, RDNBR_COLUMNS)
	if path:
		bands = ['rdnbr', 'severity', 'dnbr', 'nbr_before', 'nbr_after']
		image = ee.Image.cat([rdnbr, severity.toFloat(), dnbr, before, after]).rename(bands)
		download(image, grid, path, tile=tile, workers=workers, progress=progress, bands=bands,
		         metadata={'source': 'Google Earth Engine', 'monitoreo': json.dumps(dict(
		             variables.describe(spec), before=[start, end], after=[other_start, other_end],
		             index='RdNBR = dNBR / sqrt(max(|NBR before|, 0.001))',
		             severity='Miller & Thode 2007 (Table 4)', **_offset_answer(offset)), default=str)})
		out.update(file=path, bands=bands)
	if outline:
		out.update(_burn_perimeter(rdnbr, regions, res, grid.crs, outline))
	_warn_burn_no_data(spec, out)
	return out


def _perimeter_args(index, path, burned_min, min_ha, sensor, before, after, seed=None, largest=False):
	"""What burn_severity needs for the perimeter of the burned area, checked before computing anything: {path,
	index, burned_min, min_ha, sensor, before, after, keep (fire.check_keep of SEED and LARGEST)}, or None without PATH
	(and then neither BURNED_MIN, MIN_HA, SEED nor LARGEST)."""
	keep = fire.check_keep(seed, largest)
	if not path:
		if burned_min is not None or min_ha is not None or keep is not None:
			raise ValueError('burned_min, min_ha, seed and largest are for the perimeter of the burned area: give also '
			                 f"perimeter, the vector file to write ({', '.join(areas.VECTOR_DRIVERS)})")
		return None
	areas.vector_driver(path)
	min_ha = fire.PERIMETER_MIN_HA if min_ha is None else float(min_ha)
	if min_ha < 0:
		raise ValueError('min_ha, the smallest burned patch and unburned island of the perimeter, cannot be negative')
	return {'path': path, 'index': index, 'burned_min': fire.burned_min(index, burned_min), 'min_ha': min_ha,
	        'sensor': sensor, 'before': '/'.join(map(str, before)), 'after': '/'.join(map(str, after)),
	        **({'keep': keep} if keep is not None else {})}


def _burn_perimeter(value, regions, scale, crs, outline):
	"""Write the perimeter of the burned area (fire.perimeter) of the burn index VALUE over each feature of REGIONS,
	with pixels of SCALE metres in CRS, to the vector file of OUTLINE (see _perimeter_args). Returns {'perimeter',
	'perimeter_ha', 'perimeter_patches', 'burned_min', 'min_ha'} for the answer of burn_severity."""
	fc = fire.perimeter(value, outline['burned_min'], regions, scale, crs, outline['min_ha'],
	                    **({'keep': outline['keep']} if outline.get('keep') is not None else {}))
	rows = fire.perimeter_rows(fc.getInfo()['features'])
	same = {k: outline[k] for k in ('index', 'burned_min', 'min_ha', 'sensor', 'before', 'after')}
	areas.save_polygons([dict(r, **same) for r in rows], outline['path'], 'perimeter', fire.PERIMETER_TYPES)
	keep = outline.get('keep')
	return {'perimeter': outline['path'], 'perimeter_ha': {r['region']: r['ha'] for r in rows},
	        'perimeter_patches': {r['region']: r['patches'] for r in rows}, 'burned_min': outline['burned_min'],
	        'min_ha': outline['min_ha'],
	        **({'perimeter_kept': 'the largest burned patch' if keep == 'largest' else
	            f'the burned patch nearest to the point {keep[0]:g}, {keep[1]:g} (lon, lat)'} if keep else {})}


def _offset(dnbr, offset_regions, scale, crs, images):
	"""The dNBR (ee.Image DNBR) without the offset of OFFSET_REGIONS (an ee.FeatureCollection, or None: no offset), and
	that offset: the median of the dNBR of their pixels, of SCALE metres in CRS (see burn_severity), from IMAGES(regions),
	the NBR before (band reference) and after (band other) over them, as those of the fire (the same data, periods,
	pixel filters and conditions): outside the region of the fire too. ValueError if they have no pixel with a dNBR."""
	if offset_regions is None:
		return dnbr, None
	img = images(offset_regions)
	around = img.select('reference').subtract(img.select('other')).rename('dnbr')
	median = around.reduceRegion(ee.Reducer.median(), offset_regions.geometry(), scale, crs, maxPixels=1e13,
	                           tileScale=4).get('dnbr').getInfo()
	if median is None:
		raise ValueError('offset_region has no pixel with a dNBR (both periods with valid images): give an unburned area '
		                 'with vegetation near the fire, inside the data')
	return dnbr.subtract(median).rename('dnbr'), float(median)


def _offset_kw(offset_regions):
	"""The offset regions as a keyword of _rbr and _rdnbr, only when there are some ({} without them)."""
	return {} if offset_regions is None else {'offset_regions': offset_regions}


def _offset_answer(offset):
	"""The offset of the dNBR in an answer of burn_severity: {'offset': its value}, or {} without one."""
	return {} if offset is None else {'offset': offset}


# Publication -------------------------------------------------------------------------------------------------------

def publish_report(report, site=None, base=None, log=None):
	"""Publish the results of an analysis as a report of the static viewer of results of MonitorEO, in the folder SITE
	(default: MONITOREO_SITE or ~/MonitorEO/visor), for the administrators of the viewer (see monitoreo.publish).
	REPORT is a dictionary (title, summary, question, answer, method, region, authors, results: the calls and results
	of the other functions or the files they wrote, downloads, tags: labels that the catalogue filters by, basemap:
	'osm', 'pnoa' or 'none', lang: its language, 'en' (the default) or 'es', ...) with its paths relative to BASE, or a
	YAML file with one or several reports (the two languages of a report: two reports with the same id). The GeoTIFFs
	are converted to COG and the CSVs copied; the report gets its
	report.json and SITE the viewer and the catalogue catalog.json. LOG: the log of the calls of the MCP server, where
	the call of each file is looked up (default: that of MONITOREO_OUTPUT).
	Returns {'site', 'catalog', 'reports': [{'id', 'lang', 'title', 'folder', 'page' (relative to SITE)}]}."""
	from . import publish
	if isinstance(report, (str, os.PathLike)):
		specs = publish.read_specs(report)
	else:
		specs = [(report, base)]
	site = publish.site_folder(site)
	out = []
	for spec, folder in specs:
		r = publish.publish(spec, site, folder, log)
		out.append({'id': r['id'], 'lang': r['lang'], 'title': r['title'], 'folder': os.path.join(site, 'reports', r['id']),
		            'page': f"report.html?id={r['id']}&lang={r['lang']}"})
	return {'site': site, 'catalog': os.path.join(site, 'catalog.json'), 'reports': out}


def remove_report(report_id, site=None, lang=None):
	"""Remove a report from the viewer of results in the folder SITE and from its catalogue: all its languages, or only
	LANG ('en' or 'es'), with the files that its other language does not use."""
	from . import publish
	publish.remove(report_id, site, lang)
	return {'site': publish.site_folder(site), 'removed': report_id, 'lang': lang}


def tag_report(report_id, tags, site=None):
	"""Give a report of the viewer of results in the folder SITE the TAGS (a text or a list; none removes them), in the
	report.json of each of its languages and in the catalogue, without publishing it again (it keeps them if published
	again without tags)."""
	from . import publish
	return {'site': publish.site_folder(site), 'id': report_id, 'tags': publish.set_tags(report_id, tags, site)}


def check_site(site=None):
	"""Problems of the catalogue and the reports of the viewer of results in the folder SITE ([] if it is right)."""
	from . import publish
	return publish.check_site(site)


def task_status(operation):
	"""State of an export task: {'state': PENDING|RUNNING|SUCCEEDED|FAILED|CANCELLED|UNKNOWN, 'progress', 'error'}."""
	state, progress, error = drive.status(operation)
	return {'operation': operation, 'state': state, 'progress': progress, 'error': error}


def local_drive_folders():
	"""Folders 'My Drive' of Google Drive for desktop on this computer (to open the exported files)."""
	return drive.local_drives()


def find_exported(folder, name):
	"""Files exported as NAME (NAME.tif or its pieces, or NAME.csv) in the local FOLDER of Google Drive and its
	namesakes 'FOLDER (1)', ..."""
	stem = os.path.splitext(name)[0]
	files = drive.find(folder, stem)
	for d in drive.folders(folder):
		p = os.path.join(d, stem + '.csv')
		if os.path.exists(p):
			files.append(p)
	return files


# The data of Earth Engine by their ID in the help of every function that takes them (**source), as the MCP server,
# the command line and R say it in theirs: help(time_series) tells them without reading make_spec
SOURCE_DOC = """

	Instead of VARIABLE and SENSOR, any data of Earth Engine by its ID (see describe_asset and community_datasets):
	COLLECTION (images with dates) or IMAGE (a fixed image, or the mosaic of a collection of tiles: maps and their
	statistics, without dates), with BAND (one, or several with BAND_REDUCER 'sum' or 'mean': each band times
	BAND_SCALE plus BAND_OFFSET, then combined on each pixel; e.g. 12 monthly bands in mm summed into the annual total,
	in mm) and, optionally, BAND_SCALE and BAND_OFFSET (of its stored values), UNIT (of the values after them, in
	UDUNITS: 'mm', 'degC', '1' if dimensionless; that of every band, so of their sum or mean) and, for an image of one
	band, TERRAIN ('slope' or 'aspect' of the band of an image, in degrees: its unit is then degree). Also WHERE and
	EXCLUDE_LANDCOVER (the pixels of the region to keep): see make_spec."""


def _with_source_doc(names):
	"""Add SOURCE_DOC to the help of the functions NAMES of this module that take **source (inspect.signature reads
	that of the function itself, behind _cited)."""
	for name, fn in names.items():
		if inspect.isfunction(fn) and not name.startswith('_') and fn.__module__ == __name__ and fn.__doc__ and \
				any(p.kind is inspect.Parameter.VAR_KEYWORD and p.name == 'source'
				    for p in inspect.signature(fn).parameters.values()):
			fn.__doc__ = fn.__doc__.rstrip() + SOURCE_DOC


_with_source_doc(dict(globals()))
