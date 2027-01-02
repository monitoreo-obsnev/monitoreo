"""Official perimeters as regions (see areas.region): the observed event of a rapid mapping activation of the Copernicus
Emergency Management Service (EMS), a burnt area of the European Forest Fire Information System (EFFIS), a layer of a
Web Feature Service (e.g. the burnt areas of ICNF, in Portugal) or a vector file on the web (e.g. the fire perimeters
of REDIAM, in Andalusia):

    {"ems": "EMSR375"}                          the burnt (flooded...) area of each area of interest (AOI) of the
                                                activation: that of its grading product or, without one, of its last
                                                delineation; aoi (its number), product ("delineation" or "grading")
                                                and monitoring (its number, 0 the first product) choose others
    {"effis_id": 17545}                         a burnt area of EFFIS (2000 to today; find_burnt_areas finds them)
    {"wfs": URL, "layer": "BDG:ardida_2022"}    the features of a layer of a WFS; cql_filter (sent to the server, as
                                                GeoServer understands it), filter (an OGR SQL condition on its fields,
                                                applied here), name_field and dissolve (one feature) optional
    {"url": URL}                                a vector file on the web (GeoJSON, GeoPackage, KML, a zipped
                                                shapefile...); layer, filter, name_field and dissolve optional

They are downloaded once to FOLDER (~/MonitorEO/perimeters, or that of MONITOREO_OUTPUT), with a note of where each
file comes from, and read with GDAL (osgeo). The answers of the services are kept CACHE_DAYS days, and the products of
EMS (each version of each has its own name) for ever. Their polygons go to Earth Engine simplified by MAX_ERROR metres.
The results cite their sources (credits): EMS as its citation guidelines ask, EFFIS by San-Miguel-Ayanz et al.
(2012), the others by their URL.

What the services answer is data: nothing of it is run, and only their polygons, names, dates and areas are read.
"""

import contextlib
import datetime as dt
import hashlib
import json
import os
import re

EMS_API = 'https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/'
EMS_PAGE = 'https://mapping.emergency.copernicus.eu/activations/{code}/'
EFFIS_API = 'https://api.effis.emergency.copernicus.eu/rest/2/burntareas/current/'
EFFIS_WFS = 'https://maps.effis.emergency.copernicus.eu/effis'
EFFIS_LAYER = 'ms:modis.ba.poly'
EFFIS_PAGE = 'https://forest-fire.emergency.copernicus.eu/'
EFFIS_CREDIT = ('Burnt areas of the European Forest Fire Information System (EFFIS), Copernicus Emergency Management '
                f'Service: {EFFIS_PAGE}')
# The countries of EFFIS: its codes (those of ISO 3166-1 alpha-2, but EL, UK and KS) by their ISO3 code
EFFIS_COUNTRIES = dict(x.split(':') for x in (
	'ALB:AL AUT:AT BEL:BE BGR:BG BIH:BA CHE:CH CYP:CY CZE:CZ DEU:DE DNK:DK DZA:DZ EGY:EG ESP:ES EST:EE FIN:FI FRA:FR '
	'GBR:UK GEO:GE GRC:EL HRV:HR HUN:HU IRL:IE ISR:IL ITA:IT JOR:JO LBN:LB LBY:LY LTU:LT LVA:LV MAR:MA MDA:MD MKD:MK '
	'MLT:MT MNE:ME NLD:NL NOR:NO POL:PL PRT:PT PSE:PS ROU:RO RUS:RU SRB:RS SVK:SK SVN:SI SWE:SE SYR:SY TUN:TN TUR:TR '
	'UKR:UA XKX:KS').split())
# The service of EFFIS that takes a place (its WFS) has the burnt areas from PLACE_SINCE; the one that only takes a country,
# those from FIRST_YEAR
FIRST_YEAR, PLACE_SINCE = 2000, 2016
# Where each country has the burnt areas of EFFIS before PLACE_SINCE: one or more boxes (west, south, east, north) around the 20,913
# of them (those of its REST service, read on 2027-01-02), 0.2 degrees wider, so that a search by place asks only for the
# countries that may have them. EG, GE, MD, MT, RU and UA have none.
EARLY_BOXES = {c: [tuple(map(float, b.split(','))) for b in boxes] for c, *boxes in (x.split() for x in '''
AL 19.1,39.4,21.3,42.8
AT 11.4,46.3,17.2,49
BA 15.5,42.3,19.7,45.3
BE 4.2,50.2,6.5,51.7
BG 22.1,41.1,28.8,44.4
CH 7.4,45.9,9.3,46.6
CY 32.1,34.4,33.9,35.5
CZ 12.4,48.8,18.9,51.1
DE 8.2,48.4,13.4,53.1
DK 8.4,54.5,12.6,56.6
DZ -2.4,33.7,8.9,37.3
EE 22.4,57.4,28.2,59.7
EL 19.5,34.7,28.4,41.6
ES -18.2,27.6,-15.3,29 -9.5,35.8,4.2,44
FI 21.9,60.6,30.5,67.7
FR 55.1,-21.4,55.7,-20.8 -4.2,41.2,9.8,49.9
HR 13.5,42.2,19.3,46.1
HU 16.4,45.6,22.4,48.7
IE -10.6,51.6,-6,55.5
IL 34.3,31.1,36.1,33.5
IT 6.9,36.4,18.1,46.7
JO 35.3,29.9,38.3,33
KS 19.9,41.6,22,43.3
LB 35.2,33.3,36.6,34.9
LT 21.1,53.7,26.8,56.6
LV 21.1,55.7,28.3,58.2
LY 20.9,32.5,22,33.2
MA -9.9,29.9,-1.5,36.1
ME 18.2,41.7,20.4,43.6
MK 20.3,40.6,23.2,42.6
NL 4.4,51.8,6.2,53
NO 8.4,63.5,10.9,64.7 4.8,58.1,8.6,60.6
PL 14.1,49,24.3,54.6
PS 35.3,31.6,35.8,32.5
PT -17.5,32.4,-16.6,33.1 -9.7,36.8,-6,42.4
RO 20.8,43.4,29.9,48.2
RS 18.7,42,23.1,46.3
SE 11.8,56.3,23.6,67.8
SI 13.5,45.3,14.7,46.7
SK 17.1,47.9,22.4,49.6
SY 35.6,32.4,39,37.2
TN 8.1,34.5,11.5,37.6
TR 25.5,35.6,45,41.9
UK -8.2,50.3,-0.4,58.8
'''.strip().splitlines())}
EFFIS_CODES = {'GR': 'EL', 'GB': 'UK', 'XK': 'KS'}  # the two-letter codes of ISO that EFFIS writes otherwise
KEYS = ('ems', 'effis_id', 'wfs', 'url')
OPTIONS = {'ems': ('aoi', 'product', 'monitoring'), 'effis_id': (),
           'wfs': ('layer', 'cql_filter', 'filter', 'name_field', 'dissolve'),
           'url': ('layer', 'filter', 'name_field', 'dissolve')}
PRODUCTS = {'del': 'DEL', 'delineation': 'DEL', 'gra': 'GRA', 'grading': 'GRA'}
PRODUCT_NAMES = {'DEL': 'Delineation Map', 'GRA': 'Grading Map'}  # as the citation guidelines of EMS name them
EMS_CODE = re.compile(r'^EMSR\d{2,4}$')
# The vector packages of the activations before the dashboard of EMS (2023), linked from their page
EMS_ZIP = re.compile(r'https://[^"\s]+/(EMSR\d+)_AOI(\d+)_(DEL|GRA)_(PRODUCT|MONIT(\d+))_r(\d+)_RTP\d+_v(\d+)'
                     r'_vector\.zip')
DRIVERS = ['GeoJSON', 'GPKG', 'ESRI Shapefile', 'KML', 'LIBKML', 'GML', 'FlatGeobuf', 'OpenFileGDB', 'GPX', 'MapInfo File']
VECTOR_FILES = ('.geojson', '.json', '.gpkg', '.shp', '.kml', '.gml', '.fgb', '.gdb', '.gpx', '.tab')
MAX_ERROR = 5  # metres: simplification of the polygons sent to Earth Engine
CACHE_DAYS = 7
MAX_BYTES = 500 * 2 ** 20  # the biggest download
TIMEOUT = 120
FOLDER = os.path.join(os.path.expanduser(os.environ.get('MONITOREO_OUTPUT') or '~/MonitorEO'), 'perimeters')

_memo = {}  # {spec as JSON: [{'name', 'geometry'}]}
_credits = {}  # {spec as JSON: [credit lines]}
_names = {}  # {spec as JSON: the text of the region}


# Checks, without the network ---------------------------------------------------------------------------------------

def _ids(v):
	ids = v if isinstance(v, (list, tuple)) else [v]
	try:
		out = [int(x) for x in ids]
	except (TypeError, ValueError):
		out = []
	if not out or any(str(x).strip() != str(i) for x, i in zip(ids, out)) or any(i <= 0 for i in out):
		raise ValueError('effis_id is the id of a burnt area of EFFIS (a whole number), or a list of them: '
		                 'find_burnt_areas finds them')
	return out


def ems_code(v):
	code = str(v or '').strip().upper()
	if not EMS_CODE.match(code):
		raise ValueError(f'ems is the code of a rapid mapping activation of Copernicus EMS, e.g. "EMSR375", not {v!r}')
	return code


def product(v):
	if v in (None, ''):
		return None
	p = PRODUCTS.get(str(v).strip().lower())
	if not p:
		raise ValueError(f'the product of ems is "delineation" or "grading", not {v!r}')
	return p


def _whole(v, what):
	if v in (None, ''):
		return None
	try:
		n = int(v)
	except (TypeError, ValueError):
		n = -1
	if n < 0 or str(v).strip() != str(n):
		raise ValueError(f'{what} is a whole number, not {v!r}')
	return n


def _web(v, key):
	if not isinstance(v, str) or not re.match(r'^https?://\S+$', v.strip()):
		raise ValueError(f'{key} is the address (http or https) of {"a WFS" if key == "wfs" else "a vector file"}, '
		                 f'not {v!r}')
	return v.strip()


def check(key, spec):
	"""Check the region SPEC of KEY (one of KEYS) without the network; else ValueError."""
	v = spec[key]
	if key == 'ems':
		ems_code(v)
		product(spec.get('product'))
		_whole(spec.get('aoi'), 'aoi')
		_whole(spec.get('monitoring'), 'monitoring')
	elif key == 'effis_id':
		_ids(v)
	else:
		_web(v, key)
		if key == 'wfs' and not str(spec.get('layer') or '').strip():
			raise ValueError('wfs takes layer, the name of the layer (typeName) of the WFS, as its GetCapabilities '
			                 'lists them')
	known = set(OPTIONS[key]) | {key, 'within'}
	other = sorted(k for k in spec if k not in known and spec[k] is not None)
	if other:
		raise ValueError(f"{key} takes {', '.join(OPTIONS[key]) or 'no other option'}, not {', '.join(other)}")
	return key


def _key(key, spec):
	return json.dumps({k: spec.get(k) for k in (key,) + OPTIONS[key] if spec.get(k) is not None}, sort_keys=True)


# Downloads ---------------------------------------------------------------------------------------------------------

def _agent():
	from . import __version__
	return {'User-Agent': f'MonitorEO/{__version__} (+https://github.com/monitoreo-obsnev/monitoreo)'}


def _path(url, params, ext):
	# the name of the copy on disk, not security
	h = hashlib.sha1(json.dumps([url, params or {}], sort_keys=True).encode(), usedforsecurity=False).hexdigest()[:16]
	name = re.sub(r'[^A-Za-z0-9._-]+', '_', os.path.basename(url.split('?')[0]) or 'data')[:60]
	if ext and not name.lower().endswith(ext):
		name += ext
	return os.path.join(FOLDER, f'{h}_{name}')


def _fresh(path, days):
	if not os.path.exists(path):
		return False
	if days is None:
		return True
	return (dt.datetime.now().timestamp() - os.path.getmtime(path)) < days * 86400


def download(url, params=None, ext='', days=CACHE_DAYS):
	"""The local copy of URL (with the query PARAMS) in FOLDER: downloaded unless a copy of less than DAYS days (any,
	with None) is there; if the download fails, an older copy, else ValueError. A note (the file + '.txt') says where
	it comes from and when."""
	import requests
	path = _path(url, params, ext)
	if _fresh(path, days):
		return path
	import tempfile
	os.makedirs(FOLDER, exist_ok=True)
	fd, tmp = tempfile.mkstemp(suffix='.part', dir=FOLDER)  # its own file: other processes may download it too
	try:
		with requests.get(url, params=params, headers=_agent(), timeout=TIMEOUT, stream=True) as r:
			r.raise_for_status()
			size = 0
			with os.fdopen(fd, 'wb') as f:
				for chunk in r.iter_content(1 << 20):
					size += len(chunk)
					if size > MAX_BYTES:
						raise ValueError(f'{url} is bigger than {MAX_BYTES // 2 ** 20} MB: download it yourself and '
						                 'use it as {"file": ...}')
					f.write(chunk)
			final = r.url
		os.replace(tmp, path)
		with open(path + '.txt', 'w', encoding='utf-8') as f:
			f.write(f'{final}\n{size} bytes, downloaded on {dt.datetime.now().isoformat(timespec="seconds")} by '
			        f'MonitorEO to use it as a region\n')
		return path
	except (requests.RequestException, OSError) as e:
		if os.path.exists(path):
			return path
		raise ValueError(f'cannot download {url}: {e}') from None
	finally:
		if os.path.exists(tmp):
			os.remove(tmp)


def _json(url, params=None, days=CACHE_DAYS):
	path = download(url, params, '.json', days)
	with open(path, 'rb') as f:
		text = f.read()
	try:
		return json.loads(text)
	except ValueError:
		with contextlib.suppress(OSError):  # another process may have removed it
			os.remove(path)  # closed: Windows does not remove an open file
		raise ValueError(f'{url} did not answer with JSON') from None


def _write(path, text):
	"""Write TEXT to PATH in FOLDER, whole or not at all: other processes may read it or write it at the same time. A
	file that has TEXT already is left as it is."""
	import tempfile

	def same():
		try:
			with open(path, encoding='utf-8') as f:
				return f.read() == text
		except (OSError, ValueError):
			return False
	if same():
		return
	tmp = None
	try:
		os.makedirs(FOLDER, exist_ok=True)
		fd, tmp = tempfile.mkstemp(suffix='.part', dir=FOLDER)
		with os.fdopen(fd, 'w', encoding='utf-8') as f:
			f.write(text)
		os.replace(tmp, path)
	except OSError as e:
		if not same():  # Windows does not replace a file that another process has open: that one may have written it
			raise ValueError(f'cannot write {path}: {e}') from None
	finally:
		if tmp and os.path.exists(tmp):
			os.remove(tmp)


# Reading polygons --------------------------------------------------------------------------------------------------

def _layer(ds, layer, path):
	names = [ds.GetLayer(i).GetName() for i in range(ds.GetLayerCount())]
	if not layer:
		return ds.GetLayer(0)
	if layer in names:
		return ds.GetLayerByName(layer)
	like = [n for n in names if str(layer).lower() in n.lower()]
	if len(like) == 1:
		return ds.GetLayerByName(like[0])
	raise ValueError(f"{os.path.basename(path)} has no layer {layer!r}: its layers are {', '.join(names)}")


def _polygons(g, ogr):
	"""The polygons of the OGR geometry G as a valid (Multi)Polygon in 2D (also those of the surfaces and curves of
	GML and of the collections), or None."""
	polys = (ogr.wkbPolygon, ogr.wkbMultiPolygon)
	g.FlattenTo2D()
	t = ogr.GT_Flatten(g.GetGeometryType())
	if t == ogr.wkbGeometryCollection:
		out = ogr.Geometry(ogr.wkbMultiPolygon)
		for k in range(g.GetGeometryCount()):
			p = _polygons(g.GetGeometryRef(k).Clone(), ogr)
			if p is not None:
				for q in ([p] if ogr.GT_Flatten(p.GetGeometryType()) == ogr.wkbPolygon else
				          [p.GetGeometryRef(j).Clone() for j in range(p.GetGeometryCount())]):
					out.AddGeometry(q)
		g = out if out.GetGeometryCount() else None
	elif t not in polys:  # the surfaces and curves of GML
		g = ogr.ForceToMultiPolygon(g)
		if g is None or ogr.GT_Flatten(g.GetGeometryType()) != ogr.wkbMultiPolygon or not g.GetGeometryCount():
			return None
	if g is not None and not g.IsValid():  # e.g. a ring that crosses itself: GEOS cannot join it
		g = g.MakeValid() if hasattr(g, 'MakeValid') else g.Buffer(0)
		if g is not None and ogr.GT_Flatten(g.GetGeometryType()) not in polys:
			return _polygons(g, ogr) if ogr.GT_Flatten(g.GetGeometryType()) == ogr.wkbGeometryCollection else None
	return g if g is not None and not g.IsEmpty() else None


def read(path, layer=None, where=None, name_field=None, dissolve=False, name=None):
	"""The polygons of the vector file PATH (also a zip, through /vsizip/), in EPSG:4326 and simplified by
	MAX_ERROR m: [{'name', 'geometry' (GeoJSON)}]; LAYER (its name, or a part of it), WHERE (an OGR SQL condition on
	its fields), NAME_FIELD (the field that names them; by default their field name, see areas.names_field;
	without it, NAME and their number), DISSOLVE (all of them as one feature, named NAME). ValueError without polygons."""
	from . import areas
	ogr, osr = areas._ogr(), areas._osr()
	from osgeo import gdal
	with open(path, 'rb') as f:
		zipped = f.read(4) == b'PK\x03\x04' and not path.lower().endswith(('.gpkg', '.kmz', '.xlsx'))
	def open_(p):
		try:
			return gdal.OpenEx(p, gdal.OF_VECTOR | gdal.OF_READONLY, allowed_drivers=DRIVERS)
		except RuntimeError:
			return None
	inside = '/vsizip/{' + os.path.abspath(path) + '}'  # with braces: also a zip without the extension .zip
	ds = open_(inside if zipped else path)
	if ds is None and zipped:  # a zip of one GeoJSON, GeoPackage...: the first file inside it that can be read
		for name in sorted(gdal.ReadDirRecursive(inside) or []):
			if name.lower().endswith(VECTOR_FILES):
				ds = open_(f'{inside}/{name}')
				if ds is not None:
					break
	if ds is None:
		raise ValueError(f'cannot read {os.path.basename(path)} as a vector file ({", ".join(DRIVERS)})')
	lyr = _layer(ds, layer, path)
	if where:
		try:
			lyr.SetAttributeFilter(where)
		except RuntimeError as e:
			fields = [lyr.GetLayerDefn().GetFieldDefn(i).GetName() for i in range(lyr.GetLayerDefn().GetFieldCount())]
			raise ValueError(f'filter {where!r}: {e}; the fields are {", ".join(fields)}') from None
	srs = lyr.GetSpatialRef()
	srs = srs.Clone() if srs is not None else areas.wgs84()
	srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
	defn = lyr.GetLayerDefn()
	if not name_field:
		name_field = areas.names_field(defn.GetFieldDefn(i).GetName() for i in range(defn.GetFieldCount()))
	out = []
	for i, feat in enumerate(lyr, 1):
		g = feat.GetGeometryRef()
		if g is None:
			continue
		g = _polygons(g.Clone(), ogr)
		if g is None:
			continue
		if name_field and feat.GetFieldIndex(name_field) < 0:
			raise ValueError(f'{os.path.basename(path)} has no field {name_field!r}')
		label = feat.GetField(name_field) if name_field else None
		out.append((g, str(label) if label not in (None, '') else f'{name or "Feature"} {i}'))
	if not out:
		raise ValueError(f'{os.path.basename(path)} has no polygons' + (f' with {where}' if where else ''))
	if dissolve:
		parts = ogr.Geometry(ogr.wkbMultiPolygon)
		for g, _ in out:
			for k in range(g.GetGeometryCount()) if ogr.GT_Flatten(g.GetGeometryType()) == ogr.wkbMultiPolygon \
					else [None]:
				parts.AddGeometry(g if k is None else g.GetGeometryRef(k))
		try:
			union = parts.UnionCascaded()
		except RuntimeError as e:
			raise ValueError(f'cannot join the polygons of {os.path.basename(path)}: {e}') from None
		out = [(union, name or out[0][1])]
	feats = []
	for g, label in out:
		utm = areas.srs_of(areas.utm_crs(g, srs))
		g = areas.transform(areas.transform(g, srs, utm).SimplifyPreserveTopology(MAX_ERROR), utm, areas.wgs84())
		if not g.IsEmpty():
			feats.append({'name': label, 'geometry': json.loads(g.ExportToJson())})
	return feats


# Copernicus EMS ----------------------------------------------------------------------------------------------------

def _ems_api(code):
	"""The products with an observed event of an activation of the dashboard of EMS (2023 on), or None:
	[{'aoi', 'aoi_name', 'type', 'monitoring', 'url' (GeoJSON), 'delivery'}], and the year of the activation."""
	try:
		d = _json(EMS_API, {'code': code})
	except ValueError:
		return None, None
	results = d.get('results') if isinstance(d, dict) else None
	act = next((r for r in results if isinstance(r, dict) and r.get('code') == code), None) \
		if isinstance(results, list) else None
	if not act:
		return None, None
	out = []
	for a in act.get('aois') if isinstance(act.get('aois'), list) else []:
		if not isinstance(a, dict):
			continue
		for p in a.get('products') if isinstance(a.get('products'), list) else []:
			if not isinstance(p, dict):
				continue
			layer = next((l.get('json') for l in p.get('layers') or [] if isinstance(l, dict)
			              and 'observedEventA' in str(l.get('name')) and str(l.get('json') or '').startswith('https://')),
			             None)
			if layer and p.get('type') in PRODUCT_NAMES:
				out.append({'aoi': int(a.get('number') or 0), 'aoi_name': a.get('name') or '', 'type': p['type'],
				            'monitoring': int(p.get('monitoringNumber') or 0), 'url': layer,
				            'delivery': str((p.get('version') if isinstance(p.get('version'), dict) else {})
				                            .get('deliveryTime') or '')})
	year = str(act.get('activationTime') or act.get('eventTime') or '')[:4]
	return out, year if year.isdigit() else None


def _ems_page(code):
	"""The same from the page of an activation before the dashboard: its vector packages (zip), the names of its AOIs
	and the year of its activation."""
	path = download(EMS_PAGE.format(code=code), None, '.html')
	with open(path, encoding='utf-8', errors='replace') as f:
		html = f.read()
	names = {int(n): t.strip() for n, t in re.findall(r'id="aoi-(\d+)-tab"[^>]*>\s*AOI\d+\s+([^<]+)<', html)}
	best = {}
	for m in EMS_ZIP.finditer(html):
		url, c, aoi, typ, _, mon, rel, ver = m.group(0), *m.groups()
		if c != code:
			continue
		k = (int(aoi), typ, int(mon or 0))
		order = (int(rel), int(ver))
		if k not in best or order > best[k][0]:
			best[k] = (order, url)
	out = [{'aoi': k[0], 'aoi_name': names.get(k[0], ''), 'type': k[1], 'monitoring': k[2], 'url': u, 'delivery': ''}
	       for k, (_, u) in best.items()]
	year = re.search(r'Activation time.*?\d{2}/\d{2}/(\d{4})', re.sub(r'<[^>]+>', ' ', html), re.S)
	return out, year.group(1) if year else None


def ems(code, aoi=None, product_=None, monitoring=None):
	"""The observed event of the activation CODE of EMS: a feature for each AOI (or that of AOI), from its grading
	product or, without one, its last delineation (PRODUCT_ and MONITORING choose another); and their credit
	lines."""
	code = ems_code(code)
	products, year = _ems_api(code)
	if not products:
		products, year = _ems_page(code)
	if not products:
		raise ValueError(f'{code} has no vector product with an observed event in Copernicus EMS (see '
		                 f'{EMS_PAGE.format(code=code)})')
	aois = sorted({p['aoi'] for p in products})
	if aoi is not None:
		if aoi not in aois:
			raise ValueError(f"{code} has no AOI {aoi} with an observed event: its AOIs are {', '.join(map(str, aois))}")
		aois = [aoi]
	feats, credits = [], []
	for n in aois:
		mine = [p for p in products if p['aoi'] == n]
		typ = product_ or ('GRA' if any(p['type'] == 'GRA' for p in mine) else 'DEL')
		mine = [p for p in mine if p['type'] == typ]
		if monitoring is not None:
			mine = [p for p in mine if p['monitoring'] == monitoring]
		if not mine:
			if aoi is None:  # the other AOIs may have it
				continue
			raise ValueError(f'{code} AOI{n:02d} has no {PRODUCT_NAMES[typ].lower()}'
			                 + (f' of monitoring {monitoring}' if monitoring is not None else ''))
		p = max(mine, key=lambda x: (x['monitoring'], x['delivery']))
		path = download(p['url'], None, '', None)
		layer = None if path.lower().endswith('.json') else 'observedEventA'
		label = f"{code} AOI{n:02d}{' ' + p['aoi_name'] if p['aoi_name'] else ''}: {PRODUCT_NAMES[typ]}" + \
			(f" (monitoring {p['monitoring']})" if p['monitoring'] else '')
		feats += read(path, layer, dissolve=True, name=label)
		credits.append(f"Copernicus Emergency Management Service (© {year + ' ' if year else ''}European Union), "
		               f"[{code}] {p['aoi_name'] + ' ' if p['aoi_name'] else ''}(AOI{n:02d}): {PRODUCT_NAMES[typ]}")
	if not feats:
		what = (PRODUCT_NAMES[product_].lower() if product_ else 'vector product') + \
			(f' of monitoring {monitoring}' if monitoring is not None else '')
		raise ValueError(f'{code} has no {what} with an observed event in Copernicus EMS')
	return feats, credits


# EFFIS -------------------------------------------------------------------------------------------------------------

def _effis_label(r):
	place = ', '.join(x for x in (r.get('commune'), r.get('province')) if x and x != 'N.A.')
	date = str(r.get('firedate') or '')[:10]
	area = r.get('area_ha')
	return f"EFFIS {r.get('id')}" + (f': {place}' if place else '') + (f', {date}' if date else '') + \
		(f', {area} ha' if area not in (None, '') else '')


def _effis_record(i):
	"""The burnt area of id I as EFFIS gives it (its properties and its shape), else ValueError."""
	r = _json(f'{EFFIS_API}{i}/', {'format': 'json'})
	if not isinstance(r, dict) or not r.get('shape'):
		raise ValueError(f'EFFIS has no burnt area {i} (find_burnt_areas finds them)')
	return r


def effis(ids):
	"""The burnt areas IDS of EFFIS, a feature each, and their credit line."""
	feats = []
	for i in _ids(ids):
		r = _effis_record(i)
		shape = r['shape']
		path = _path(f'{EFFIS_API}{i}/', {'format': 'json'}, '.json')[:-len('.json')] + '_shape.geojson'
		_write(path, json.dumps({'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'geometry': shape,
		                                                                    'properties': {}}]}))
		feats += read(path, dissolve=True, name=_effis_label(r))
	return feats, [EFFIS_CREDIT]


def effis_countries(region):
	"""The codes of EFFIS of REGION if it is only a country or a list of them ({"country": "ESP"}) and EFFIS has them
	all; else None."""
	if not isinstance(region, dict) or [k for k in region if region[k] is not None] != ['country']:
		return None
	v = region['country']
	codes = [EFFIS_COUNTRIES.get(str(c).strip().upper()) for c in (v if isinstance(v, (list, tuple)) else [v])]
	return codes if codes and all(codes) else None


def _effis_code(country):
	"""The code of EFFIS of COUNTRY (its two-letter or three-letter code), else ValueError."""
	c = str(country).strip().upper()
	code = EFFIS_COUNTRIES.get(c) or EFFIS_CODES.get(c, c)
	if not re.match(r'^[A-Z]{2}$', code):
		raise ValueError(f'country is the two-letter code of a country of EFFIS, e.g. "ES" or "PT", not {country!r}')
	return code


def _effis_filter(bounds, start, end, min_area_ha):
	"""The filter (OGC Filter Encoding 1.1) of the burnt areas of EFFIS in BOUNDS that began between START and END and
	burnt at least MIN_AREA_HA hectares."""
	w, s, e, n = bounds
	parts = []
	if start:
		parts.append(('GreaterThanOrEqualTo', 'FIREDATE', str(start)[:10]))
	if end:  # the whole day of END (FIREDATE has an hour)
		parts.append(('LessThan', 'FIREDATE', _day_after(end)))
	if min_area_ha:
		parts.append(('GreaterThanOrEqualTo', 'AREA_HA', int(float(min_area_ha))))
	return ('<Filter xmlns="http://www.opengis.net/ogc" xmlns:gml="http://www.opengis.net/gml"><And>'
	        + ''.join(f'<PropertyIs{op}><PropertyName>{field}</PropertyName><Literal>{v}</Literal></PropertyIs{op}>'
	                  for op, field, v in parts)
	        + f'<BBOX><gml:Envelope srsName="EPSG:4326"><gml:lowerCorner>{s} {w}</gml:lowerCorner>'
	          f'<gml:upperCorner>{n} {e}</gml:upperCorner></gml:Envelope></BBOX></And></Filter>')


def _day_after(date):
	return (dt.date.fromisoformat(str(date)[:10]) + dt.timedelta(days=1)).isoformat()


def _toucher(geometry):
	"""A function that says if a GeoJSON geometry touches GEOMETRY (another, in EPSG:4326). Its polygons, its lines and
	its points are prepared once each, for the thousands of burnt areas of a large region: Earth Engine gives the
	outline of a country as a collection with hundreds of loose lines and points."""
	from . import areas
	ogr = areas._ogr()
	parts = {'MultiPolygon': [], 'MultiLineString': [], 'MultiPoint': []}

	def add(g):
		t, c = g.get('type'), g.get('coordinates')
		if t == 'GeometryCollection':
			for x in g.get('geometries') or []:
				add(x)
		elif t in parts:
			parts[t] += c
		elif c:
			parts['MultiLineString' if t in ('LineString', 'LinearRing') else f'Multi{t}'].append(c)
	add(geometry)
	prepared = []
	for t, coords in parts.items():
		g = ogr.CreateGeometryFromJson(json.dumps({'type': t, 'coordinates': coords})) if coords else None
		if g is not None and t == 'MultiPolygon':
			g = _polygons(g, ogr)
		if g is not None and not g.IsEmpty():
			prepared.append(g.CreatePreparedGeometry())
	if not prepared:
		raise ValueError('the region has no geometry to search its burnt areas')

	def touches(other):
		o = ogr.CreateGeometryFromJson(json.dumps(other))
		return o is not None and any(p.Intersects(o) for p in prepared)
	return touches


def _in_box(shape, box):
	"""Whether the GeoJSON (Multi)Polygon SHAPE touches BOX (w, s, e, n), without GDAL: an edge of it crosses the box (or is inside
	it), or the box is inside it."""
	w, s, e, n = box

	def crosses(a, b):  # the segment from A to B, cut by each side of the box (Liang-Barsky)
		t0, t1, dx, dy = 0.0, 1.0, b[0] - a[0], b[1] - a[1]
		for p, q in ((-dx, a[0] - w), (dx, e - a[0]), (-dy, a[1] - s), (dy, n - a[1])):
			if p == 0:
				if q < 0:
					return False
			elif p < 0:
				t0 = max(t0, q / p)
			else:
				t1 = min(t1, q / p)
		return t0 <= t1

	def around(ring):  # whether the corner of the box is inside RING (even-odd rule)
		return sum((a[1] > s) != (b[1] > s) and w < a[0] + (s - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
		           for a, b in zip(ring, ring[1:])) % 2 == 1
	polygons = shape['coordinates'] if shape['type'] == 'MultiPolygon' else [shape['coordinates']]
	return any(any(crosses(a, b) for ring in rings for a, b in zip(ring, ring[1:])) or sum(map(around, rings)) % 2 == 1
	           for rings in polygons)


def _by_country(codes, start, end, min_area_ha, limit=None, days=1):
	"""The burnt areas of EFFIS in the countries of CODES (its codes) that began between START and END and burnt at least MIN_AREA_HA
	hectares, as its REST service gives them: the LIMIT largest, or all of them (None), by pages of PAGE."""
	params = {'format': 'json', 'ordering': '-area_ha' if limit else 'id', 'limit': int(limit or PAGE)}
	params['country' if len(codes) == 1 else 'country__in'] = ','.join(codes)
	if start:
		params['firedate__gte'] = str(start)[:10]
	if end:  # the whole day of END (firedate has an hour)
		params['firedate__lt'] = _day_after(end)
	if min_area_ha:
		params['area_ha__gte'] = int(float(min_area_ha))
	out = []
	while True:
		answer = _json(EFFIS_API, dict(params, offset=len(out)) if out else params, days=days)
		rows = answer.get('results') or []
		out += rows
		if limit or not rows or not answer.get('next'):
			return out


PAGE = 2000  # the burnt areas of each request of _by_country


def early_countries(bounds):
	"""The codes of the countries of EFFIS that may have burnt areas before PLACE_SINCE in BOUNDS (see EARLY_BOXES)."""
	w, s, e, n = bounds
	return [c for c, boxes in EARLY_BOXES.items() if any(w <= b[2] and e >= b[0] and s <= b[3] and n >= b[1] for b in boxes)]


def _early(bounds, start, end, min_area_ha):
	"""The burnt areas of EFFIS in BOUNDS before PLACE_SINCE, which its search by place does not have: those of the countries there
	(early_countries), each asked on its own, whose perimeter touches BOUNDS: [(its properties, its geometry)]. ValueError if
	EFFIS does not answer."""
	from concurrent.futures import ThreadPoolExecutor
	codes = early_countries(bounds)
	last = f'{PLACE_SINCE - 1}-12-31'
	with ThreadPoolExecutor(4) as pool:
		found = [r for rows in pool.map(lambda c: _by_country([c], start, min(str(end)[:10], last) if end else last, min_area_ha,
		                                                      days=CACHE_DAYS), codes) for r in rows]
	w, s, e, n = bounds
	out = []
	for r in found:
		shape, box = r.get('shape'), r.get('bbox')
		if not shape or (box and (box[0] > e or box[2] < w or box[1] > n or box[3] < s)):  # most of them: far away
			continue
		if _in_box(shape, bounds):
			out.append((r, shape))
	return out


def find_burnt_areas(bounds=None, geometry=None, country=None, start=None, end=None, min_area_ha=None, limit=50, notes=None):
	"""The burnt areas of EFFIS in BOUNDS ([w, s, e, n]; those that touch GEOMETRY, a GeoJSON geometry in EPSG:4326, if
	given) or in COUNTRY (its two-letter code, e.g. ES or PT, or a list of them), from 2000, that began between START and END
	(YYYY-MM-DD) and burnt at least MIN_AREA_HA hectares, the largest first, at most LIMIT: [{effis_id, firedate,
	finaldate (None by country and before 2016: EFFIS does not give it), area_ha, country, province, commune, lastupdate,
	region}]. The service of EFFIS that takes a place begins in 2016 (PLACE_SINCE): the earlier ones in BOUNDS are asked by
	country, and kept if their perimeter touches them. NOTES: a list that gets the texts of what could not be searched, {'text', 'since' (the
	first year searched)}."""
	notes = [] if notes is None else notes
	if start and int(str(start)[:4]) < FIRST_YEAR:
		notes.append({'since': FIRST_YEAR, 'text': f'EFFIS only has burnt areas since {FIRST_YEAR}: the earlier years were not searched; '
		                                          'look for them in another source (e.g. the regional or national inventory of fires)'})
	if bounds:
		w, s, e, n = [float(x) for x in bounds]
		# a map zoomed out goes beyond the world, which EFFIS answers with an error
		w, s, e, n = bounds = max(w, -180.0), max(s, -90.0), min(e, 180.0), min(n, 90.0)
		if w > e or s > n:
			return []
		found = []
		first = f'{PLACE_SINCE}-01-01'
		late = not end or str(end)[:10] >= first  # the period reaches the years of the search by place
		if not start or str(start)[:10] < first:
			try:
				found += _early(bounds, start, end, min_area_ha)
			except ValueError as err:
				if not late:  # nothing else to answer
					raise
				notes.append({'since': PLACE_SINCE, 'text': f'EFFIS did not answer for the years before {PLACE_SINCE} ({str(err)[:200]}): '
				                                           f'only the burnt areas since {PLACE_SINCE} were searched; try again later'})
		if late:
			params = {'service': 'WFS', 'request': 'GetFeature', 'version': '1.1.0', 'typename': EFFIS_LAYER,
			          'srsName': 'EPSG:4326', 'outputformat': 'geojson'}
			if start or end or min_area_ha:  # a WFS takes a bbox or a filter, not both
				params['filter'] = _effis_filter(bounds, start, end, min_area_ha)
			else:
				params['bbox'] = f'{s},{w},{n},{e},EPSG:4326'
			known = {int(r['id']) for r, _ in found}
			found += [(r, shape) for r, shape in (
				({k.lower(): v for k, v in (f.get('properties') or {}).items()}, f.get('geometry'))
				for f in _json(EFFIS_WFS, params, days=1).get('features') or []) if int(r.get('id')) not in known]
	elif country:
		codes = [_effis_code(c) for c in (country if isinstance(country, (list, tuple)) else [country])]
		found = [(r, None) for r in _by_country(codes, start, end, min_area_ha, limit)]
	else:
		raise ValueError('find_burnt_areas takes a region (its bounding box) or a country (e.g. "ES")')
	touches = _toucher(geometry) if bounds and geometry else None
	out = []
	for r, shape in found:
		date = str(r.get('firedate') or '')[:10]
		try:
			area = float(r.get('area_ha') or 0)
		except ValueError:
			area = 0
		if (start and date < str(start)[:10]) or (end and date > str(end)[:10]) or \
				(min_area_ha and area < float(min_area_ha)):
			continue
		if touches and shape and not touches(shape):  # last: it is what takes the time
			continue
		out.append(_row(r))
	out.sort(key=lambda x: -x['area_ha'])
	return out[:int(limit)]


def _row(r):
	"""The row of find_burnt_areas of the burnt area of properties R."""
	i = int(r.get('id'))
	try:
		area = float(r.get('area_ha') or 0)
	except ValueError:
		area = 0
	return {'effis_id': i, 'firedate': str(r.get('firedate') or '')[:10], 'finaldate': str(r.get('finaldate') or '')[:10] or None,
	        'area_ha': area, 'country': r.get('country'), 'province': r.get('province'),
	        'commune': r.get('commune'), 'lastupdate': str(r.get('lastupdate') or '')[:10] or None,
	        'region': {'effis_id': i}}


def burnt_areas_of(ids):
	"""The burnt areas IDS of EFFIS as the rows of find_burnt_areas, in their order and without GDAL, each with the 'bounds' of its
	perimeter ([w, s, e, n]); ValueError if EFFIS does not have one."""
	return [dict(_row(r), bounds=r.get('bbox')) for r in map(_effis_record, _ids(ids))]


# WFS and files on the web ------------------------------------------------------------------------------------------

def wfs(url, layer, cql_filter=None, where=None, name_field=None, dissolve=False):
	"""The features of LAYER of the WFS at URL (GeoJSON in EPSG:4326 if the server gives it, else its GML), with the
	CQL_FILTER of the server and the OGR SQL condition WHERE; and their credit line."""
	url = _web(url, 'wfs')
	base = {'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature', 'typeNames': layer,
	        'srsName': 'EPSG:4326'}
	if cql_filter:
		base['CQL_FILTER'] = cql_filter
	path = None
	for fmt in ('application/json', None):
		params = dict(base, outputFormat=fmt) if fmt else base
		try:
			path = download(url, params, '.geojson' if fmt else '.gml')
		except ValueError:
			if fmt is None:
				raise
			continue
		with open(path, 'rb') as f:
			head = f.read(2048).lstrip()
		if fmt and head[:1] in (b'{', b'['):
			break
		if not fmt and b'ExceptionReport' not in head and b'ServiceException' not in head:
			break
		os.remove(path)
		path = None
	if path is None:
		raise ValueError(f'the WFS {url} gave no features of {layer}' + (f' with {cql_filter}' if cql_filter else ''))
	feats = read(path, None, where, name_field, dissolve, name=layer)
	return feats, [_static('wfs', {'wfs': url, 'layer': layer})]


def remote(url, layer=None, where=None, name_field=None, dissolve=False):
	"""The polygons of the vector file at URL; and their credit line."""
	url = _web(url, 'url')
	name = os.path.basename(url.split('?')[0]) or 'file'
	path = download(url, None, '', 30)
	feats = read(path, layer, where, name_field, dissolve, name=os.path.splitext(name)[0])
	return feats, [_static('url', {'url': url, 'layer': layer})]


# Regions -----------------------------------------------------------------------------------------------------------

# what needs GDAL in each of these regions, for the error when it is not installed
NEEDS_GDAL = {'ems': 'The observed event of Copernicus EMS (a region {"ems": ...})',
              'effis_id': 'The perimeter of a burnt area of EFFIS (a region {"effis_id": ...})',
              'wfs': 'The features of a WFS (a region {"wfs": ...})', 'url': 'A vector file on the web (a region {"url": ...})'}


def features(key, spec):
	"""The features of the region SPEC of KEY (see the docstring of the module): [{'name', 'geometry'}], fetched
	once per session."""
	check(key, spec)
	k = _key(key, spec)
	if k not in _memo:
		from . import areas
		areas.need_gdal(NEEDS_GDAL[key], areas.GDAL_INSTEAD_OF_PERIMETER)  # before downloading anything
		v = spec[key]
		if key == 'ems':
			feats, credits = ems(v, _whole(spec.get('aoi'), 'aoi'), product(spec.get('product')),
			                     _whole(spec.get('monitoring'), 'monitoring'))
		elif key == 'effis_id':
			feats, credits = effis(v)
		elif key == 'wfs':
			feats, credits = wfs(v, spec['layer'], spec.get('cql_filter'), spec.get('filter'), spec.get('name_field'),
			                     spec.get('dissolve'))
		else:
			feats, credits = remote(v, spec.get('layer'), spec.get('filter'), spec.get('name_field'),
			                        spec.get('dissolve'))
		_memo[k], _credits[k] = feats, credits
		_names[k] = '; '.join(f['name'] for f in feats[:5]) + (f' and {len(feats) - 5} more' if len(feats) > 5 else '')
	return _memo[k]


def _static(key, region):
	"""The credit line of a region of KEY that does not need its features (all but EMS, or EMS without them)."""
	if key == 'ems':
		return f'Copernicus Emergency Management Service (© European Union), [{ems_code(region[key])}]'
	if key == 'effis_id':
		return EFFIS_CREDIT
	if key == 'wfs':
		return f"Perimeters: layer {region.get('layer')} of the WFS {str(region[key]).split('?')[0]}"
	return f'Perimeters: {region[key]}' + (f", layer {region['layer']}" if region.get('layer') else '')


def credits(region):
	"""The credit lines of the perimeters of REGION (and of its within), [] for other regions. Only EMS needs the
	features (the year and the names of the AOIs, from the copies in FOLDER); without them (no network), a general
	line. Never fails."""
	if not isinstance(region, dict):
		return []
	out = []
	key = next((k for k in KEYS if region.get(k) is not None), None)
	if key == 'ems':
		try:
			features(key, region)
			out += _credits[_key(key, region)]
		except Exception:  # anything the answers of EMS or GDAL do: the general line
			try:
				out.append(_static(key, region))
			except ValueError:
				pass
	elif key:
		out.append(_static(key, region))
	if isinstance(region.get('within'), dict):
		out += [c for c in credits(region['within']) if c not in out]
	return out


def text(region):
	"""How REGION (one of KEYS) is named in the READMEs and reports: the names of its features if they were fetched in
	this session, else its definition."""
	key = next(k for k in KEYS if region.get(k) is not None)
	known = _names.get(_key(key, region))
	if key == 'ems':
		what = f"Copernicus EMS {str(region['ems']).upper()}" + (f", AOI{int(region['aoi']):02d}"
		                                                         if region.get('aoi') not in (None, '') else '')
		return f'{known} ({what}, observed event)' if known else f'Observed event of {what}'
	if key == 'effis_id':
		return f'{known} (burnt area of EFFIS)' if known else \
			'Burnt area of EFFIS ' + ', '.join(map(str, _ids(region['effis_id'])))
	if key == 'wfs':
		return f"Layer {region.get('layer')} of the WFS {region['wfs']}" + \
			(f" ({region['filter']})" if region.get('filter') else '') + \
			(f" (CQL: {region['cql_filter']})" if region.get('cql_filter') else '')
	return f"File {region['url']}" + (f", layer {region['layer']}" if region.get('layer') else '') + \
		(f" ({region['filter']})" if region.get('filter') else '')
