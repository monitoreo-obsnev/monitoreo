"""The municipalities of Spain, the administrative units of level 3 of MonitorEO (levels 1 and 2 are those of FAO GAUL
2025, see monitoreo.areas): their polygons, of the INSPIRE service of administrative units of the Instituto
Geográfico Nacional (IGN), in a public table of Earth Engine (ASSET), so that every tool computes with the same ones,
also the Earth Engine app, which cannot ask a WFS; and an index of their names in the package (INDEX: code, name,
province and autonomous community of each one), to find them without Earth Engine.

The table and the index are made from the WFS by its maintainers, again when the IGN updates its boundaries (every
three months; see the date of the index, DATE):

    python -m monitoreo.municipalities harvest DIR          # the polygons, from the WFS (GeoJSON files in DIR)
    python -m monitoreo.municipalities index DIR            # the index of the package, from them
    python -m monitoreo.municipalities upload DIR --project ee-ugr-default-project   # the table of Earth Engine
    python -m monitoreo.municipalities attribute --project ee-ugr-default-project    # its attribution, if lacking

Each municipality is identified by its code of the INE (5 digits: province and municipality, e.g. '18134' Monachil):
{"admin3": "18134"} as a region, or a list of them. The 81 shared lands (mancomunidades, facerías, parzonerías) and
the territories without a municipality (Gibraltar, the islands of the north of Africa...) of the service are left out.

Licence: CC BY 4.0 ign.es (the conditions of use of the IGN, Orden FOM/2807/2015): the results of a region of them
credit it (CREDIT). Every municipality of the table carries the source, citation, licence and modifications of the data
(attribution), which an export of Earth Engine keeps, and the asset those and a description (metadata)."""

import gzip
import json
import os
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

from . import tables

WFS = 'https://www.ign.es/wfs-inspire/unidades-administrativas'
ASSET = 'projects/ee-ugr-default-project/assets/monitoreo/municipalities_es'  # public: every account can read it
INDEX = os.path.join(os.path.dirname(__file__), 'municipalities.json.gz')
LEVEL = 3  # the administrative level of MonitorEO of the municipalities (1 and 2: FAO GAUL)
COUNTRY = 'ESP'
CREDIT = ('Municipalities of Spain: derived from the INSPIRE administrative units of the Instituto Geográfico Nacional '
          '(CC BY 4.0 ign.es)')
NS = ('xmlns(au,http://inspire.ec.europa.eu/schemas/au/4.0),xmlns(gn,http://inspire.ec.europa.eu/schemas/gn/4.0),'
      'xmlns(xlink,http://www.w3.org/1999/xlink)')
ORDER = 'https://inspire.ec.europa.eu/codelist/AdministrativeHierarchyLevel/{}Order'
CITATION = ('Instituto Geográfico Nacional (IGN). Unidades administrativas (INSPIRE), servicio WFS: '
            f'{WFS}. CC BY 4.0 ign.es')  # the attribution the conditions of use of the IGN ask for
SOURCE = 'https://www.ign.es/'  # the original data, and their current versions (Centro de Descargas del CNIG)
ISLAND = '{"island_at": [lon, lat]} (a point in it)'  # the region of a whole island, which no administrative unit may be
ISLAND_PROVINCES = ('07', '35', '38')  # Illes Balears, Las Palmas and Santa Cruz de Tenerife
PAGE = 250  # features of each request of the WFS
USER_AGENT = 'MonitorEO (monitoreo.municipalities)'


def _level_filter(order):
	return ('<fes:Filter xmlns:fes="http://www.opengis.net/fes/2.0" '
	        'xmlns:au="http://inspire.ec.europa.eu/schemas/au/4.0" xmlns:xlink="http://www.w3.org/1999/xlink">'
	        '<fes:PropertyIsEqualTo><fes:ValueReference>au:nationalLevel/@xlink:href</fes:ValueReference>'
	        f'<fes:Literal>{ORDER.format(order)}</fes:Literal></fes:PropertyIsEqualTo></fes:Filter>')


def _get(params, timeout=300, tries=4):
	"""The answer of the WFS to PARAMS, trying again (after 30 s, 60 s...) when the server fails (5xx, time-outs)."""
	import time
	url = WFS + '?' + urllib.parse.urlencode(params)
	req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
	for i in range(tries):
		try:
			with urllib.request.urlopen(req, timeout=timeout) as r:  # nosec B310: the URL of the IGN  # noqa: S310
				return json.load(r)
		except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
			if i == tries - 1 or (isinstance(e, urllib.error.HTTPError) and e.code < 500):
				raise
			time.sleep(30 * (i + 1))


def _features(order, progress=print, start=0, page_size=PAGE):
	"""The administrative units of the WFS of national level ORDER ('1st' to '4th'), page by page, from the unit
	START."""
	while True:
		page = _get({'SERVICE': 'WFS', 'VERSION': '2.0.0', 'REQUEST': 'GetFeature', 'TYPENAMES': 'au:AdministrativeUnit',
		             'NAMESPACES': NS, 'OUTPUTFORMAT': 'application/geo+json', 'SRSNAME': 'EPSG:4326',
		             'FILTER': _level_filter(order), 'COUNT': page_size, 'STARTINDEX': start})
		feats = page.get('features') or []
		yield from feats
		start += len(feats)
		if progress:
			progress(f'{order} order: {start} units')
		if len(feats) < page_size:
			return


def _name(feature):
	return (((((feature['properties'].get('name') or {}).get('GeographicalName') or {}).get('spelling') or {})
	         .get('SpellingOfName') or {}).get('text'))


def _round(coords, digits=6):
	if isinstance(coords, (int, float)):
		return round(coords, digits)
	return [_round(c, digits) for c in coords]


def is_municipality(code):
	"""Whether the national code CODE of the WFS ('34' + autonomous community + province + INE code, 11 digits) is of a
	municipality of the INE: its province is that of its INE code (not a shared land, whose code begins with 53) and it
	is not a territory without a municipality (autonomous community 20)."""
	return len(code) == 11 and code[4:6] == code[6:8] and code[2:4] != '20'


def harvest(folder, progress=print, start=0, page_size=PAGE):
	"""Download from the WFS the municipalities (with their polygons, in EPSG:4326, rounded to 6 decimals: 0.1 m) and
	the names of the provinces and autonomous communities, to FOLDER: municipalities.geojson (a feature per line:
	code, name, province, region, national_code) and units.json. From the unit START (of the 4th order of the WFS),
	the municipalities are added to those of FOLDER: to go on with a download that stopped."""
	os.makedirs(folder, exist_ok=True)
	units = os.path.join(folder, 'units.json')
	if start and os.path.exists(units):  # going on: the names of the download that stopped
		with open(units, encoding='utf-8') as fh:
			names = json.load(fh)
	else:
		names = {}
		for order in ('2nd', '3rd'):  # the autonomous communities and the provinces: their names
			for f in _features(order, progress):
				names[f['properties']['nationalCode']] = _name(f)
		with open(units, 'w', encoding='utf-8') as fh:
			json.dump(names, fh, ensure_ascii=False)
	n = 0
	with open(os.path.join(folder, 'municipalities.geojson'), 'a' if start else 'w', encoding='utf-8') as fh:
		for f in _features('4th', progress, start, page_size):
			code = f['properties']['nationalCode']
			if not is_municipality(code):
				continue
			props = {'code': code[6:], 'name': _name(f), 'national_code': code,
			         'province': names.get(f'34{code[2:6]}00000'), 'region': names.get(f'34{code[2:4]}0000000')}
			geom = dict(f['geometry'], coordinates=_round(f['geometry']['coordinates']))
			fh.write(json.dumps({'type': 'Feature', 'properties': props, 'geometry': geom}, ensure_ascii=False,
			                    separators=(',', ':')) + '\n')
			n += 1
	return n


def _rows(folder):
	with open(os.path.join(folder, 'municipalities.geojson'), encoding='utf-8') as fh:
		for line in fh:
			yield json.loads(line)


def make_index(folder, date):
	"""Write INDEX from the harvest of FOLDER, of DATE (YYYY-MM-DD, that of the data of the IGN): {'date', 'source',
	'asset', 'rows': [[code, name, province, region]]}, sorted by code."""
	rows = sorted([f['properties'][k] for k in ('code', 'name', 'province', 'region')] for f in _rows(folder))
	data = {'date': date, 'source': WFS, 'asset': ASSET, 'credit': CREDIT, 'rows': rows}
	with gzip.open(INDEX, 'wt', encoding='utf-8') as fh:
		json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
	return len(rows)


_index = None


def load():
	"""The index of the package (see make_index)."""
	global _index
	if _index is None:
		with gzip.open(INDEX, 'rt', encoding='utf-8') as fh:
			_index = json.load(fh)
	return _index


# the apostrophes typed in other ways (’ ‘ of iOS, macOS or a pasted text, ʼ, and ´ of the Spanish keyboards) as that
# of the names, "'": else "L’Hospitalet" would be "lhospitalet", not in "l'hospitalet de llobregat"
APOSTROPHES = str.maketrans(dict.fromkeys('\u2019\u2018\u02bc\u00b4', "'"))


def _plain(text):
	"""TEXT in lower case, without accents, with its apostrophes as "'" (APOSTROPHES), and the separators of the
	bilingual names ('/', '-') as spaces."""
	text = unicodedata.normalize('NFKD', str(text).translate(APOSTROPHES)).encode('ascii', 'ignore').decode('ascii')
	text = text.lower()
	return ' '.join(text.replace('/', ' ').replace('-', ' ').split())


def find(text, province=None, limit=20):
	"""The municipalities whose name contains TEXT (any case and accents; also a code of the INE), in PROVINCE (its
	name or its 2 digits) if given, those whose name begins with it first: [{'ADMIN3_CODE', 'NAME', 'PROVINCE',
	'REGION', 'ISO3_CODE', 'DISP_EN', 'level'}] (the very name first, then those that begin with it), without Earth
	Engine; when none contains it, the closest names (closest), each with 'closest': True."""
	t = _plain(text)
	prov = _plain(province) if province else None
	found = []
	for code, name, pname, region in load()['rows']:
		if prov and not (code[:2] == prov.zfill(2) if prov.isdigit() else prov in _plain(pname or '')):
			continue
		n = _plain(name)
		if t and t not in n and not code.startswith(t):
			continue
		found.append(((n != t, not n.startswith(t), n), code, name, pname, region))  # the very name first
	found.sort()
	rows = [{'ADMIN3_CODE': code, 'NAME': name, 'PROVINCE': pname, 'REGION': region, 'ISO3_CODE': COUNTRY,
	         'DISP_EN': f'{name} ({pname})', 'level': LEVEL} for _, code, name, pname, region in found[:int(limit)]]
	return rows or closest(text, province, limit)


def closest(text, province=None, limit=5, cutoff=0.75):
	"""When no name contains TEXT (a typo: «Monachill», «Sevila»...), the municipalities whose names are the
	closest to it (difflib, any case and accents), the closest first, at most LIMIT (and 5), each with 'closest': True,
	so that a tool can say they are suggestions; [] for a code or when none is close."""
	import difflib
	t = _plain(text)
	if not t or t.isdigit():
		return []
	prov = _plain(province) if province else None
	rows = [r for r in load()['rows']
	        if not prov or (r[0][:2] == prov.zfill(2) if prov.isdigit() else prov in _plain(r[2] or ''))]
	names = {}
	for r in rows:
		names.setdefault(_plain(r[1]), []).append(r)
	near = difflib.get_close_matches(t, list(names), n=min(int(limit), 5), cutoff=cutoff)
	return [{'ADMIN3_CODE': code, 'NAME': name, 'PROVINCE': pname, 'REGION': region, 'ISO3_CODE': COUNTRY,
	         'DISP_EN': f'{name} ({pname})', 'level': LEVEL, 'closest': True}
	        for n in near for code, name, pname, region in names[n]][:min(int(limit), 5)]


def island_hint(island=ISLAND):
	"""What to add to a search of an administrative unit that finds no name: islands are seldom units of their own."""
	return f'For a whole island, use the region {island}'


def level_hint(text, level, country=None, island=ISLAND):
	"""For a search of TEXT among the administrative units of LEVEL (1 or 2, FAO GAUL), of COUNTRY (ISO3) if given, that
	found none with it: where the municipalities of Spain that have it are, 'There is a municipality of Spain with that
	name: use level 3 (Isla Mayor, 41902)', from the index of the package (without Earth Engine); those of that very
	name or, if none, those that contain it (or the one of that code of the INE). It adds the region of a whole ISLAND
	when the name can be that of one: «La Gomera» is only in that of a municipality, San Sebastián de la Gomera, and
	Eivissa is a municipality of the island of its name; not for the very name of one of another province (Monachil), nor
	for a code. None if there are none, at level 3 or in another country."""
	if int(level) == LEVEL or (country and str(country).strip().upper() != COUNTRY):
		return None
	t = _plain(text)
	if not t or (t.isdigit() and len(t) != 5):
		return None
	rows = [(r, _plain(r[1])) for r in load()['rows']]
	same = [r for r, name in rows if t in (name, r[0])]
	found = same or [r for start in (True, False) for r, name in rows if t in name and name.startswith(t) is start]
	if not found:
		return None
	what = 'code' if t.isdigit() else 'name' if same else 'text in its name' if len(found) == 1 else 'text in their names'
	whole = '' if t.isdigit() or (same and not any(r[0].startswith(ISLAND_PROVINCES) for r in same)) else \
		'. ' + island_hint(island)
	if len(found) == 1:
		return (f'There is a municipality of Spain with that {what}: use level {LEVEL} ({found[0][1]}, {found[0][0]})'
		        + whole)
	shown = '; '.join(f'{r[1]} ({r[2]}), {r[0]}' for r in found[:3])
	return (f'There are {len(found)} municipalities of Spain with that {what}: use level {LEVEL} ({shown}'
	        + ('...)' if len(found) > 3 else ')') + whole)


def name_of(code):
	"""The name of the municipality of the INE code CODE, or None."""
	return next((r[1] for r in load()['rows'] if r[0] == str(code)), None)


def label(code):
	"""The name of the municipality of the INE code CODE ('18134' or 18134) with its province, as DISP_EN of find
	('Monachil (Granada)'), or None."""
	code = str(code).strip().zfill(5)
	return next((f'{r[1]} ({r[2]})' for r in load()['rows'] if r[0] == code), None)


TOLERANCE = 0.0001  # degrees (about 10 m, below the 40 m of uncertainty of the boundaries of the IGN)
MAX_AREA_CHANGE = 0.005  # of the area of a municipality: a smaller one (e.g. Llocnou de la Corona) is kept as it is
# what MonitorEO changed of the data of the IGN (the property modifications of every municipality of the table)
MODIFICATIONS = ('only the municipalities (the shared lands and the territories without a municipality left out); the '
                 f'polygons simplified with GDAL SimplifyPreserveTopology, {TOLERANCE} degrees (about 10 m), unless the '
                 f'area of the municipality would change by more than {MAX_AREA_CHANGE:.1%}; coordinates rounded to 6 '
                 'decimals; planar geometries in EPSG:4326')


def simplified(geometry, tolerance=TOLERANCE):
	"""The GeoJSON GEOMETRY simplified with TOLERANCE degrees, keeping its topology (GDAL and GEOS), rounded to 6
	decimals; as it is if GDAL is not there or if its area would change by more than MAX_AREA_CHANGE."""
	try:
		from osgeo import ogr
	except ImportError:
		return geometry
	g = ogr.CreateGeometryFromJson(json.dumps(geometry))
	s = g.SimplifyPreserveTopology(tolerance)
	if s is None or s.IsEmpty() or abs(s.GetArea() - g.GetArea()) > MAX_AREA_CHANGE * g.GetArea():
		return geometry
	out = json.loads(s.ExportToJson())
	return {'type': out['type'], 'coordinates': _round(out['coordinates'])}


def upload(folder, project, asset=ASSET, chunk=3_500_000, tolerance=TOLERANCE, progress=print):
	"""Upload the harvest of FOLDER to the Earth Engine table ASSET of PROJECT, public: in parts of at most CHUNK bytes
	of GeoJSON (a request to Earth Engine takes at most 10 MB), each exported to a table of its own, then all of them
	into ASSET, and the parts deleted. The polygons are simplified with TOLERANCE degrees (see simplified: about 10 m,
	a third of the bytes to send; their areas change by 0.01 % in the median, 0.14 % in 99 % of them). Uses the credentials given to ee.Initialize before (those of the owner of the
	project). Each municipality has the properties code, name, province, region, national_code and search (its name in
	lower case and without accents, see _plain: the Earth Engine app finds them with it) and those of its source,
	citation, licence and modifications (attribution), and the asset those and a description (metadata). Returns the
	state of the last export."""
	import time

	import ee
	parent = asset.rsplit('/', 1)[0]
	try:
		ee.data.getAsset(parent)
	except ee.EEException:
		ee.data.createAsset({'type': 'FOLDER'}, parent)
	parts, part, size = [], [], 0
	for f in _rows(folder):
		if tolerance:
			f = dict(f, geometry=simplified(f['geometry'], tolerance))
		text = json.dumps(f)
		if part and size + len(text) > chunk:
			parts.append(part)
			part, size = [], 0
		part.append(f)
		size += len(text)
	if part:
		parts.append(part)

	def wait(task):
		while task.status()['state'] in ('READY', 'RUNNING'):
			time.sleep(10)
		state = task.status()
		if state['state'] != 'COMPLETED':
			raise RuntimeError(f"{state.get('description')}: {state.get('state')} {state.get('error_message', '')}")

	ids, tasks = [], []
	for i, feats in enumerate(parts):  # every part at once, then their wait
		fc = ee.FeatureCollection([ee.Feature(ee.Geometry(f['geometry'], None, False),
		                                      dict(f['properties'], search=_plain(f['properties']['name']),
		                                           **attribution()))
		                           for f in feats])  # search: the name to find it in Earth Engine (the app)
		pid = f'{asset}_part{i:02d}'
		task = ee.batch.Export.table.toAsset(fc, f'municipalities_part{i:02d}', pid)
		task.start()
		ids.append(pid)
		tasks.append(task)
		if progress:
			progress(f'part {i + 1}/{len(parts)} started: {len(feats)} municipalities')
	for i, task in enumerate(tasks):
		wait(task)
		if progress:
			progress(f'part {i + 1}/{len(parts)} done')
	merged = ee.FeatureCollection([ee.FeatureCollection(p) for p in ids]).flatten()
	task = ee.batch.Export.table.toAsset(merged, 'municipalities_es', asset)
	task.start()
	wait(task)
	tables.set_metadata(ee, asset, metadata())
	for p in ids:
		ee.data.deleteAsset(p)
	return task.status()


def attribution():
	"""The properties of attribution of every municipality of the table (monitoreo.tables): an export of Earth Engine
	keeps them."""
	return tables.feature_properties(SOURCE, CITATION, MODIFICATIONS)


def metadata():
	"""The properties of the asset of the table: those of every municipality (attribution), its title, provider and a
	description."""
	description = (f'The municipalities of Spain of MonitorEO (https://github.com/monitoreo-obsnev/monitoreo), derived '
	               f'from: {CITATION} ({tables.LICENSE_URL}). Modified by MonitorEO: {MODIFICATIONS}. Original data and '
	               f'current versions: {SOURCE}.')
	return tables.asset_properties('Municipalities of Spain (IGN)', 'Instituto Geográfico Nacional (IGN)', description,
	                               attribution())


def attribute(asset=ASSET, progress=print, pause=10):
	"""Add the attribution to every municipality of the table ASSET that is already there, and the metadata to the
	asset, without its harvest (monitoreo.tables.attribute)."""
	return tables.attribute(asset, attribution(), metadata(), progress, pause)


def credentials(account):
	"""Credentials of Earth Engine of the Google ACCOUNT signed in with gcloud (gcloud auth login ACCOUNT), for the
	owner of the project to upload the table; renewed by gcloud when they expire (an upload can take more than the hour
	of a token)."""
	import datetime as dt
	import subprocess  # nosec B404: only gcloud, without a shell

	import google.oauth2.credentials

	def token(request=None, scopes=None):
		cmd = ['gcloud', 'auth', 'print-access-token', '--account', account]
		value = subprocess.check_output(cmd).decode().strip()  # nosec B603 B607: gcloud of the PATH, without a shell
		return value, dt.datetime.utcnow() + dt.timedelta(minutes=50)

	value, expiry = token()
	return google.oauth2.credentials.Credentials(value, expiry=expiry, refresh_handler=token)


def main(argv=None):
	import argparse
	import datetime as dt
	p = argparse.ArgumentParser(prog='python -m monitoreo.municipalities', description=__doc__.split('\n\n')[0])
	sub = p.add_subparsers(dest='cmd', required=True)
	s = sub.add_parser('harvest', help='the municipalities from the WFS of the IGN, to a folder')
	s.add_argument('folder')
	s.add_argument('--start', type=int, default=0, help='go on from this unit of the WFS (a download that stopped)')
	s.add_argument('--page', type=int, default=PAGE, help='units of each request (fewer if the server times out)')
	s = sub.add_parser('index', help='the index of the package, from a harvest')
	s.add_argument('folder')
	s.add_argument('--date', default=dt.date.today().isoformat(), help='the date of the data of the IGN')
	s = sub.add_parser('upload', help='the public table of Earth Engine, from a harvest')
	s.add_argument('folder')
	s.add_argument('--project', required=True)
	s.add_argument('--asset', default=ASSET)
	s.add_argument('--account', help='the Google account of gcloud that uploads it (default: that of earthengine)')
	s = sub.add_parser('attribute', help='the source, licence and modifications of the data in the table, if it lacks '
	                                     'them (without a harvest)')
	s.add_argument('--project', required=True)
	s.add_argument('--asset', default=ASSET)
	s.add_argument('--account', help='the Google account of gcloud that owns it (default: that of earthengine)')
	a = p.parse_args(argv)
	if a.cmd == 'harvest':
		print(harvest(a.folder, start=a.start, page_size=a.page), 'municipalities', flush=True)
	elif a.cmd == 'index':
		print(make_index(a.folder, a.date), 'municipalities in', INDEX)
	else:
		import ee
		ee.Initialize(credentials(a.account) if a.account else 'persistent', project=a.project)  # the saved ones
		print(upload(a.folder, a.project, a.asset) if a.cmd == 'upload' else attribute(a.asset))


if __name__ == '__main__':
	main()
