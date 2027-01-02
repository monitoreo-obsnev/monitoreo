"""Regions of interest: GeoJSON, vector files, protected areas (WDPA, also its Ramsar sites), ecoregions and biomes
(RESOLVE Ecoregions 2017), administrative units (countries, their first and second levels: FAO GAUL 2025), islands
(Global Islands, Sayre et al. 2019), oceans and seas (the sea areas of the IHO, of Marine Regions: monitoreo.seas),
boxes and points, official perimeters (Copernicus EMS, EFFIS, WFS, files on the web: monitoreo.perimeters), as Earth Engine feature collections with a 'name' property per feature. Any region takes "within",
another region: only the part of each feature inside it is kept, e.g. the
Mediterranean biome in Spain, {'biome_id': 12, 'within': {'country': 'ESP'}}.

The CRS of the statistics and grids is chosen for each region (auto_crs): the UTM zone of its centre or, for the regions
too wide for one (whole biomes, which span continents), an equal-area CRS of the whole world in metres (GLOBAL_CRS).
The large areas (more than LARGE_AREA_KM2: countries, biomes, most seas) are computed by default on pixels of 1 to 10
km (default_scale).

GDAL (osgeo) is only needed to read vector files and to reproject local geometries; it is imported when used, so
the rest works without it.

References (monitoreo.references gives them, with those of the data, with each result):
    UNEP-WCMC & IUCN (year). Protected Planet: The World Database on Protected Areas (WDPA) [On-line], month and
      year of the version used. Cambridge, UK: UNEP-WCMC and IUCN. https://www.protectedplanet.net
    Dinerstein, E., Olson, D., Joshi, A., Vynne, C., Burgess, N. D., Wikramanayake, E., Hahn, N., Palminteri, S.,
      Hedao, P., Noss, R., Hansen, M., Locke, H., Ellis, E. C., Jones, B., Barber, C. V., Hayes, R., Kormos, C.,
      Martin, V., Crist, E., et al. (2017). An ecoregion-based approach to protecting half the terrestrial realm.
      BioScience, 67(6), 534–545. https://doi.org/10.1093/biosci/bix014
    FAO (2025). Global Administrative Unit Layers (GAUL) [Data set]. Food and Agriculture Organization of the United
      Nations. Licence: CC BY 4.0. https://data.apps.fao.org
    Sayre, R., Noble, S., Hamann, S., Smith, R., Wright, D., Breyer, S., Butler, K., Van Graafeiland, K., Frye, C.,
      Karagulle, D., Hopkins, D., Stephens, D., Kelly, K., Basher, Z., Burton, D., Cress, J., Atkins, K., Van Sistine,
      D. P., Friesen, B., et al. (2019). A new 30 meter resolution global shoreline vector and associated global
      islands database for the development of standardized ecological coastal units. Journal of Operational
      Oceanography, 12(sup2), S47–S56. https://doi.org/10.1080/1755876X.2018.1529714
    Flanders Marine Institute (2024). The intersect of the Exclusive Economic Zones and IHO sea areas, version 5.
      Available online at https://www.marineregions.org/. https://doi.org/10.14284/699
"""

import json
import math
import os
import re
import warnings

import ee

from . import catalog, countries, placenames

ECOREGIONS = 'RESOLVE/ECOREGIONS/2017'
ECO_FIELDS = ['ECO_ID', 'ECO_NAME', 'BIOME_NAME', 'REALM']
WDPA = 'WCMC/WDPA/current/polygons'
# Fields of WDPA since 2025: the WDPA ID is SITE_ID (WDPAID before) and NAME_ENG the English name (ORIG_NAME before)
WDPA_FIELDS = ['SITE_ID', 'NAME', 'NAME_ENG', 'DESIG', 'DESIG_ENG', 'DESIG_TYPE', 'IUCN_CAT', 'ISO3', 'REP_AREA',
               'STATUS_YR']
STRICT_IUCN = ['Ia', 'Ib', 'II']  # strict nature reserves, wilderness areas and national parks: first in a search
# An outline of WDPA drawn with few vertices for its size: the mean distance between them (its perimeter / its vertices) is
# more than COARSE_SIDE times the side of a square of its area. Detailed outlines of 20 wetlands of Spain, France, Italy
# and Portugal, simplified until they pass it, had some 10 % of their area misplaced or more (2027-01-01); the Ramsar site of the Mar
# Menor (13 vertices, 154 km²) is at 0.34, its Special Area of Conservation (4,650 vertices) at 0.001. An area whose limits are
# really straight lines passes it too and is right, so the tools say «maybe»
COARSE_SIDE = 0.15
OUTLINE_MAX_ERROR = 100  # metres: tolerance of the perimeters and areas measured for it
DESIG_FIXES = {'Nacional Park': 'National Park'}  # misspellings of DESIG_ENG in WDPA (checked 2026-12-21)
RAMSAR = 'Ramsar Site'  # in DESIG_ENG of WDPA: «Wetland of International Importance (Ramsar Site)»
# FAO GAUL 2025: the first (states, regions, provinces...) and second (districts, provinces, municipalities...) levels
# of every country; it has no level 0, so a country is the union of its first level (simplified to 500 m: its border
# is not needed at 30 m to compute over a whole country)
GAUL = {1: 'FAO/GAUL/2025/level1', 2: 'FAO/GAUL/2025/level2'}
GAUL_COUNTRIES = 'FAO/GAUL_SIMPLIFIED_500m/2025/level1'
GAUL_FIELDS = {1: ['GAUL0_NAME', 'GAUL1_CODE', 'GAUL1_NAME', 'ISO3_CODE', 'DISP_EN'],
               2: ['GAUL0_NAME', 'GAUL1_NAME', 'GAUL2_CODE', 'GAUL2_NAME', 'ISO3_CODE', 'DISP_EN']}
ISLANDS = 'projects/sat-io/open-datasets/shoreline/big_islands'  # Global Islands of more than 1 km² (Sayre et al.)
# HydroBASINS of HydroSHEDS (Lehner & Grill 2013): the watersheds of the world at 12 levels of Pfafstetter, from the
# coarse level 1 to level 12 (in Andalucía, level 8 has basins of about 1000 km², level 12 of about 100 km²). The
# second and third digits of a HYBAS_ID are its level; NEXT_DOWN is the basin downstream and MAIN_BAS the outlet of
# its main basin, so that the basins upstream of one are found among those of its main basin
HYBAS = 'WWF/HydroSHEDS/v1/Basins/hybas_{level}'
# the 12 levels as one dataset of catalog.json (its references and credit): a key of the catalog, not an asset of Earth
# Engine (never ee.FeatureCollection(HYBAS_DATASET))
HYBAS_DATASET = 'WWF/HydroSHEDS/v1/Basins'
HYBAS_FIELDS = ['HYBAS_ID', 'NEXT_DOWN', 'MAIN_BAS', 'UP_AREA', 'SUB_AREA', 'PFAF_ID', 'ENDO', 'COAST']
BASIN_MAX_ERROR = 10  # metres: tolerance of the union of a basin with those upstream of it
BASIN_MAX_UPSTREAM = 5000  # basins in one union at most (a larger one is slow or fails in Earth Engine)
# metres around a point of basin_at with upstream where a basin draining much more (a river beside a side basin) is
# warned of: at the fine levels, the polygon of the river is narrow and a point on it often falls in a side basin
BASIN_NEAR = 2000
# what a watershed of HydroBASINS is, in the help of every tool: its outlet, its resolution and its coastal groups
BASIN_HELP = ('the outlet of a watershed is that of its basin of HydroBASINS, not the point: basin_at with upstream is '
              'the whole basin of the point and everything upstream of it, larger than the watershed of a gauge (for '
              'one, use level 12 or a watershed delineated on a DEM); HydroBASINS comes from HydroSHEDS at 15 '
              'arc-seconds (about 450 m), so its borders differ from those of a finer DEM; COAST basins group small '
              'coastal catchments and ENDO ones drain to no sea')
REGION_KEYS = ('geojson', 'file', 'wdpa_id', 'wdpa_name', 'ecoregion_id', 'ecoregion_at', 'biome_id', 'biome_at',
               'country', 'admin1', 'admin2', 'admin3', 'island_at', 'sea', 'sea_at', 'bbox', 'boxes', 'point', 'ems',
               'effis_id', 'wfs', 'url', 'basin_id', 'basin_at')
NAMED_KEYS = ('bbox', 'point')  # the regions that take a name (the others have their own)
WDPA_MAX_ERROR = 10  # metres: simplification of the protected areas fetched from WDPA (one pixel of Sentinel-2)
# A biome is the union of its ecoregions (those of the table of classes of BIOME, catalog.ecoregions_of_biome, so that
# Rock and Ice, 99, is one too), dissolved with a tolerance of BIOME_MAX_ERROR metres, as a country
BIOME_MAX_ERROR = 100
BIOME_CODES = '1 to 14 or 99 (Rock and Ice)'  # the codes of the biomes (catalog.biomes), in the messages
WITHIN_MAX_ERROR = 100  # metres: tolerance of the union of the region of within and of the part of a feature inside it
# The automatic CRS: the UTM zone of the centre of the region, unless its bounds span more than WIDE_DEGREES of
# longitude (or cross the antimeridian: then they span 360), where a UTM zone distorts it; then GLOBAL_CRS, WGS 84 /
# NSIDC EASE-Grid 2.0 Global (equal area, in metres). Spain with the Canary Islands spans some 22 degrees: UTM.
# GLOBAL_CRS is its WKT, not its code (GLOBAL_CRS_CODE): Earth Engine does not parse the code EPSG:6933 ("Projection:
# The CRS of a map projection could not be parsed", nor EPSG:8857, ESRI:54009 or ESRI:54034; checked on 2026-11-19),
# but it does this WKT, which gives the same statistics (a month of MODIS chlorophyll over the Mediterranean: as in
# UTM to 0.01 %) and which GDAL reads as EPSG:6933 too (see crs_code)
GLOBAL_CRS_CODE = 'EPSG:6933'
GLOBAL_CRS = ('PROJCS["WGS 84 / NSIDC EASE-Grid 2.0 Global",GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,'
              '298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]],'
              'PROJECTION["Cylindrical_Equal_Area"],PARAMETER["standard_parallel_1",30],PARAMETER["central_meridian",0],'
              'PARAMETER["false_easting",0],PARAMETER["false_northing",0],UNIT["metre",1]]')
WIDE_DEGREES = 40
# A region across the antimeridian has bounds of 360 degrees in EPSG:4326, however small it is (an island of Fiji): its
# real span is that of its bounds in a Mercator centred on the Pacific (WGS 84 / PDC Mercator, its seam at 30° W), whose
# x is proportional to the longitude, PACIFIC_M_PER_DEGREE metres per degree
PACIFIC_CRS = 'EPSG:3832'
PACIFIC_M_PER_DEGREE = 6378137 * 3.141592653589793 / 180
# The pixel of the statistics of a region chosen automatically (default_scale): that of the data, or bigger so that the
# biggest region has about the pixels that the computation targets, rounded up to NICE_SCALES; a large area (more than
# LARGE_AREA_KM2: a country, a biome, most seas) between 1 and 10 km (LARGE_PIXEL), never finer than the data
LARGE_AREA_KM2 = 100_000
LARGE_PIXEL = (1000, 10000)
NICE_SCALES = [m * 10 ** e for e in range(1, 6) for m in (1, 2, 5)]  # 10, 20, 50, 100, ... 500 000 m

_wdpa = {}  # protected areas already fetched: {region as JSON: [GeoJSON features]}


GDAL_MISSING = ('{what} needs GDAL (the Python package osgeo), which pip does not install: install it with conda '
                '(conda install -c conda-forge gdal, or the environment of MonitorEO: conda env create -f '
                'environment.yml){instead}')
GDAL_INSTEAD = (', or give the region as GeoJSON ({"geojson": ...}), a bbox or a protected area '
                'instead of a file')
GDAL_INSTEAD_OF_PERIMETER = ', or give the region as GeoJSON ({"geojson": ...}), a bbox or a protected area'


def is_gdal_missing(error):
	"""Whether ERROR is the ImportError of GDAL (osgeo) not installed."""
	return isinstance(error, ImportError) and (getattr(error, 'name', None) or '').split('.')[0] == 'osgeo'


def gdal_message(what='Reading or writing files (vector files, GeoTIFF)'):
	"""The message of GDAL not installed, for WHAT."""
	return GDAL_MISSING.format(what=what, instead=GDAL_INSTEAD)


def need_gdal(what='Writing a GeoTIFF', instead=''):
	"""Raise ValueError if GDAL is not installed: called before computing by what needs it at the end, to write the
	file of WHAT (without it, the error came after the computation), or before downloading what it reads. INSTEAD: what to do
	without it, at the end of the message."""
	try:
		from osgeo import gdal  # noqa: F401
	except ImportError:
		raise ValueError(GDAL_MISSING.format(what=what, instead=instead)) from None


def _osr():
	try:
		from osgeo import osr
	except ImportError:
		raise ValueError(gdal_message('Reprojecting a local geometry')) from None
	osr.UseExceptions()
	return osr


def _ogr():
	try:
		from osgeo import ogr
	except ImportError:
		raise ValueError(gdal_message('Reading a vector file (a region {"file": ...})')) from None
	ogr.UseExceptions()
	return ogr


def wgs84():
	osr = _osr()
	srs = osr.SpatialReference()
	srs.ImportFromEPSG(4326)
	srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
	return srs


def srs_of(crs):
	"""OSR spatial reference of a CRS given as 'EPSG:code' (or any other text that OSR understands, e.g. WKT)."""
	osr = _osr()
	srs = osr.SpatialReference()
	srs.SetFromUserInput(crs)
	srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
	return srs


def pixel_ha(grid):
	"""The hectares of a pixel of GRID (grid.Grid), of the one at its centre: its corners in an equal-area projection
	(EPSG:6933), so that a CRS that does not keep the areas (Mercator, degrees) does not change them."""
	osr = _osr()
	to = osr.CoordinateTransformation(srs_of(grid.crs), srs_of('EPSG:6933'))
	x, y = grid.xmin + (grid.width // 2) * grid.res, grid.ymax - (grid.height // 2) * grid.res
	pts = [to.TransformPoint(a, b)[:2] for a, b in ((x, y), (x + grid.res, y), (x + grid.res, y - grid.res),
	                                                (x, y - grid.res))]
	twice = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
	return abs(twice) / 2 / 1e4


def crs_code(srs):
	"""The code ('EPSG:6933') of the OSR spatial reference SRS: its own or, for a CRS given by its WKT without one
	(GLOBAL_CRS), that of the CRS that GDAL identifies as the same one (a full match); else None."""
	code = srs.GetAuthorityCode(None)
	if code:
		return f'{srs.GetAuthorityName(None) or "EPSG"}:{code}'
	try:
		matches = srs.FindMatches()
	except Exception:  # an old GDAL, or a CRS that PROJ cannot compare
		return None
	for match, confidence in matches or []:
		if confidence >= 100 and match.GetAuthorityCode(None):
			return f'{match.GetAuthorityName(None) or "EPSG"}:{match.GetAuthorityCode(None)}'
	return None


def crs_name(crs):
	"""How the CRS text CRS, as the tools use it ('EPSG:32630', or GLOBAL_CRS), is named to the users: GLOBAL_CRS by
	its code (GLOBAL_CRS_CODE), any other as it is."""
	return GLOBAL_CRS_CODE if crs == GLOBAL_CRS else crs


def read_vector(path, layer=None):
	"""Union of the polygons of a vector file (OGR geometry, in the CRS of the file) and that CRS."""
	ogr, osr = _ogr(), _osr()
	ds = ogr.Open(os.path.expanduser(str(path)))
	lyr = ds.GetLayerByName(layer) if layer else ds.GetLayer(0)
	srs = lyr.GetSpatialRef()
	if srs is None:
		raise ValueError(f'{path} has no CRS')
	srs = srs.Clone()
	srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
	union = ogr.Geometry(ogr.wkbMultiPolygon)
	for feat in lyr:
		g = feat.GetGeometryRef()
		if g is not None:
			union = union.Union(g)
	if union.IsEmpty():
		raise ValueError(f'{path} has no polygons')
	return union, srs


def transform(geom, src, dst):
	g = geom.Clone()
	g.Transform(_osr().CoordinateTransformation(src, dst))
	return g


def utm_crs(geom, srs):
	"""'EPSG:326zz' or 'EPSG:327zz': WGS 84 / UTM zone of the centre of GEOM."""
	c = transform(geom, srs, wgs84()).Centroid()
	return utm_of(c.GetX(), c.GetY())


def utm_of(lon, lat):
	"""'EPSG:326zz' or 'EPSG:327zz': WGS 84 / UTM zone of a point."""
	zone = min(int(math.floor((lon + 180) / 6)) + 1, 60)
	return f'EPSG:{(32600 if lat >= 0 else 32700) + zone}'


def crs_for(info):
	"""The automatic CRS of a region from INFO, {'centroid': [lon, lat], 'bounds': the coordinates of its bounding box
	in EPSG:4326 ([[[lon, lat], ...]], those of ee.Geometry.bounds)} and, for a region across the antimeridian (whose
	bounds then span 360), 'pacific', those of its bounding box in PACIFIC_CRS: GLOBAL_CRS when the region spans more
	than WIDE_DEGREES of longitude (across the antimeridian without 'pacific': 360), else the UTM zone of the centre
	(also without bounds). Without Earth Engine."""
	ring = (info.get('bounds') or [[]])[0]
	lons = [p[0] for p in ring]
	span = max(lons) - min(lons) if lons else 0
	if span > 359 and info.get('pacific'):  # across the antimeridian: its real span, in the Mercator of the Pacific
		xs = [p[0] for p in info['pacific'][0]]
		span = (max(xs) - min(xs)) / PACIFIC_M_PER_DEGREE
	if span > WIDE_DEGREES:
		return GLOBAL_CRS
	lon, lat = info['centroid']
	return utm_of(lon, lat)


def auto_crs(geom, max_error=1000):
	"""The CRS of the statistics and grids of GEOM (an ee.Geometry) chosen automatically: WGS 84 / UTM zone of its
	centre or, when it is too wide for one (it spans more than WIDE_DEGREES of longitude: whole biomes, Russia...),
	GLOBAL_CRS (equal area, in metres); see crs_for. One request to Earth Engine, with a tolerance of MAX_ERROR metres,
	and another one for a region across the antimeridian (its span in PACIFIC_CRS: a small one, e.g. an island of
	Fiji, keeps its UTM zone; GLOBAL_CRS if that request fails, e.g. near the poles, where Mercator does not reach)."""
	info = ee.Dictionary({'centroid': geom.centroid(max_error).coordinates(),
	                      'bounds': geom.bounds(max_error).coordinates()}).getInfo()
	lons = [p[0] for p in (info.get('bounds') or [[]])[0]]
	if lons and max(lons) - min(lons) > 359:
		try:
			info['pacific'] = geom.bounds(max_error, PACIFIC_CRS).coordinates().getInfo()
		except ee.EEException:
			pass  # without it, crs_for gives GLOBAL_CRS
	return crs_for(info)


def is_large(area):
	"""Whether a region of AREA m² is a large area: more than LARGE_AREA_KM2."""
	return bool(area) and area > LARGE_AREA_KM2 * 1e6


def default_scale(native, area, target):
	"""The pixel size (m) of the statistics of a region whose biggest feature has AREA m², with data of pixels of
	NATIVE m: that of the data, or bigger so that the region has about TARGET pixels (rounded up to NICE_SCALES); for a
	large area (is_large), between 1 and 10 km (LARGE_PIXEL), but never finer than the data (OISST, of 28 km, keeps its
	pixel). Without Earth Engine."""
	native = float(native)
	need = math.sqrt(area / target) if area else 0
	scale = float(next((n for n in NICE_SCALES if n >= need), NICE_SCALES[-1])) if need > native else native
	if is_large(area):
		lo, hi = LARGE_PIXEL
		scale = max(native, min(max(scale, lo), hi))
	return scale


def max_area(regions):
	"""The area (m²) of the biggest feature of REGIONS (an ee.FeatureCollection): one request to Earth Engine."""
	return regions.map(lambda f: ee.Feature(None, {'a': f.geometry().area(1)})).aggregate_max('a').getInfo() or 0


def bounds(geom, srs, crs):
	"""(xmin, ymin, xmax, ymax) of GEOM in CRS."""
	xmin, xmax, ymin, ymax = transform(geom, srs, srs_of(crs)).GetEnvelope()
	return xmin, ymin, xmax, ymax


def to_ee(geom, srs, simplify=None):
	"""Earth Engine geometry (EPSG:4326) of an OGR geometry, simplified by SIMPLIFY (in the units of SRS)."""
	if simplify:
		geom = geom.SimplifyPreserveTopology(simplify)
	g = transform(geom, srs, wgs84())
	return ee.Geometry(json.loads(g.ExportToJson()), opt_geodesic=False)


# Regions -----------------------------------------------------------------------------------------------------------

def names_field(fields):
	"""The field that names the features when no name_field is given, the same for a GeoJSON, a vector file, the QGIS
	plugin and R: name, or NAME, or the same word in another case (the Name of a KML), of FIELDS; None without one."""
	fields = [str(f) for f in fields]
	return next((f for f in ('name', 'NAME') if f in fields), next((f for f in fields if f.lower() == 'name'), None))


def _features_from_geojson(gj, name_field=None):
	if isinstance(gj, str):
		gj = json.loads(gj)
	if gj.get('type') == 'FeatureCollection':
		feats = gj['features']
	elif gj.get('type') == 'Feature':
		feats = [gj]
	else:
		feats = [{'type': 'Feature', 'geometry': gj, 'properties': {}}]
	out = []
	for i, f in enumerate(feats, 1):
		props = f.get('properties') or {}
		name = props.get(name_field or names_field(props))
		geom = ee.Geometry(f['geometry'], opt_geodesic=False)
		out.append(ee.Feature(geom, {'name': str(i if name in (None, '') else name)}))
	return out


NAME_FIELDS = ('name', 'nombre', 'nom', 'denominacion', 'denominación', 'label', 'etiqueta', 'id')


def describe_file(path, layer=None):
	"""What a vector file has, to use it as a region: {'features' (with polygons), 'area_ha' (of their union),
	'bounds' ([w, s, e, n] in EPSG:4326), 'crs', 'fields', 'name_field' (a field with a different value in each
	feature that can name them, or None), 'layers' (of the file)}."""
	ogr = _ogr()
	ds = ogr.Open(os.path.expanduser(str(path)))
	if ds is None:
		raise ValueError(f'cannot open {path}')
	layers = [ds.GetLayer(i).GetName() for i in range(ds.GetLayerCount())]
	lyr = ds.GetLayerByName(layer) if layer else ds.GetLayer(0)
	defn = lyr.GetLayerDefn()
	fields = [defn.GetFieldDefn(i).GetName() for i in range(defn.GetFieldCount())]
	values, count = {f: [] for f in fields}, 0
	for feat in lyr:
		g = feat.GetGeometryRef()
		if g is None or ogr.GT_Flatten(g.GetGeometryType()) not in (ogr.wkbPolygon, ogr.wkbMultiPolygon):
			continue
		count += 1
		for f in fields:
			values[f].append(feat.GetField(f))
	if not count:
		raise ValueError(f'{path} has no polygons')
	union, srs = read_vector(path, layer)
	area = transform(union, srs, srs_of(utm_crs(union, srs))).GetArea() / 1e4
	w, s, e, n = bounds(union, srs, 'EPSG:4326')
	unique = [f for f in fields if all(v not in (None, '') for v in values[f]) and len(set(values[f])) == count]
	named = [f for f in unique if f.lower() in NAME_FIELDS]
	text = [f for f in unique if all(isinstance(v, str) for v in values[f])]
	code = srs.GetAuthorityCode(None)
	return {'features': count, 'area_ha': area, 'bounds': [w, s, e, n],
	        'crs': f'{srs.GetAuthorityName(None)}:{code}' if code else srs.GetName(), 'fields': fields,
	        'name_field': (named or text or [None])[0], 'layers': layers}


def _features_from_file(path, layer=None, name_field=None, simplify=None):
	ogr = _ogr()
	ds = ogr.Open(os.path.expanduser(str(path)))  # ~: as the reports write the home folder
	if ds is None:
		raise ValueError(f'cannot open {path}')
	lyr = ds.GetLayerByName(layer) if layer else ds.GetLayer(0)
	src = lyr.GetSpatialRef()
	if src is None:
		raise ValueError(f'{path} has no CRS')
	src = src.Clone()
	src.SetAxisMappingStrategy(_osr().OAMS_TRADITIONAL_GIS_ORDER)
	defn = lyr.GetLayerDefn()
	name_field = name_field or names_field(defn.GetFieldDefn(i).GetName() for i in range(defn.GetFieldCount()))
	out = []
	for i, feat in enumerate(lyr, 1):
		g = feat.GetGeometryRef()
		if g is None:
			continue
		if simplify:
			g = g.SimplifyPreserveTopology(simplify)
		g = transform(g, src, wgs84())
		name = feat.GetField(name_field) if name_field else None
		name = i if name in (None, '') else name
		out.append(ee.Feature(ee.Geometry(json.loads(g.ExportToJson()), opt_geodesic=False), {'name': str(name)}))
	if not out:
		raise ValueError(f'{path} has no features')
	return out


def _named(fc, field):
	return fc.map(lambda f: f.set('name', ee.String(f.get(field))))


def _geojson_polygons(geom):
	"""The polygons of a GeoJSON geometry (WDPA has geometry collections with lines), or None."""
	t = geom.get('type')
	if t in ('Polygon', 'MultiPolygon'):
		return geom
	if t != 'GeometryCollection':
		return None
	coords = []
	for g in geom.get('geometries', []):
		if g.get('type') == 'Polygon':
			coords.append(g['coordinates'])
		elif g.get('type') == 'MultiPolygon':
			coords += g['coordinates']
	if not coords:
		return None
	return dict({k: v for k, v in geom.items() if k not in ('type', 'geometries')}, type='MultiPolygon', coordinates=coords)


def told_apart(feats):
	"""The protected areas FEATS ([{name, id, ...}]), those of the same name (the national and the natural park of Sierra Nevada)
	with their WDPA ID in it, so that each has its own rows and lines: 'Sierra Nevada (WDPA 555588816)'; plain, the name alone."""
	names = [f['name'] for f in feats]
	return [dict(f, plain=f['name'], name=f"{f['name']} (WDPA {f['id']})" if names.count(f['name']) > 1 and f.get('id') is not None
	             else f['name']) for f in feats]


def _fetched(key, fc):
	"""The protected areas FC of WDPA as a collection of their geometries, fetched once (simplified by
	WDPA_MAX_ERROR m, without lines) and kept in memory: every later request carries the geometries instead of
	searching them again among the 300 000 areas of WDPA (3 months of MODIS over Sierra Nevada: 126 s, 8 s so)."""
	if key not in _wdpa:
		info = fc.map(lambda f: ee.Feature(f.geometry(), {'name': f.get('name'), 'id': f.get('SITE_ID')}).simplify(
			WDPA_MAX_ERROR)).getInfo()
		feats = []
		for f in info['features']:
			geom = _geojson_polygons(f['geometry'])
			if geom:
				feats.append({'geometry': geom, 'name': f['properties']['name'], 'id': f['properties'].get('id')})
		if not feats:
			raise ValueError(f'no protected area of WDPA for {key}: see find_protected_areas')
		_wdpa[key] = feats if 'wdpa_name' in key else told_apart(feats)
	return ee.FeatureCollection([ee.Feature(ee.Geometry(f['geometry']), {'name': f['name']}) for f in _wdpa[key]])


def region(spec):
	"""ee.FeatureCollection of a region given as a dictionary with one of:
	  geojson        a GeoJSON geometry, Feature or FeatureCollection (dict or text); name_field: property with names
	  file           a vector file (GDAL needed); layer, name_field and simplify (in the units of the file) optional.
	                 Without name_field, here and in geojson, wfs and url, the features have the names of their field
	                 name (or NAME), and without that field or without a value in it, their number
	  wdpa_id        WDPA ID (SITE_ID) of a protected area, or a list of them
	  wdpa_name      exact name of a protected area in WDPA (see find_protected_areas)
	  ecoregion_id   ECO_ID of RESOLVE Ecoregions 2017, or a list of them
	  ecoregion_at   [lon, lat]: the ecoregion at that point
	  biome_id       code of a biome of RESOLVE Ecoregions 2017 (1 to 14, or 99 Rock and Ice: those of the classes of
	                 BIOME), or a list of them: a feature per biome, named by its name, the union of its ecoregions
	  biome_at       [lon, lat]: the biome of the ecoregion at that point (none in the sea)
	  country        ISO3 code of a country (e.g. 'ESP'), or a list of them (FAO GAUL 2025)
	  admin1         GAUL1_CODE of a first-level administrative unit (region, state, province...), or a list of them
	  admin2         GAUL2_CODE of a second-level administrative unit (province, district, municipality...), or a list
	                 (see find_admin_units for the codes)
	  admin3         code of the INE of a municipality of Spain (5 digits, e.g. '18134' Monachil), or a list of them:
	                 their polygons of the Instituto Geográfico Nacional (see monitoreo.municipalities)
	  island_at      [lon, lat]: the island (of more than 1 km²) at that point
	  sea            MRGID of a sea area of the IHO (e.g. 3324) or its name (e.g. 'Alboran Sea', any case and
	                 accents), or a list of them: their polygons of Marine Regions (see find_seas, monitoreo.seas)
	  sea_at         [lon, lat]: the sea area of the IHO at that point (none on land)
	  basin_id       HYBAS_ID of a watershed of HydroBASINS (HydroSHEDS), or a list of them (its digits give its
	                 level); upstream: true makes each one its whole watershed, the union of the basin and of every
	                 basin upstream of it (see basins_in)
	  basin_at       [lon, lat]: the watershed of HydroBASINS of level (1 to 12, required) at that point; upstream as
	                 for basin_id: with it, the whole basin of the point and every basin upstream of it. Its outlet
	                 is that of the basin, not the point: for the watershed of a gauge use level 12, or a watershed
	                 delineated on a DEM (BASIN_HELP)
	  bbox           [west, south, east, north] in degrees; name (default 'bbox') optional, e.g. {'bbox': [-3.77, 40.405,
	                 -3.72, 40.435], 'name': 'Casa de Campo'}
	  boxes          several boxes with their names, a feature each: {'Casa de Campo': [west, south, east, north],
	                 'Coca': [...]}, e.g. an affected area and its control (affected and control are those names)
	  point          [lon, lat], with buffer (metres, default 0); name (default 'point') optional
	  ems            code of a rapid mapping activation of Copernicus EMS (e.g. 'EMSR375'): the observed event (burnt
	                 area...) of each of its AOIs, from its grading product or its last delineation; aoi, product
	                 ('delineation' or 'grading') and monitoring (its number) optional (see monitoreo.perimeters)
	  effis_id       id of a burnt area of EFFIS, or a list of them (see find_burnt_areas)
	  wfs            address of a Web Feature Service, with layer (its typeName); cql_filter (on the server), filter
	                 (an OGR SQL condition), name_field and dissolve optional, e.g. the burnt areas of ICNF
	  url            address of a vector file on the web (GeoJSON, GeoPackage, KML, zipped shapefile...); layer,
	                 filter, name_field and dissolve optional, e.g. the fire perimeters of REDIAM
	and, with any of them, within: another region (with an area); only the part of each feature inside its union is
	kept (with a tolerance of WITHIN_MAX_ERROR m), and the features outside it are left out, e.g. the Mediterranean
	biome in Spain: {'biome_id': 12, 'within': {'country': 'ESP'}}. A whole biome spans continents: within cuts it, and
	the cost of its union (only its ecoregions that touch the region of within are joined).
	Each feature has a 'name' property (used to label the rows of the time series). An ee.FeatureCollection is
	returned as it is. The dictionary is checked before Earth Engine is asked anything (see check)."""
	if not isinstance(spec, dict) and isinstance(spec, ee.FeatureCollection):
		return spec
	k = check(spec)
	inside = region(spec['within']).geometry(WITHIN_MAX_ERROR) if spec.get('within') is not None else None
	fc = _of(k, spec[k], spec, inside)
	return fc if inside is None else _within(fc, inside)


def check(spec, what='region'):
	"""The key of the region SPEC (see region), after checking it without Earth Engine: a dictionary with one region,
	its codes of biomes and points, and its within (another region with an area, checked the same); else ValueError.
	WHAT names it in the messages."""
	keys = [k for k in REGION_KEYS if spec.get(k) is not None] if isinstance(spec, dict) else []
	if len(keys) != 1:
		if what == 'within':
			raise ValueError(f"within is another region, a dictionary with one of: {', '.join(REGION_KEYS)}; e.g. "
			                 '{"country": "ESP"}')
		if not isinstance(spec, dict):
			raise ValueError(f"give the region as a dictionary with one of: {', '.join(REGION_KEYS)}")
		raise ValueError(f"give one region: {', '.join(REGION_KEYS)}")
	k = keys[0]
	if k == 'bbox':
		_bbox(spec[k])
	if k == 'boxes':
		named_boxes(spec[k])
	if k in NAMED_KEYS:
		name_of(spec, k)
	if what == 'within' and k == 'point' and not spec.get('buffer'):
		raise ValueError('within takes a region with an area: give the point a buffer (metres)')
	if k == 'biome_id':
		biome_codes(spec[k])
	if k == 'biome_at':
		_point(spec[k], k)
	if k == 'admin3':
		municipality_codes(spec[k])
	if k == 'basin_id':
		basin_ids(spec[k])
		if spec.get('level') is not None:
			raise ValueError('a basin_id has its level in its digits: give level only with basin_at')
	if k == 'basin_at':
		_point(spec[k], k)
		basin_level(spec.get('level'))
	if k in ('basin_id', 'basin_at') and not isinstance(spec.get('upstream', False), bool):
		raise ValueError(f"upstream is true or false, not {spec['upstream']!r}")
	if k == 'sea':
		from . import seas
		seas.codes(spec[k])
	if k == 'sea_at':
		_point(spec[k], k)
	if k in ('ems', 'effis_id', 'wfs', 'url'):
		from . import perimeters
		perimeters.check(k, spec)
	if spec.get('within') is not None:
		check(spec['within'], 'within')
	return k


def _bbox(v):
	"""Error if V is not a box [west, south, east, north] of four numbers in degrees, the south below the north."""
	try:
		w, s, e, n = [float(x) for x in v]
	except (TypeError, ValueError):
		raise ValueError(f'bbox is [west, south, east, north] in degrees, four numbers, not {v!r}') from None
	if not s < n:  # (not its range: a box beyond the world, as the extent of a map zoomed out, is cut by Earth Engine)
		raise ValueError(f'bbox is [west, south, east, north] in degrees, the south below the north, not {v!r}')


def named_boxes(v):
	"""V, the boxes of the region boxes ({name: [west, south, east, north]}), as {name: [w, s, e, n]} with the names as
	texts without spaces around them; ValueError, without Earth Engine, if it is not that."""
	if not isinstance(v, dict) or not v:
		raise ValueError('boxes is a dictionary of boxes by their names, {"Casa de Campo": [west, south, east, north], '
		                 f'"Coca": [...]}}, not {v!r}')
	out = {}
	for name, box in v.items():
		text = str(name).strip()
		if not text or text in out:
			raise ValueError(f'boxes: each box has a name of its own, not {name!r}')
		try:
			_bbox(box)
		except ValueError as e:
			raise ValueError(f'the box {text!r} of boxes: {e}') from None
		out[text] = [float(x) for x in box]
	return out


def name_of(spec, key):
	"""The name of the feature of the region SPEC of the KEY bbox or point: its name or, without it, KEY."""
	name = spec.get('name')
	if name is None:
		return key
	if not isinstance(name, (str, int, float)) or isinstance(name, bool) or not str(name).strip():
		raise ValueError(f'name is the name of the {key}, a text, not {name!r}')
	return str(name).strip()


def given_names(spec):
	"""The names that the region SPEC gives to its boxes or to its box or point: [] for any other region, or without them."""
	if isinstance(spec.get('boxes'), dict):
		return [str(name).strip() for name in spec['boxes']]
	key = next((k for k in NAMED_KEYS if spec.get(k) is not None), None)
	return [str(spec['name']).strip()] if key and spec.get('name') not in (None, '') else []


def municipality_codes(v):
	"""The codes of the INE of the municipalities of Spain V (one, or a list; '18134' or 18134), checked against the
	index of the package without Earth Engine (else ValueError, with the way to find them)."""
	from . import municipalities
	codes = [str(x).strip().zfill(5) for x in (v if isinstance(v, (list, tuple)) else [v])]
	known = {r[0] for r in municipalities.load()['rows']}
	unknown = [c for c in codes if c not in known]
	if not codes or unknown:
		raise ValueError(f"admin3 is the code of the INE of a municipality of Spain (5 digits, e.g. '18134'): "
		                 f"{', '.join(unknown) or 'none given'} is not one (find them with find_admin_units, level 3)")
	return codes


def _point(v, key):
	"""V as [lon, lat] (two numbers, in degrees); ValueError, naming KEY, if it is not."""
	try:
		lon, lat = [float(x) for x in v]
	except (TypeError, ValueError):
		raise ValueError(f'{key} is a point, [lon, lat] in degrees, e.g. [-3.3, 37.1]; not {v!r}') from None
	if not (math.isfinite(lon) and math.isfinite(lat)):
		raise ValueError(f'{key} is a point, [lon, lat] in degrees, e.g. [-3.3, 37.1]; not {v!r}')
	return [lon, lat]


def _whole(x):
	"""X as a whole number (an int), or None if it is not one (as categorical._code)."""
	try:
		f = float(str(x).strip())
	except (TypeError, ValueError):
		return None
	return int(f) if math.isfinite(f) and f == int(f) else None


def biome_codes(v):
	"""V (the code of a biome of RESOLVE Ecoregions 2017, a list of them or a text with commas) as the codes of the
	biomes, each once, in their order; ValueError, without Earth Engine, if one is not a code of the table of the biomes
	(catalog.biomes: BIOME_CODES), or if there are none."""
	if isinstance(v, str):
		values = [x for x in v.replace(';', ',').split(',') if x.strip()]
	else:
		values = list(v) if isinstance(v, (list, tuple)) else [v]
	if not values:
		raise ValueError(f'biome_id takes the codes of the biomes of RESOLVE Ecoregions 2017, {BIOME_CODES}, e.g. 12: '
		                 'list_classes of BIOME gives them')
	known = [b['code'] for b in catalog.biomes()]
	out = []
	for x in values:
		c = _whole(x)
		if c is None or c not in known:
			shown = c if c is not None else repr(x) if isinstance(x, str) else x
			raise ValueError(f'biome_id takes the codes of the biomes of RESOLVE Ecoregions 2017, {BIOME_CODES}, not '
			                 f'{shown}: list_classes of BIOME gives them')
		if c not in out:
			out.append(c)
	return out


def biome_name(code, lang='en'):
	"""The name of the biome CODE (in Spanish with LANG 'es'), from the table of classes of BIOME, or None."""
	c = _whole(code)
	return next((b['name'] for b in catalog.biomes(lang) if b['code'] == c), None)


def ecoregion_name(code):
	"""The name of the ecoregion CODE (its ECO_ID), from the table of classes of ECOREGION, or None."""
	c = _whole(code)
	row = catalog.classes_table('ecoregions')['classes'].get(str(c)) if c is not None else None
	return row[0] if row else None


def _of(k, v, spec, inside):
	"""ee.FeatureCollection of the region of key K and value V of SPEC (see region); INSIDE: the geometry of its
	within (to join only the ecoregions of a biome there), or None."""
	if k == 'geojson':
		return ee.FeatureCollection(_features_from_geojson(v, spec.get('name_field')))
	if k == 'file':
		return ee.FeatureCollection(_features_from_file(v, spec.get('layer'), spec.get('name_field'), spec.get('simplify')))
	if k == 'wdpa_id':
		ids = [int(x) for x in (v if isinstance(v, (list, tuple)) else [v])]
		return _fetched(json.dumps({k: ids}), _named(ee.FeatureCollection(WDPA).filter(_wdpa_filter(ids)), 'NAME'))
	if k == 'wdpa_name':
		return _fetched(json.dumps({k: v}), _named(ee.FeatureCollection(WDPA).filter(ee.Filter.eq('NAME', v)), 'NAME'))
	if k == 'ecoregion_id':
		ids = [int(x) for x in (v if isinstance(v, (list, tuple)) else [v])]
		return _named(ee.FeatureCollection(ECOREGIONS).filter(ee.Filter.inList('ECO_ID', ids)), 'ECO_NAME')
	if k == 'ecoregion_at':
		return _named(ee.FeatureCollection(ECOREGIONS).filterBounds(ee.Geometry.Point(list(v))), 'ECO_NAME')
	if k == 'biome_id':
		return ee.FeatureCollection([_biome(c, inside) for c in biome_codes(v)])
	if k == 'biome_at':
		return _biome_at(_point(v, k), inside)
	if k == 'country':
		codes = [str(x).strip().upper() for x in (v if isinstance(v, (list, tuple)) else [v])]
		return ee.FeatureCollection([_country(c) for c in codes])
	if k in ('admin1', 'admin2'):
		level = int(k[-1])
		ids = [int(x) for x in (v if isinstance(v, (list, tuple)) else [v])]
		fc = ee.FeatureCollection(GAUL[level]).filter(ee.Filter.inList(f'GAUL{level}_CODE', ids))
		return _named(fc, 'DISP_EN')  # e.g. «Granada, Andalucía, Spain»: the names of the units repeat in other countries
	if k == 'admin3':  # the municipalities of Spain (monitoreo.municipalities), named with their province
		from . import municipalities
		codes = municipality_codes(v)
		fc = ee.FeatureCollection(municipalities.ASSET).filter(ee.Filter.inList('code', codes))
		return fc.map(lambda f: f.set('name', ee.String(f.get('name')).cat(' (').cat(f.get('province')).cat(')')))
	if k == 'island_at':
		lon, lat = list(v)
		label = f'Island at {lat:.5f}, {lon:.5f}'
		fc = ee.FeatureCollection(ISLANDS).filterBounds(ee.Geometry.Point([lon, lat]))
		return fc.map(lambda f: f.set('name', ee.Algorithms.If(ee.String(f.get('Name')).length().gt(0),
		                                                       f.get('Name'), label)))
	if k in ('sea', 'sea_at'):  # the sea areas of the IHO (monitoreo.seas), named by their name
		from . import seas
		fc = ee.FeatureCollection(seas.ASSET)
		if k == 'sea':
			return _seas(fc, seas.codes(v))
		return fc.filterBounds(ee.Geometry.Point(_point(v, k)))
	if k in ('ems', 'effis_id', 'wfs', 'url'):  # official perimeters, downloaded (monitoreo.perimeters)
		from . import perimeters
		return ee.FeatureCollection([ee.Feature(ee.Geometry(f['geometry'], opt_geodesic=False), {'name': f['name']})
		                             for f in perimeters.features(k, spec)])
	if k in ('basin_id', 'basin_at'):
		return _basins(k, v, spec)
	if k in ('bbox', 'boxes'):
		boxes = named_boxes(v) if k == 'boxes' else {name_of(spec, k): list(v)}
		return ee.FeatureCollection([ee.Feature(ee.Geometry.Rectangle(box, None, False), {'name': name})
		                             for name, box in boxes.items()])
	geom = ee.Geometry.Point(list(v))
	if spec.get('buffer'):
		geom = geom.buffer(float(spec['buffer']))
	return ee.FeatureCollection([ee.Feature(geom, {'name': name_of(spec, k)})])


def basin_level(level):
	"""The level of HydroBASINS LEVEL (1 to 12) as an integer, else ValueError."""
	if isinstance(level, float) and level.is_integer():  # R and JSON give whole numbers as floats
		level = int(level)
	try:
		n = int(level)
	except (TypeError, ValueError):
		n = None
	if n is None or isinstance(level, bool) or not 1 <= n <= 12 or str(level).strip() != str(n):
		raise ValueError(f'give the level of HydroBASINS, 1 (coarse) to 12 (detailed), not {level!r}')
	return n


def side_basin(up_area, near_up_area):
	"""Whether a basin that drains UP_AREA km² is a side basin of a river nearby that drains NEAR_UP_AREA km² (ten times
	as much at least)."""
	return float(near_up_area or 0) >= 10 * max(float(up_area or 0), 1e-9)


def basin_ids(v):
	"""The HYBAS_IDs V (one, or a list) as integers, checked without Earth Engine: ten digits, the second and third
	its level (1 to 12), all of the same level; else ValueError."""
	ids = []
	for x in (v if isinstance(v, (list, tuple)) else [v]):
		if isinstance(x, float) and x.is_integer():  # R has no integers of ten digits: its numbers come as floats
			x = int(x)
		t = str(x).strip()
		if not (t.isdigit() and len(t) == 10 and 1 <= int(t[1:3]) <= 12):
			raise ValueError(f'{x!r} is not a HYBAS_ID of HydroBASINS (ten digits, e.g. 2080703400): see basins_in')
		ids.append(int(t))
	if not ids:
		raise ValueError('give at least one HYBAS_ID of HydroBASINS')
	if len({str(i)[1:3] for i in ids}) > 1:
		raise ValueError('give HYBAS_IDs of one level of HydroBASINS')
	return ids


def id_level(hybas_id):
	"""The level of HydroBASINS of the HYBAS_ID (its second and third digits)."""
	return int(str(hybas_id)[1:3])


def upstream_ids(rows, ids):
	"""The HYBAS_IDs of ROWS ([{HYBAS_ID, NEXT_DOWN}], the basins of a main basin) upstream of each of IDS, the basin
	itself included: {id: [ids]} (a basin drains to NEXT_DOWN, 0 at the outlet)."""
	up = {}
	for r in rows:
		up.setdefault(int(r['NEXT_DOWN']), []).append(int(r['HYBAS_ID']))
	out = {}
	for i in ids:
		seen, todo = [], [int(i)]
		while todo:
			x = todo.pop()
			if x in seen:
				continue
			seen.append(x)
			todo += up.get(x, [])
		out[int(i)] = seen
	return out


def _basins(k, v, spec):
	"""ee.FeatureCollection of the watersheds of HydroBASINS of the region basin_id or basin_at (see region): one feature
	per basin, named "HydroBASINS <HYBAS_ID>" with its hybas_id; with upstream, each the union of the basin and of every
	basin upstream of it, named "Watershed upstream of HydroBASINS <HYBAS_ID>"."""
	if k == 'basin_id':
		ids = basin_ids(v)
		level = id_level(ids[0])
	else:
		level = basin_level(spec.get('level'))
		fc = ee.FeatureCollection(HYBAS.format(level=level)).filterBounds(ee.Geometry.Point(_point(v, k)))
		if spec.get('upstream'):  # the basin of the point and, to warn of a side basin, the largest one near it
			near = ee.FeatureCollection(HYBAS.format(level=level)).filterBounds(
				ee.Geometry.Point(_point(v, k)).buffer(BASIN_NEAR)).sort('UP_AREA', False).limit(1)
			got = ee.List([fc.aggregate_array('HYBAS_ID'), fc.aggregate_array('UP_AREA'),
			               near.aggregate_array('HYBAS_ID'), near.aggregate_array('UP_AREA')]).getInfo()
			ids = [int(x) for x in got[0]]
			if ids and got[2] and side_basin(got[1][0], got[3][0]):
				warnings.warn(f'the point {list(v)} is in the basin {ids[0]} of HydroBASINS of level {level}, which drains '
				              f'{got[1][0]:,.0f} km²; the basin {int(got[2][0])}, {BASIN_NEAR / 1000:g} km away at most, '
				              f'drains {got[3][0]:,.0f} km²: if you meant the river, give {{"basin_id": {int(got[2][0])}, '
				              '"upstream": true}', stacklevel=3)
		else:
			ids = [int(x) for x in fc.aggregate_array('HYBAS_ID').getInfo()]
		if not ids:
			raise ValueError(f'no watershed of HydroBASINS of level {level} at {list(v)} (the sea?)')
	table = ee.FeatureCollection(HYBAS.format(level=level))
	if not spec.get('upstream'):
		fc = table.filter(ee.Filter.inList('HYBAS_ID', ids))
		return fc.map(lambda f: ee.Feature(f.geometry(), {'name': ee.String('HydroBASINS ').cat(
			ee.Number(f.get('HYBAS_ID')).toLong().format('%d')), 'hybas_id': f.get('HYBAS_ID'),
			'coast': f.get('COAST'), 'endo': f.get('ENDO')}))
	mains = table.filter(ee.Filter.inList('HYBAS_ID', ids)).aggregate_array('MAIN_BAS')
	# two lists, not the features: a large river has more basins than getInfo gives of a collection (5000)
	basin = table.filter(ee.Filter.inList('MAIN_BAS', mains))
	got = ee.List([basin.aggregate_array(x) for x in ('HYBAS_ID', 'NEXT_DOWN', 'COAST', 'ENDO')]).getInfo()
	rows = [{'HYBAS_ID': a, 'NEXT_DOWN': b, 'COAST': c, 'ENDO': d} for a, b, c, d in zip(*got)]
	kind = {int(r['HYBAS_ID']): r for r in rows}
	known = {int(r['HYBAS_ID']) for r in rows}
	missing = [i for i in ids if i not in known]
	if missing:
		raise ValueError(f"no watershed of HydroBASINS {', '.join(map(str, missing))} (see basins_in)")
	ups = upstream_ids(rows, ids)
	big = max(len(u) for u in ups.values())
	if big > BASIN_MAX_UPSTREAM:
		raise ValueError(f'{big} basins of level {level} upstream: too many to join them; give a coarser level '
		                 f'(at most {BASIN_MAX_UPSTREAM} basins)')
	return ee.FeatureCollection([
		ee.Feature(table.filter(ee.Filter.inList('HYBAS_ID', ups[i])).geometry(BASIN_MAX_ERROR).dissolve(BASIN_MAX_ERROR),
		           {'name': f'Watershed upstream of HydroBASINS {i}', 'hybas_id': i, 'coast': kind[i]['COAST'],
		            'endo': kind[i]['ENDO']}) for i in ids])


def basins_in(bbox, level, max_error=100, limit=2000):
	"""The watersheds of HydroBASINS of LEVEL (1 to 12) that intersect BBOX ([west, south, east, north] in degrees), to
	choose them on a map: a GeoJSON FeatureCollection in EPSG:4326 with the geometries simplified by MAX_ERROR metres
	and the properties HYBAS_FIELDS (UP_AREA and SUB_AREA in km²), at most LIMIT (else ValueError: a smaller box or a
	coarser level). Use their HYBAS_ID in the region {"basin_id": [...]}, with "upstream": true for whole watersheds."""
	level = basin_level(level)
	w, s, e, n = [float(x) for x in bbox]
	fc = ee.FeatureCollection(HYBAS.format(level=level)).filterBounds(ee.Geometry.Rectangle([w, s, e, n], None, False))
	count = fc.size().getInfo()
	if count > limit:
		raise ValueError(f'{count} watersheds of level {level} in that box (at most {limit}): zoom in or choose a '
		                 'coarser level')
	info = fc.map(lambda f: ee.Feature(f.geometry(), f.toDictionary(HYBAS_FIELDS)).simplify(max_error)).getInfo()
	return {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'geometry': f['geometry'], 'properties': f['properties']} for f in info['features']]}


def save_region(spec, path, max_error=None, layer='region', id_field='id'):
	"""Write the region SPEC (see region) to the vector file PATH (GeoPackage, GeoJSON or shapefile, by its extension;
	see save_polygons), in EPSG:4326, one feature per feature of the region simplified by MAX_ERROR metres (by default
	region_max_error of its size: 10 m for a small one, more for a large one, so that Earth Engine can send it), with
	the fields name, ID_FIELD (1, 2, ...: an integer per feature, e.g. ws_id for the watersheds of InVEST) and, for
	watersheds of HydroBASINS, hybas_id (a warning for a COAST or ENDO basin, see BASIN_HELP). Returns PATH. Computes
	in Earth Engine."""
	if not id_field or id_field in ('name', 'hybas_id'):
		raise ValueError(f'id_field is the name of a field other than name and hybas_id, not {id_field!r}')
	fc = region(spec)
	if max_error is None:
		max_error = region_max_error(fc.geometry(1000).bounds(1000).area(1000).getInfo())
	try:
		feats = fc.map(lambda f: f.simplify(max_error)).getInfo()['features']
	except ee.EEException as e:
		if not re.search(r'too large|memory|timed out|too many', str(e), re.I):
			raise
		raise ValueError(f'Earth Engine could not send the region simplified by {max_error:g} m ({e}): give a larger '
		                 'max_error, a smaller region or, for watersheds, a coarser level') from e
	if not feats:
		raise ValueError('the region has no features')
	rows, types = [], {'name': str, id_field: int}
	for i, f in enumerate(feats, 1):
		p = f.get('properties') or {}
		geom = _geojson_polygons(f.get('geometry') or {})
		if geom is None:
			raise ValueError(f"feature {i} ({p.get('name')}) of the region has no area (a point or a line): "
			                 'save_region needs polygons (a point takes a buffer)')
		row = {'name': p.get('name'), id_field: i, 'geometry': geom}
		if p.get('hybas_id') is not None:
			row['hybas_id'] = int(p['hybas_id'])
			types['hybas_id'] = 'int64'
			if p.get('coast'):
				warnings.warn(f"{p.get('name')} is a COAST basin of HydroBASINS, a group of small coastal "
				              'catchments, not one watershed', stacklevel=2)
			if p.get('endo'):
				warnings.warn(f"{p.get('name')} is an endorheic basin of HydroBASINS (ENDO {p['endo']}): it drains "
				              'to no sea', stacklevel=2)
		rows.append(row)
	return save_polygons(rows, path, layer, types)


def region_max_error(area):
	"""The tolerance in metres to simplify a region of AREA m² (of its box) when it is downloaded: 1/2000 of the side
	of a square of that area, at least 10 m (one pixel of Sentinel-2): 10 m up to a box of 400 km², about 140 m for the box of
	the Guadalquivir (about 77,000 km²)."""
	return max(10.0, round(math.sqrt(max(float(area or 0), 0)) / 2000, 1))


def _seas(fc, codes):
	"""The seas of the MRGIDs CODES (seas.codes) in FC, the table of the sea areas: each sea area as it is there, and
	each sea of seas.GROUPS (the Mediterranean Sea) as one feature, the union of its sea areas, with its MRGID, name,
	area and search, as those of the table (seas.GROUP_MAX_ERROR); the groups first."""
	from . import seas
	alone = [c for c in codes if c not in seas.GROUPS]
	groups = [c for c in codes if c in seas.GROUPS]
	if not groups:
		return fc.filter(ee.Filter.inList('mrgid', alone))
	whole = []
	for code in groups:
		name, parts = seas.GROUPS[code]
		geom = fc.filter(ee.Filter.inList('mrgid', list(parts))).geometry(seas.GROUP_MAX_ERROR) \
			.dissolve(seas.GROUP_MAX_ERROR)
		whole.append(ee.Feature(geom, {'mrgid': code, 'name': name, 'area_km2': seas.area_of(code),
		                               'search': seas.plain(name)}))
	out = ee.FeatureCollection(whole)
	return out.merge(fc.filter(ee.Filter.inList('mrgid', alone))) if alone else out


def _country(code):
	"""The country of ISO3 CODE as a single feature: the union of its first-level units of GAUL 2025."""
	units = ee.FeatureCollection(GAUL_COUNTRIES).filter(ee.Filter.eq('ISO3_CODE', code))
	return ee.Feature(units.geometry(100).dissolve(100), {'name': ee.Feature(units.first()).get('GAUL0_NAME')})


def _biome(code, inside=None):
	"""The biome CODE as a single feature named by its name (and with its code, biome): the union of its ecoregions,
	those of its ECO_IDs in the table of classes (not of the BIOME_NUM of the data, which for Rock and Ice is that of
	the Tundra), dissolved with a tolerance of BIOME_MAX_ERROR m; with INSIDE (an ee.Geometry), only the ecoregions
	that touch it, which cuts the cost of the union. Never fetched as _fetched does: its geometry is too big."""
	eco = ee.FeatureCollection(ECOREGIONS).filter(ee.Filter.inList('ECO_ID', catalog.ecoregions_of_biome(code)))
	if inside is not None:
		eco = eco.filterBounds(inside)
	union = eco.geometry(BIOME_MAX_ERROR).dissolve(BIOME_MAX_ERROR)
	return ee.Feature(union, {'name': biome_name(code), 'biome': code})


def _biome_at(point, inside=None):
	"""The biome of the ecoregion at POINT ([lon, lat]) as _biome (two at a boundary; none in the sea): of each biome
	of the table, its feature if one of its ecoregions is at the point; Earth Engine joins only that one (If)."""
	at = ee.FeatureCollection(ECOREGIONS).filterBounds(ee.Geometry.Point(point))
	feats = [ee.Algorithms.If(at.filter(ee.Filter.inList('ECO_ID', catalog.ecoregions_of_biome(b['code']))).size(),
	                          _biome(b['code'], inside), None) for b in catalog.biomes()]
	return ee.FeatureCollection(ee.List(feats).removeAll([None]))


def _within(fc, inside):
	"""The part of each feature of FC inside INSIDE (the geometry of the region of within), with its properties; the
	features outside it are left out."""
	return fc.filterBounds(inside).map(lambda f: f.intersection(ee.Feature(inside), WITHIN_MAX_ERROR))


def find_protected_areas(text, limit=20, designation=None):
	"""Protected areas of WDPA whose name (or English name) contains TEXT, in any case and with or without accents
	(monitoreo.placenames): [{SITE_ID (the WDPA ID), NAME, COUNTRY (the name of that of its ISO3 code), ...}]; with
	DESIGNATION 'ramsar', only the Ramsar sites (Wetlands of International Importance). When no name contains TEXT, the
	areas with the closest names (a typo), each with closest: True. With a WDPA ID as TEXT ('555524031', 'WDPA
	555524031'), the area of that number. Each one also with the VERTICES of its outline and, when they are very few for its
	size (is_coarse_outline), COARSE_OUTLINE: True: maybe an approximate outline, which cuts or goes beyond the shore of a
	lake."""
	fc = ee.FeatureCollection(WDPA)
	if designation:
		if str(designation).strip().lower() != 'ramsar':
			raise ValueError(f'unknown designation {designation}: use "ramsar" (or none)')
		fc = fc.filter(ee.Filter.stringContains('DESIG_ENG', RAMSAR))

	def rows(found, n):
		found = found.map(lambda x: x.set('RANK', wdpa_rank(x))).sort('RANK').limit(int(n))
		found = found.map(lambda x: ee.Feature(None, x.toDictionary(WDPA_FIELDS + ['GIS_AREA'])))
		return [wdpa_row(x['properties']) for x in found.getInfo()['features']]
	number = re.fullmatch(r'\s*(?:WDPA\s*)?(\d+)\s*', str(text), re.I)
	if number:
		return with_outlines(rows(fc.filter(_wdpa_filter([int(number[1])])), limit))
	return with_outlines(_found(fc, ['NAME', 'NAME_ENG'], text, limit, rows))


def with_outlines(rows):
	"""The protected areas ROWS (find_protected_areas) with the VERTICES of their outline and, in those that
	is_coarse_outline says, COARSE_OUTLINE: True. A request of its own by their SITE_IDs (1 or 2 s; inside the search it took
	some 15 s more); if it fails, ROWS as they are."""
	ids = sorted({r['SITE_ID'] for r in rows if r.get('SITE_ID') is not None})
	if not ids:
		return rows
	try:
		found = ee.FeatureCollection(WDPA).filter(ee.Filter.inList('SITE_ID', ids)).map(_outline).getInfo()['features']
	except (ee.EEException, OSError):  # (OSError: the network) the list is useful without them
		return rows
	total = {}
	for p in (f['properties'] for f in found):  # the parcels of an area are one region: their sum
		t = total.setdefault(p['SITE_ID'], [0, 0, 0])
		for i, k in enumerate(('vertices', 'perimeter', 'area')):
			t[i] += p.get(k) or 0
	out = []
	for r in rows:
		vertices, perimeter, area = total.get(r.get('SITE_ID'), (0, 0, 0))
		out.append(dict(r, **({'VERTICES': int(vertices)} if vertices else {}),
		                **({'COARSE_OUTLINE': True} if is_coarse_outline(vertices, perimeter, area) else {})))
	return out


def _outline(f):
	"""The SITE_ID of the protected area F of WDPA (ee.Feature) with the vertices of its polygons (the first one of each
	ring counts twice, as it closes it), their perimeter (m) and their area (m²)."""
	g = f.geometry()

	def coordinates(part):  # of a collection, which has lines too: only the polygons
		part = ee.Geometry(part)
		return ee.Algorithms.If(ee.List(['Polygon', 'MultiPolygon']).contains(part.type()), part.coordinates(), [])
	rings = ee.List(ee.Algorithms.If(g.type().equals('GeometryCollection'), g.geometries().map(coordinates),
	                                 g.coordinates()))
	return ee.Feature(None, {'SITE_ID': f.get('SITE_ID'), 'vertices': rings.flatten().length().divide(2),
	                         'perimeter': g.perimeter(OUTLINE_MAX_ERROR), 'area': g.area(OUTLINE_MAX_ERROR)})


def is_coarse_outline(vertices, perimeter, area):
	"""Whether an outline of VERTICES, PERIMETER (m) and AREA (m²) has very few vertices for its size (COARSE_SIDE)."""
	return bool(vertices and area) and perimeter / vertices > COARSE_SIDE * math.sqrt(area)


def wdpa_names(ids):
	"""The names of the protected areas of IDS, their WDPA IDs (a number or a list), each once: with Earth Engine, unless
	their polygons are already in memory (_fetched)."""
	ids = [int(i) for i in (ids if isinstance(ids, (list, tuple)) else [ids])]
	got = _wdpa.get(json.dumps({'wdpa_id': ids}))
	found = [f.get('plain', f['name']) for f in got] if got else \
		ee.FeatureCollection(WDPA).filter(_wdpa_filter(ids)).aggregate_array('NAME').getInfo()
	return list(dict.fromkeys(str(n) for n in found if n))


def _wdpa_filter(ids):
	"""The filter of the protected areas of IDS (integers), by the field of their WDPA ID."""
	return ee.Filter.Or(ee.Filter.inList('SITE_ID', ids), ee.Filter.inList('WDPAID', ids))


def _found(fc, fields, text, limit, rows):
	"""The features of FC with TEXT in one of their FIELDS as ROWS(features, limit) gives them; without any, those with
	the closest names (of the first of FIELDS), the closest first, each with closest: True."""
	found = rows(placenames.search(fc, fields, text), limit)
	if found:
		return found
	names = placenames.closest_names(fc, fields[0], text, limit)
	if not names:
		return []
	near = rows(fc.filter(ee.Filter.inList(fields[0], names)), limit)
	return [dict(r, closest=True) for r in sorted(near, key=lambda r: names.index(r[fields[0]]))]


def wdpa_rank(x):
	"""The order of the protected area X of WDPA (ee.Feature) in a search: the strict reserves and national parks
	(IUCN Ia, Ib and II) first, then the others, each from the largest (GIS_AREA, km², the area of its polygons, sea
	included; 0 without it)."""
	strict = ee.List(STRICT_IUCN).contains(x.get('IUCN_CAT'))
	area = ee.Number(ee.Algorithms.If(x.get('GIS_AREA'), x.get('GIS_AREA'), 0))
	return ee.Number(ee.Algorithms.If(strict, 0, 1)).multiply(1e8).subtract(area)


def wdpa_row(p):
	"""The fields of a protected area P of WDPA as shown: REP_AREA, when WDPA reports 0 (e.g. the Natura 2000 sites
	of Spain), the area of its polygons (GIS_AREA), with AREA_FROM 'GIS_AREA'; and the misspelling of WDPA «Nacional
	Park» (the national parks of Spain in DESIG_ENG) as National Park; with COUNTRY, the name of its ISO3 code (WDPA
	gives only the code)."""
	p = dict(p)
	gis = p.pop('GIS_AREA', None)
	if not p.get('REP_AREA') and gis:
		p.update(REP_AREA=gis, AREA_FROM='GIS_AREA')
	if p.get('DESIG_ENG') in DESIG_FIXES:
		p['DESIG_ENG'] = DESIG_FIXES[p['DESIG_ENG']]
	if p.get('ISO3'):
		p['COUNTRY'] = countries.names(p['ISO3'])
	return p


def find_admin_units(text, level=1, country=None, limit=20):
	"""Administrative units of FAO GAUL 2025 of LEVEL (1: regions, states, provinces...; 2: provinces, districts,
	municipalities...) whose name contains TEXT, in any case and with or without accents, in COUNTRY (ISO3 code) if
	given: [{GAUL1_CODE or GAUL2_CODE, its name, the names of the country and of the first level, ISO3_CODE, DISP_EN (the
	full name), level}]. LEVEL 3: the municipalities of Spain, of the Instituto Geográfico Nacional, without Earth Engine
	(monitoreo.municipalities.find: [{ADMIN3_CODE, NAME, PROVINCE, REGION, ISO3_CODE, DISP_EN, level}]; the code of the
	INE too). When no name contains TEXT, the closest names (a typo), each with closest: True."""
	level = int(level)
	if level == 3:
		from . import municipalities
		if country and str(country).strip().upper() != municipalities.COUNTRY:
			raise ValueError('level 3 is the municipalities of Spain (country ESP); other countries have levels 1 and 2')
		return municipalities.find(text, limit=limit)
	if level not in GAUL:
		raise ValueError('level is 1 (regions, states, provinces...), 2 (provinces, districts, municipalities...) or '
		                 '3 (the municipalities of Spain)')
	fc = ee.FeatureCollection(GAUL[level])
	if country:
		fc = fc.filter(ee.Filter.eq('ISO3_CODE', str(country).strip().upper()))

	def rows(found, n):
		found = found.limit(int(n)).map(lambda x: ee.Feature(None, x.toDictionary(GAUL_FIELDS[level])))
		return [dict(x['properties'], level=level) for x in found.getInfo()['features']]
	return _found(fc, [f'GAUL{level}_NAME'], text, limit, rows)


def is_sea(region):
	"""Whether the region REGION (a dictionary, see region) is a sea (sea or sea_at) or within one."""
	if not isinstance(region, dict):
		return False
	return region.get('sea') is not None or region.get('sea_at') is not None or is_sea(region.get('within'))


def find_seas(text, limit=20):
	"""The sea areas of the IHO (Marine Regions, see monitoreo.seas) whose name contains TEXT, in any case and with or
	without accents (or whose MRGID begins with it), without Earth Engine: [{MRGID, NAME, AREA_KM2, BOUNDS}], the very
	name first, and the whole Mediterranean Sea (1905, seas.GROUPS: its sea areas as one region, PARTS). Use the MRGID
	or the name as {"sea": 3324} or {"sea": "Alboran Sea"}."""
	from . import seas
	return seas.find(text, limit=limit)


# Ecoregions --------------------------------------------------------------------------------------------------------

def ecoregions(geom):
	"""Ecoregions that intersect GEOM (ee.Geometry), as an ee.FeatureCollection."""
	return ee.FeatureCollection(ECOREGIONS).filterBounds(geom)


def ecoregion_info(eco):
	"""[{ECO_ID, ECO_NAME, BIOME_NAME, REALM}] of the ecoregions of the collection ECO."""
	return eco.select(ECO_FIELDS).map(lambda f: ee.Feature(None, f.toDictionary())).getInfo()['features']


def ecoregion_bounds(eco, crs, max_error):
	"""(xmin, ymin, xmax, ymax) of the union of the ecoregions ECO in CRS."""
	ring = eco.geometry(max_error).bounds(max_error, crs).getInfo()['coordinates'][0]
	xs, ys = [p[0] for p in ring], [p[1] for p in ring]
	return min(xs), min(ys), max(xs), max(ys)


def save_ecoregions(eco, path, max_error):
	"""Write the ecoregions ECO, simplified by MAX_ERROR metres, to a GeoPackage (EPSG:4326)."""
	ogr = _ogr()
	fc = eco.select(ECO_FIELDS).map(lambda f: f.simplify(max_error)).getInfo()
	drv = ogr.GetDriverByName('GPKG')
	ds = drv.CreateDataSource(path)
	lyr = ds.CreateLayer('ecoregions', wgs84(), ogr.wkbMultiPolygon)
	lyr.CreateField(ogr.FieldDefn('ECO_ID', ogr.OFTInteger))
	for name in ECO_FIELDS[1:]:
		lyr.CreateField(ogr.FieldDefn(name, ogr.OFTString))
	for f in fc['features']:
		feat = ogr.Feature(lyr.GetLayerDefn())
		for name in ECO_FIELDS:
			feat.SetField(name, f['properties'].get(name))
		g = ogr.CreateGeometryFromJson(json.dumps(f['geometry']))
		feat.SetGeometry(_polygons(g, ogr))
		lyr.CreateFeature(feat)
	ds = None


# the vector files that MonitorEO writes (the perimeter of the burned area of burn_severity): their driver of OGR by
# their extension
VECTOR_DRIVERS = {'.gpkg': 'GPKG', '.geojson': 'GeoJSON', '.shp': 'ESRI Shapefile'}


def vector_driver(path):
	"""The driver of OGR of the vector file PATH, by its extension (see VECTOR_DRIVERS)."""
	ext = os.path.splitext(str(path))[1].lower()
	if ext not in VECTOR_DRIVERS:
		raise ValueError(f"write the polygons to a file {', '.join(VECTOR_DRIVERS)}, not {os.path.basename(str(path))}")
	return VECTOR_DRIVERS[ext]


def save_polygons(rows, path, layer, types):
	"""Write ROWS ([{field: value, ..., 'geometry': a GeoJSON geometry in EPSG:4326}]) to the vector file PATH (its
	format by its extension, see vector_driver) as the layer LAYER of MultiPolygons in EPSG:4326, valid (OGR MakeValid:
	the polygons joined by a corner become two), with the fields TYPES ({name: str, int, 'int64' or float}: 'int64'
	for integers beyond 32 bits, as the HYBAS_ID of HydroBASINS). A row without
	polygons is written without geometry. Returns PATH."""
	ogr = _ogr()
	drv = ogr.GetDriverByName(vector_driver(path))
	if os.path.exists(path):
		drv.DeleteDataSource(path)
	ds = drv.CreateDataSource(path)
	lyr = ds.CreateLayer(layer, wgs84(), ogr.wkbMultiPolygon)
	kinds = {str: ogr.OFTString, int: ogr.OFTInteger, 'int64': ogr.OFTInteger64, float: ogr.OFTReal}
	for name, kind in types.items():
		lyr.CreateField(ogr.FieldDefn(name, kinds[kind]))
	for r in rows:
		feat = ogr.Feature(lyr.GetLayerDefn())
		for name, kind in types.items():
			if r.get(name) is not None:
				feat.SetField(name, int(r[name]) if kind == 'int64' else kind(r[name]))
		g = r.get('geometry')
		if g and g.get('coordinates'):
			geom = ogr.CreateGeometryFromJson(json.dumps(g))
			if not geom.IsValid():
				geom = geom.MakeValid()
			feat.SetGeometry(_polygons(geom, ogr))
		lyr.CreateFeature(feat)
	ds = None
	return path


def _polygons(g, ogr):
	"""MultiPolygon of the polygons of G (a simplified geometry can be a collection with lines or points too)."""
	if ogr.GT_Flatten(g.GetGeometryType()) != ogr.wkbGeometryCollection:
		return ogr.ForceToMultiPolygon(g)
	out = ogr.Geometry(ogr.wkbMultiPolygon)
	for i in range(g.GetGeometryCount()):
		part = g.GetGeometryRef(i)
		if ogr.GT_Flatten(part.GetGeometryType()) in (ogr.wkbPolygon, ogr.wkbMultiPolygon):
			part = ogr.ForceToMultiPolygon(part)
			for j in range(part.GetGeometryCount()):
				out.AddGeometry(part.GetGeometryRef(j))
	return out
