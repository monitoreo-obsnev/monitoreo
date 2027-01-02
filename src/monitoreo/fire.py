"""Burn severity of a fire from the NBR (Normalized Burn Ratio, catalog entries 101 Landsat and 102 Sentinel-2):
dNBR = NBR before - NBR after the fire, classified with the scale of the USGS (Key & Benson 2006, Landscape
Assessment, FIREMON; https://www.fs.usda.gov/rm/pubs_series/rmrs/gtr/rmrs_gtr164/rmrs_gtr164_13_land_assess.pdf).
Or the RBR (Relativized Burn Ratio, Parks et al. 2014; catalog entries 103 Sentinel-2 and 104 Landsat, as computed by
Silva-Cardoza et al. 2022, https://doi.org/10.3390/rs14133122): dNBR / (NBR before + 1.001), a continuous index.
Or the RdNBR (relative dNBR, Miller & Thode 2007, https://doi.org/10.1016/j.rse.2006.12.006; catalog entries 144
Sentinel-2, 145 Landsat, 146 MODIS Terra and 147 MODIS Aqua): dNBR / sqrt(|NBR before|), with |NBR before| at least
0.001 (Howe et al. 2022), classified with the thresholds of the article (its Table 4).
The NBR of Sentinel-2 of the three is that of B8A (narrow NIR, 865 nm, 20 m) and B12 (catalog.NBR_S2_NOTE: until
v0.3.127 the dNBR and the RdNBR used B8).

The NBR before and after are the METRIC (the median by default) of the images of a period before and of a period
after the fire, with the pixel filters of MonitorEO (clouds, shadows, water, snow); the water is the permanent water
of the JRC Global Surface Water (Pekel et al. 2016), not the water flagged in each image, which mistakes burned surfaces
for water (see burn_quality).

References (monitoreo.references gives them, with those of the data, with each result):
    García, M. J. L., & Caselles, V. (1991). Mapping burns and natural reforestation using Thematic Mapper data.
      Geocarto International, 6(1), 31–37. https://doi.org/10.1080/10106049109354290
    Howe, A. A., Parks, S. A., Harvey, B. J., Saberi, S. J., Lutz, J. A., & Yocom, L. L. (2022). Comparing
      Sentinel-2 and Landsat 8 for burn severity mapping in Western North America. Remote Sensing, 14(20), 5249.
      https://doi.org/10.3390/rs14205249
    Key, C. H., & Benson, N. C. (2006). Landscape assessment (LA): Sampling and analysis methods. In D. C. Lutes, R.
      E. Keane, J. F. Caratti, C. H. Key, N. C. Benson, S. Sutherland, & L. J. Gangi (Eds.), FIREMON: Fire effects
      monitoring and inventory system (Gen. Tech. Rep. RMRS-GTR-164-CD, pp. LA-1–LA-55). USDA Forest Service, Rocky
      Mountain Research Station.
      https://www.fs.usda.gov/rm/pubs_series/rmrs/gtr/rmrs_gtr164/rmrs_gtr164_13_land_assess.pdf
    Miller, J. D., & Thode, A. E. (2007). Quantifying burn severity in a heterogeneous landscape with a relative
      version of the delta Normalized Burn Ratio (dNBR). Remote Sensing of Environment, 109(1), 66–80.
      https://doi.org/10.1016/j.rse.2006.12.006
    Parks, S. A., Dillon, G. K., & Miller, C. (2014). A new metric for quantifying burn severity: The Relativized
      Burn Ratio. Remote Sensing, 6(3), 1827–1844. https://doi.org/10.3390/rs6031827
    Pekel, J.-F., Cottam, A., Gorelick, N., & Belward, A. S. (2016). High-resolution mapping of global surface water
      and its long-term changes. Nature, 540(7633), 418–422. https://doi.org/10.1038/nature20584
    Silva-Cardoza, A. I., Vega-Nieva, D. J., Briseño-Reyes, J., Briones-Herrera, C. I., López-Serrano, P. M.,
      Corral-Rivas, J. J., Parks, S. A., & Holsinger, L. M. (2022). Evaluating a new relative phenological
      correction and the effect of Sentinel-based Earth Engine compositing approaches to map fire severity and
      burned area. Remote Sensing, 14(13), 3122. https://doi.org/10.3390/rs14133122
    Veraverbeke, S., Lhermitte, S., Verstraeten, W. W., & Goossens, R. (2010). The temporal dimension of differenced
      Normalized Burn Ratio (dNBR) fire/burn severity studies: The case of the large 2007 Peloponnese wildfires in
      Greece. Remote Sensing of Environment, 114(11), 2548–2563. https://doi.org/10.1016/j.rse.2010.05.029
"""

import json

import ee

from . import sensors


def burn_quality(quality=None):
	"""QUALITY for the images of a burn index: with the water filter on (its default, True or 'auto'), the permanent
	water of the JRC Global Surface Water (sensors.PERMANENT_WATER) instead of the water flagged by the QA band of each
	image, which mistakes burned surfaces for water and so removed burned pixels; False keeps it off."""
	q = dict(quality or {})
	water = q.get('water', sensors.QUALITY['water'])
	if water is True or str(water).lower() in ('true', 'auto'):
		q['water'] = 'permanent'
	return q

# (class, lowest dNBR of the class, name, as in gee/core.js): a class goes from its lowest dNBR to that of the next one
SEVERITY = [
	(-2, None, 'Enhanced regrowth, high'),  # dNBR < -0.25
	(-1, -0.25, 'Enhanced regrowth, low'),
	(0, -0.1, 'Unburned'),
	(1, 0.1, 'Low severity'),
	(2, 0.27, 'Moderate-low severity'),
	(3, 0.44, 'Moderate-high severity'),
	(4, 0.66, 'High severity'),
]
BURNED = 0.1  # dNBR from which a pixel is burned (class 1 and above)
# colours of the classes of UN-SPIDER (Recommended Practice: Burn Severity Mapping in Google Earth Engine,
# https://un-spider.org/advisory-support/recommended-practices/recommended-practice-burn-severity/burn-severity-earth-engine),
# also in gee/core.js
COLOURS = {-2: '7a8737', -1: 'acbe4d', 0: '0ae042', 1: 'fff70b', 2: 'ffaf38', 3: 'ff641b', 4: 'a41fd6'}
# range of the colours of the maps of the RBR (the diverging ramp of the trends, reversed: burned in red), as in the
# Earth Engine app
RBR_RANGE = (-0.5, 0.5)

# The classes of the RdNBR of Miller & Thode 2007 (their Table 4, as in gee/core.js): the RdNBR predicted by their
# regression on the composite burn index (CBI) of 741 plots of 14 fires at the limits of the CBI classes of their
# Table 2 (unchanged 0-0.1, low 0.1-1.24, moderate 1.25-2.24, high 2.25-3), here without their factor 1000: unchanged
# < 69, low 69-315, moderate 316-640, high >= 641 there. 'Unchanged', not 'unburned': one year after the fire the area
# was indistinguishable from before it, which does not always mean that it did not burn (their Table 2).
RDNBR_SEVERITY = [
	(0, None, 'Unchanged'),  # RdNBR < 0.069
	(1, 0.069, 'Low severity'),
	(2, 0.316, 'Moderate severity'),
	(3, 0.641, 'High severity'),
]
RDNBR_BURNED = 0.069  # RdNBR from which a pixel changed (class 1, low, and above)
# The article draws its classes in grey; these are the colours of UN-SPIDER of the classes of the dNBR of the same
# name (unburned, low, moderate-high, high), so that both maps read alike
RDNBR_COLOURS = {0: '0ae042', 1: 'fff70b', 2: 'ff641b', 3: 'a41fd6'}
# range of the colours of the maps of the continuous RdNBR (the reversed diverging ramp, like the RBR): that of the
# figures of Miller & Thode 2007 is -500 to 1200 (x 1000)
RDNBR_RANGE = (-1.2, 1.2)

# The statistics of the RBR and the RdNBR over each region (stats_reducer; burnStatsReducer in gee/core.js): Earth
# Engine computes a percentile, and a median, from a histogram whose buckets, of a width that is a power of 2, span the
# values with at most so many buckets. With its default, a few outliers widened the buckets: the RdNBR -16 and 4 of
# the unburned surroundings of the fire of Sierra Bermeja (Sentinel-2, 2021 to 2022) made them 0.125 wide, and gave
# the same percentile 10 and median (-0.049; -0.120 and -0.037 in the pixels of its GeoTIFF). With 2 ** 16 buckets they
# are 0.0005 wide there (the percentiles within 0.0002 of those of the pixels), and at most 0.002 over the widest range
# of the RdNBR (-63 to 63, with |NBR before| at least 0.001).
PERCENTILE_BUCKETS = 2 ** 16

# The burn indices with classes: their classes, colours, the value from which a pixel is burned (or changed) and the
# name of the columns of the limits of their classes (dnbr_min and dnbr_max, rdnbr_min and rdnbr_max)
CLASSES = {
	'dNBR': {'classes': SEVERITY, 'colours': COLOURS, 'burned': BURNED, 'key': 'dnbr',
	         'scale': 'USGS, Key & Benson 2006'},
	'RdNBR': {'classes': RDNBR_SEVERITY, 'colours': RDNBR_COLOURS, 'burned': RDNBR_BURNED, 'key': 'rdnbr',
	          'scale': 'Miller & Thode 2007 (Table 4)'},
}


def _classes(index):
	"""The classes of INDEX ('dNBR' or 'RdNBR', any case)."""
	key = {k.lower(): k for k in CLASSES}.get(str(index or 'dNBR').lower())
	if key is None:
		raise ValueError(f"the burn index {index} has no classes: use {' or '.join(CLASSES)}")
	return CLASSES[key]


def limits(cls, index='dNBR'):
	"""(lowest, highest) value of INDEX of a class (None at the ends)."""
	classes = _classes(index)['classes']
	i = [c for c, _, _ in classes].index(cls)
	return classes[i][1], classes[i + 1][1] if i + 1 < len(classes) else None


def legend(index='dNBR'):
	"""The classes of INDEX ('dNBR', the default, or 'RdNBR') with their colours, for the legends of the maps (those of
	the assistant, its reports, the QGIS plugin and the viewer): [{'value', 'label', 'color' ('#rrggbb'), '<key>_min',
	'<key>_max'}] (key: dnbr or rdnbr), from the lowest class to high severity."""
	c = _classes(index)
	key = c['key']
	return [{'value': v, 'label': label, 'color': '#' + c['colours'][v], f'{key}_min': limits(v, index)[0],
	         f'{key}_max': limits(v, index)[1]} for v, _, label in c['classes']]


def class_label(c):
	"""The label of a class (one of legend()) in a legend, with the values of its index: «Low severity (dNBR 0.1 to
	0.27)», «High severity (RdNBR ≥ 0.641)»; a class without them (of a categorical layer, see
	monitoreo.categorical.legend), its label as it is."""
	num = lambda v: '0' if v == 0 else f'{v:.4g}'  # noqa: E731
	if not any(k in c for k in ('dnbr_min', 'dnbr_max', 'rdnbr_min', 'rdnbr_max')):
		return c['label']
	key = 'rdnbr' if 'rdnbr_min' in c or 'rdnbr_max' in c else 'dnbr'
	low, high = c.get(f'{key}_min'), c.get(f'{key}_max')
	values = f'< {num(high)}' if low is None else f'≥ {num(low)}' if high is None else f'{num(low)} to {num(high)}'
	return f"{c['label']} ({'RdNBR' if key == 'rdnbr' else 'dNBR'} {values})"


def index_of(bands):
	"""The burn index of a GeoTIFF of burn_severity with the bands BANDS: 'RdNBR' (band rdnbr), 'RBR' (band rbr),
	'dNBR' (band severity without rdnbr) or None."""
	bands = list(bands or [])
	if 'rdnbr' in bands:
		return 'RdNBR'
	if 'rbr' in bands:
		return 'RBR'
	return 'dNBR' if 'severity' in bands else None


def map_style(bands):
	"""How the GeoTIFF of a burn severity with the bands BANDS is drawn, the same in every tool (the assistant and its
	reports, the QGIS plugin; the Earth Engine app and the viewer have these colours too): {'band' (its number),
	'classes' (legend() of its index, see index_of)} for the dNBR and the RdNBR, their band severity with the colours
	of their classes (those of the USGS, those of Miller & Thode 2007); {'band', 'min', 'max', 'palette'} for the RBR,
	its band rbr with the diverging ramp of the trends reversed (burned in red) from RBR_RANGE (and for an RdNBR
	without its band severity, its band rdnbr from RDNBR_RANGE); None without those bands."""
	bands = list(bands or [])
	index = index_of(bands)
	if index in CLASSES and 'severity' in bands:
		return {'band': bands.index('severity') + 1, 'classes': legend(index)}
	if index in ('RBR', 'RdNBR'):
		from .trends import DIVERGING
		band, (lo, hi) = ('rbr', RBR_RANGE) if index == 'RBR' else ('rdnbr', RDNBR_RANGE)
		return {'band': bands.index(band) + 1, 'min': lo, 'max': hi, 'palette': list(reversed(DIVERGING))}
	return None


def classify(value, index='dNBR'):
	"""ee.Image of the class of each pixel of the ee.Image VALUE of INDEX ('dNBR', the default, classes -2 to 4; or
	'RdNBR', classes 0 to 3), masked as it."""
	classes = _classes(index)['classes']
	cls = ee.Image.constant(classes[0][0])
	for _, low, _ in classes[1:]:
		cls = cls.add(value.gte(low))
	return cls.updateMask(value.mask()).toInt8().rename('severity')


def rbr(dnbr, nbr_before):
	"""ee.Image of the Relativized Burn Ratio (Parks et al. 2014), RBR = dNBR / (NBR before + 1.001), from the
	ee.Images DNBR and NBR_BEFORE, on the scale of the dNBR (without the factor 1000 of the articles)."""
	from .catalog import RBR_OFFSET
	return dnbr.divide(nbr_before.add(RBR_OFFSET)).rename('rbr')


def rdnbr(dnbr, nbr_before):
	"""ee.Image of the relative dNBR (Miller & Thode 2007), RdNBR = dNBR / sqrt(|NBR before|), with |NBR before| at
	least 0.001 (catalog.RDNBR_MIN_NBR, Howe et al. 2022), from the ee.Images DNBR and NBR_BEFORE, on the scale of the
	dNBR (the article multiplies the NBR by 1000: an RdNBR of 0.641 here is 641 there)."""
	from .catalog import RDNBR_MIN_NBR
	return dnbr.divide(nbr_before.abs().max(RDNBR_MIN_NBR).sqrt()).rename('rdnbr')


def stats_reducer():
	"""ee.Reducer of the statistics of the RBR or the RdNBR over a region: its mean, median ('median'), standard
	deviation ('stdDev', from which and the mean services computes the coefficient of variation), percentiles 10 and 90
	('p10', 'p90'), minimum and maximum, the percentiles from a histogram of PERCENTILE_BUCKETS buckets, so that a few
	outliers do not make them coarse."""
	percentiles = ee.Reducer.percentile([10, 50, 90], ['p10', 'median', 'p90'], PERCENTILE_BUCKETS)
	return ee.Reducer.mean().combine(percentiles, '', True).combine(ee.Reducer.stdDev(), '', True) \
		.combine(ee.Reducer.minMax(), '', True)


# The perimeter of the burned area (perimeter; burnPerimeter in gee/core.js): the polygons of the burned pixels, those
# whose index is at least the value from which a pixel is burned (that of its classes, CLASSES, or the one the user
# gives: always with the RBR, which has no classes), joined when they touch, even by a corner. The patches of less than
# PERIMETER_MIN_HA are left out (isolated pixels of harvests, clouds left), and the unburned islands of less than it
# inside a patch are filled; the bigger islands stay as holes. The same minimum for both, as a minimum mapping unit.
PERIMETER_MIN_HA = 1.0
# the fields of the vector file of the perimeter and their types (described in readme.FIELDS)
PERIMETER_TYPES = {'region': str, 'ha': float, 'patches': int, 'index': str, 'burned_min': float, 'min_ha': float,
                   'sensor': str, 'before': str, 'after': str}
PERIMETER_FIELDS = list(PERIMETER_TYPES)


def burned_min(index, value=None):
	"""The value of the burn INDEX ('dNBR', 'RBR' or 'RdNBR') from which a pixel is in the perimeter of the burned
	area: VALUE if given, else that of its classes (dNBR 0.1, RdNBR 0.069); the RBR, without classes, needs VALUE."""
	if value is not None:
		return float(value)
	if index not in CLASSES:
		raise ValueError(f'the {index} has no classes: give burned_min, the {index} from which a pixel is burned, for '
		                 'the perimeter of the burned area')
	return CLASSES[index]['burned']


def _rings(polygon, pixels, crs, min_m2):
	"""The coordinates of POLYGON (a list of rings in the ee.Projection PIXELS) without its holes of less than MIN_M2
	square metres (in CRS)."""
	rings = ee.List(polygon)

	def hole(ring):
		area = ee.Geometry.Polygon(ee.List([ring]), pixels, False).area(1, crs)
		return ee.Algorithms.If(area.gte(min_m2), ring, None)
	return ee.List([rings.get(0)]).cat(rings.slice(1).map(hole, True))


def check_keep(seed=None, largest=False):
	"""Which burned patches the perimeter keeps (see perimeter): None (all of them), 'largest' or the point SEED
	[lon, lat]. ValueError, before Earth Engine, with both or with a SEED that is not a point in degrees."""
	if seed is not None and seed != [] and largest:
		raise ValueError('seed or largest: the patch nearest to a point, or the largest one, not both')
	if largest:
		return 'largest'
	if seed is None or seed == []:
		return None
	try:
		lon, lat = (float(v) for v in seed)
	except (TypeError, ValueError):
		raise ValueError(f'seed: a point [lon, lat] in degrees inside or near the fire, e.g. [-3.42, 37.01], not '
		                 f'{seed!r}') from None
	if not (-180 <= lon <= 180 and -90 <= lat <= 90):
		raise ValueError(f'seed: [lon, lat] in degrees (longitude -180 to 180, latitude -90 to 90), not {seed!r}')
	return [lon, lat]


def perimeter(value, burned_min, regions, scale, crs, min_ha=PERIMETER_MIN_HA, keep=None):
	"""ee.FeatureCollection of the perimeter of the burned area of each feature of REGIONS (see PERIMETER_MIN_HA): a
	feature with a MultiPolygon (EPSG:4326) of the connected pixels (eight neighbours) of SCALE metres in CRS of the
	ee.Image VALUE (a burn index) at least BURNED_MIN, without the patches of less than MIN_HA hectares and with the
	unburned islands of less than MIN_HA filled, and the properties name (that of the feature), ha (its area, in
	hectares) and patches (its polygons). KEEP (check_keep): only the largest patch ('largest'), or that nearest to the
	point [lon, lat] (the one that contains it, if any): the fire alone in a large region."""
	burned = value.gte(burned_min).selfMask().rename('burned')
	min_m2 = float(min_ha) * 1e4
	min_pixels = min_m2 / float(scale) ** 2
	# the polygons of reduceToVectors in the projection of the pixels (geometryInNativeProjection): CRS in units of
	# SCALE metres, so that their edges are those of the pixels until the end
	pixels = ee.Projection(crs).atScale(scale)

	def polygons(f):  # the coordinates of the polygons of a patch, without its small islands (with 0 ha, every one)
		g = f.geometry()
		coords = ee.List(ee.Algorithms.If(ee.String(g.type()).equals('Polygon'), ee.List([g.coordinates()]),
		                                  g.coordinates()))
		return coords.map(lambda p: _rings(p, pixels, crs, min_m2)) if min_m2 > 0 else coords

	def one(region):
		geom = region.geometry()
		patches = burned.clip(geom).reduceToVectors(geometry=geom, scale=scale, crs=crs, geometryType='polygon',
		                                            eightConnected=True, maxPixels=1e13, tileScale=4,
		                                            geometryInNativeProjection=True)
		kept = patches.filter(ee.Filter.gte('count', min_pixels))
		if keep == 'largest':
			kept = kept.sort('count', False).limit(1)
		elif keep is not None:  # the patch nearest to the point (0 m: the one that contains it)
			point = ee.Geometry.Point(keep)
			kept = kept.map(lambda f: f.set('distance', f.geometry().distance(point, scale))).sort('distance').limit(1)
		coords = ee.List(kept.iterate(lambda f, acc: ee.List(acc).cat(polygons(f)), ee.List([])))
		shape = ee.Geometry.MultiPolygon(coords, pixels, False)
		return ee.Feature(shape.transform('EPSG:4326', float(scale) / 10),
		                  {'name': region.get('name'), 'ha': shape.area(1, crs).divide(1e4), 'patches': coords.size()})
	return regions.map(one)


def valid_polygons(geometry):
	"""GEOMETRY (GeoJSON) of the perimeter, valid: the polygons of reduceToVectors with eight neighbours touch
	themselves, or each other, by a corner (a self-intersection for GEOS, GDAL and QGIS), so it is repaired with
	MakeValid of GDAL (Buffer(0) if GDAL has no MakeValid) and only its polygons are kept, as a MultiPolygon: the pixel
	joined by a corner becomes a polygon of its own, without losing any area. Without GDAL, or with no polygon,
	GEOMETRY as it came."""
	if not geometry or not geometry.get('coordinates'):
		return geometry
	try:
		from . import areas
		ogr = areas._ogr()
	except ImportError:
		return geometry
	try:  # OGR with exceptions (areas._ogr): an error of GDAL (e.g. built without GEOS) keeps GEOMETRY as it came
		g = ogr.CreateGeometryFromJson(json.dumps(geometry))
		if g is None or g.IsValid():
			return geometry
		try:
			fixed = g.MakeValid()
		except (AttributeError, RuntimeError):  # GDAL without MakeValid (before 3.0) or without its GEOS
			fixed = g.Buffer(0)
		if fixed is None or fixed.IsEmpty():
			return geometry
		fixed = areas._polygons(fixed, ogr)
		return json.loads(fixed.ExportToJson()) if fixed is not None and fixed.IsValid() else geometry
	except RuntimeError:
		return geometry


def perimeter_rows(features):
	"""[{region, ha, patches, geometry (GeoJSON, valid: valid_polygons)}] of the features of perimeter (getInfo)."""
	return [{'region': str(f['properties'].get('name')), 'ha': f['properties'].get('ha') or 0.0,
	         'patches': int(f['properties'].get('patches') or 0), 'geometry': valid_polygons(f.get('geometry'))}
	        for f in features]


NO_DATA_WARNED = 0.05  # the share of a region without data from which the burn severity warns (no_data_warning)


def no_data(groups):
	"""(GROUPS, an Earth Engine grouped sum of hectares, without the class of the pixels without data, classes.NO_DATA;
	{no_data_ha, no_data_percent}: the hectares of those and their percentage of the region, None without area)."""
	from . import classes
	ha = {int(g['class']): g['sum'] for g in groups or []}
	none = ha.get(classes.NO_DATA, 0.0)
	return [g for g in groups or [] if int(g['class']) != classes.NO_DATA], no_data_share(none, sum(ha.values()))


def no_data_share(none, total):
	"""{no_data_ha: NONE, no_data_percent: its percentage of TOTAL hectares (None without area)}."""
	return {'no_data_ha': none, 'no_data_percent': 100 * none / total if total else None}


def no_data_of(result):
	"""{region: (hectares without data, their percentage of the region, the hectares of the region)} of the answer RESULT of
	burn_severity, from the rows of its table; {} in an answer without them (of a version before them)."""
	rows = result.get('classes') or result.get('stats') or []
	have, out = {}, {}
	for r in rows:
		key = str(r.get('region'))
		have[key] = have.get(key, 0.0) + (r.get('ha') or 0.0)
	for r in rows:
		key, ha, percent = str(r.get('region')), r.get('no_data_ha'), r.get('no_data_percent')
		if ha is not None and percent is not None:
			out[key] = (ha, percent, have[key] + ha)
	return out


def no_data_lines(result):
	"""[(region, text)] of the area without data of the answer RESULT of burn_severity: «842.1 ha of 2,305.7 ha (37%)», «0 ha»."""
	from . import coverage
	return [(region, f'{ha:,.1f} ha of {total:,.1f} ha ({coverage.no_data_percent(percent)})' if ha else '0 ha')
	        for region, (ha, percent, total) in no_data_of(result).items()]


def no_data_warning(result, filters=(), stripes=False):
	"""The text of the warning of the regions of the answer RESULT of burn_severity without data in NO_DATA_WARNED of them or more, or
	None. FILTERS: the names of its pixel filters; STRIPES: whether it has images of Landsat 7 after May 2003."""
	from . import coverage
	low = [(r, ha, pct, total) for r, (ha, pct, total) in no_data_of(result).items() if pct >= 100 * NO_DATA_WARNED]
	if not low:
		return None
	names = '; '.join(f'{r} ({coverage.no_data_percent(pct)}, {ha:,.0f} of its {total:,.0f} ha)' for r, ha, pct, total in low[:5]) + (
		f'; and {len(low) - 5} more' if len(low) > 5 else '')
	why = [f"the pixel filter{'s' if len(filters) > 1 else ''} ({', '.join(filters)}) removed every image there"] if filters else []
	why += ['the images of Landsat 7 have stripes without data'] if stripes else []
	why += ['there is no image']
	what = ('The hectares of each class, the burned area and its perimeter' if result.get('perimeter') else
	        'The hectares of each class and the burned area') if result.get('classes') else 'The statistics'
	return (f"The burn severity has no data in a part of: {names}, in one of the two periods or in both: {', or '.join(why)}. {what} "
	        'are those of the rest, not of the whole region: more may have burnt there. '
	        + ('Where it has no data at all, 0 ha does not mean that nothing burnt. ' if any(x[2] >= 99.95 for x in low) else '')
	        + 'Longer periods, another sensor or fewer pixel filters may give more data.')


def table(groups, region, index='dNBR'):
	"""Rows [{region, class, label, <key>_min, <key>_max, ha, no_data_ha, no_data_percent}] (key: dnbr for the dNBR, rdnbr for
	the RdNBR) of every class of INDEX, from the GROUPS of an Earth Engine grouped sum of hectares ([{'class', 'sum'}]), with the
	hectares without data of the region and their percentage in each row (see no_data)."""
	c = _classes(index)
	key = c['key']
	groups, none = no_data(groups)
	ha = {int(g['class']): g['sum'] for g in groups}
	rows = []
	for cls, _, label in c['classes']:
		low, high = limits(cls, index)
		rows.append({'region': region, 'class': cls, 'label': label, f'{key}_min': low, f'{key}_max': high,
		             'ha': ha.get(cls, 0.0), **none})
	return rows
