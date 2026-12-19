"""The depth to bedrock of Spain: the absolute depth to bedrock (BDTICM, in cm) of Shangguan et al. (2017),
SoilGrids250m of 2017-03-10 (ISRIC - World Soil Information, licence ODbL 1.0), clipped to three rectangles (BOXES: the
Iberian Peninsula, the Balearic Islands and the Canary Islands; the first takes in Portugal, Andorra and a strip of the
south of France; Ceuta and Melilla are left out), in a public image of Earth Engine (ASSET), so that every tool can
compute with it: none of the Earth Engine catalogs has a global depth to bedrock (only iSDAsoil, of Africa). Use it as
any image of Earth Engine (monitoreo.assets):

    image='projects/ee-ugr-default-project/assets/monitoreo/depth_to_bedrock_soilgrids2017_es', band='BDTICM', unit='cm'

e.g. as the depth to the root restricting layer of the InVEST model Annual Water Yield (band_scale=10 for mm). Its
pixel is that of the original GeoTIFF, 0.002083333 degree (1/480 rounded, about 250 m at the equator): the image is
the rectangles BOXES of that file, with the same values and grid, its pixels without data (-32768), and those between
the rectangles, masked.

Elsewhere, with an Earth Engine project of your own: clip the global file of ISRIC (SOURCE, 8.5 GB) to your area and
upload it as an image of your project (python -m monitoreo.bedrock clip DIR --bbox W S E N, then upload DIR/FILE
--bbox W S E N --project YOUR_PROJECT --bucket YOUR_BUCKET --asset projects/YOUR_PROJECT/assets/...; it stays
private and without properties: give it the attribution and licence of ISRIC, CITATION and LICENSE), or use the
clipped GeoTIFF as a local file.

The image is made by its maintainers, again if ISRIC publishes a new version of the file:

    python -m monitoreo.bedrock clip DIR                          # the three rectangles, read from ISRIC (GDAL)
    python -m monitoreo.bedrock upload DIR/BDTICM_M_250m_ll_*.tif --project ee-ugr-default-project --bucket BUCKET

clip reads only the rows of each rectangle from the file of ISRIC (HTTP ranges, with GDAL), without the whole file;
upload stages the clipped files in a bucket of Google Cloud Storage of the project (Earth Engine ingests only from
there), makes one image of them, and removes them once the image is made.

Licence: the Open Data Commons Open Database License (ODbL) 1.0, as the metadata of the file says (NOTICE): whoever
uses the image, or a work produced from it, in public must attribute it as the ODbL asks, keep its licence clear, and
offer under the ODbL any adapted version that they use in public (the clipped image is one: it is offered under the
ODbL); the original file, without the restrictions of an account of Earth Engine, is at SOURCE. Its asset carries the
citation, the licence and that notice (metadata); the Python package and the tools built on it (command line, MCP
server, assistant, R package, QGIS plugin) give them with every result that uses it (references and credits:
assets.cite), and the Earth Engine app shows its title and links the asset, whose description has them.

Citation: Shangguan, W., Hengl, T., Mendes de Jesus, J., Yuan, H., & Dai, Y. (2017). Mapping the global depth to
bedrock for land surface modeling. Journal of Advances in Modeling Earth Systems, 9(1), 65–88.
https://doi.org/10.1002/2016MS000686 (through ISRIC - WDC Soils)."""

import os
import time
import urllib.parse

ASSET = 'projects/ee-ugr-default-project/assets/monitoreo/depth_to_bedrock_soilgrids2017_es'  # public: every account
BAND = 'BDTICM'
UNIT = 'cm'
NODATA = -32768
FILE = 'BDTICM_M_250m_ll.tif'
SOURCE = f'https://files.isric.org/soilgrids/former/2017-03-10/data/{FILE}'
SIZE = 8_480_439_859  # bytes, as the listing of ISRIC gives them
SHA256 = 'b099653ece2716693f6dbfa02ec5fdea38763a7f1a0a875bbe2e77526980e136'  # pragma: allowlist secret (of checksum.sha256.txt of ISRIC)
# west, south, east, north (degrees) of each rectangle of the image
BOXES = {'peninsula': (-9.6, 35.9, 3.4, 43.9),  # Cabo da Roca, Tarifa, Cap de Creus, Estaca de Bares
         'balearics': (1.1, 38.6, 4.4, 40.1),  # Ibiza and Formentera to Menorca
         'canaries': (-18.2, 27.6, -13.3, 29.5)}  # El Hierro to Lanzarote and Alegranza
PIXEL = 0.0020833330000009018  # degrees, the pixel of the file of ISRIC as it stores it (1/480 rounded: 250 m)
ORIGIN = (-180.0, 83.99916720600001)  # its upper left corner (degrees)
SHAPE = (172800, 67200)  # its columns and rows: it ends at 179.99994 E and 55.99998 S
LICENSE = 'ODbL-1.0'  # the SPDX identifier
LICENSE_URL = 'https://opendatacommons.org/licenses/odbl/1-0/'
DATA_POLICY = 'http://isric.org/about/data-policy'  # the other constraints of the metadata of the file
DOI = '10.1002/2016MS000686'
CITATION = ('Shangguan, W., Hengl, T., Mendes de Jesus, J., Yuan, H., & Dai, Y. (2017). Mapping the global depth to '
            'bedrock for land surface modeling. Journal of Advances in Modeling Earth Systems, 9(1), 65–88.')
SOILGRIDS_DOI = '10.1371/journal.pone.0169748'
SOILGRIDS_CITATION = ('Hengl, T., Mendes de Jesus, J., Heuvelink, G. B. M., Ruiperez Gonzalez, M., Kilibarda, M., '
                      'Blagotić, A., Shangguan, W., Wright, M. N., Geng, X., Bauer-Marschallinger, B., Guevara, M. A., '
                      'Vargas, R., MacMillan, R. A., Batjes, N. H., Leenaars, J. G. B., Ribeiro, E., Wheeler, I., '
                      'Mantel, S., & Kempen, B. (2017). SoilGrids250m: Global gridded soil information based on '
                      'machine learning. PLOS ONE, 12(2), e0169748.')
# the use limitation of the metadata of the file (BDTICM_M_250m_ll.tif.xml), as ISRIC wrote it
NOTICE = ('Open Data Commons Open Database License (ODbL). This means that: You must attribute any public use of the '
          'database, or works produced from the database, in the manner specified in the ODbL. For any use or '
          'redistribution of the database, or works produced from it, you must make clear to others the license of '
          'the database and keep intact any notices on the original database. Share-Alike: If you publicly use any '
          'adapted version of this database, or works produced from an adapted database, you must also offer that '
          'adapted database under the ODbL. Keep open: If you redistribute SoilGrids geotifs, or an adapted version '
          'of it, then you may use technological measures that restrict the work (such as DRM) as long as you also '
          'redistribute a version without such measures.')
CREDIT = ('Depth to bedrock: SoilGrids250m 2017, BDTICM (Shangguan et al. 2017), ISRIC - World Soil Information, '
          f'licence ODbL 1.0 ({LICENSE_URL}); the original file: {SOURCE}')
MODIFICATIONS = ('clipped to three rectangles (west, south, east, north, degrees): '
                 + '; '.join(f'{k} {v}' for k, v in BOXES.items()) + ', none of the values '
                 'changed: the GeoTIFF of ISRIC ingested into Earth Engine with the same grid, its pixels '
                 f'of {NODATA} masked, and pyramids of the mean of the pixels for the coarser scales')
USER_AGENT = 'MonitorEO (monitoreo.bedrock)'
STAGE = 'monitoreo-ingest'  # the folder of the bucket where upload stages the file
CHUNK = 64 * 1024 * 1024  # bytes of each part of the upload to the bucket (a multiple of 256 KiB)


def references():
	"""The references of the image: [(id, {'citation', 'doi'})], the article of the depth to bedrock and that of
	SoilGrids250m."""
	return [(ASSET, {'citation': CITATION, 'doi': DOI}),
	        (f'{ASSET}#soilgrids', {'citation': SOILGRIDS_CITATION, 'doi': SOILGRIDS_DOI})]


def metadata():
	"""The properties of the asset: its title, provider, source, citation, licence (and the notice of the file),
	modifications and a description (Markdown, as the Code Editor shows it)."""
	description = ('Absolute depth to bedrock (cm) of Spain (the Iberian Peninsula, the Balearic and the Canary Islands, '
	               'three rectangles: see modifications), '
	               f'SoilGrids250m 2017 (BDTICM), of MonitorEO '
	               f'(https://github.com/monitoreo-obsnev/monitoreo). Citation: {CITATION} https://doi.org/{DOI} '
	               f'(through ISRIC - WDC Soils). Licence: ODbL 1.0 ({LICENSE_URL}). {NOTICE} Data policy of ISRIC: '
	               f'{DATA_POLICY}. Modified by MonitorEO: {MODIFICATIONS}. This adapted database is offered under '
	               f'the ODbL 1.0. The original file, without restrictions (as the ODbL asks of a copy behind an '
	               f'account), of the whole world: {SOURCE} (SHA-256 {SHA256}); clip it to another area with '
	               'python -m monitoreo.bedrock clip.')
	return {'title': 'Absolute depth to bedrock (cm) of Spain, SoilGrids250m 2017 (Shangguan et al. 2017)',
	        'provider': 'ISRIC - World Soil Information', 'source': SOURCE, 'citation': CITATION,
	        'doi': f'https://doi.org/{DOI}', 'license': LICENSE, 'license_url': LICENSE_URL, 'license_notice': NOTICE,
	        'modifications': f'modified by MonitorEO: {MODIFICATIONS}', 'unit': UNIT, 'source_sha256': SHA256,
	        'boxes': '; '.join(f"{k}: {','.join(str(v) for v in b)}" for k, b in BOXES.items()),
	        'description': description}


def window(bbox):
	"""(column, row, columns, rows) of the pixels of the file of ISRIC that cover BBOX (west, south, east, north)."""
	import math
	w, so, e, n = bbox
	east, south = ORIGIN[0] + SHAPE[0] * PIXEL, ORIGIN[1] - SHAPE[1] * PIXEL
	if not (ORIGIN[0] <= w < e <= east + 1e-6 and south - 1e-6 <= so < n <= ORIGIN[1]):
		raise ValueError(f'bbox {bbox}: give west, south, east, north in degrees, west < east and south < north, '
		                 f'within the file of ISRIC ({ORIGIN[0]}, {south:.5f}, {east:.5f}, {ORIGIN[1]:.5f})')
	c0 = math.floor((w - ORIGIN[0]) / PIXEL + 1e-6)
	r0 = math.floor((ORIGIN[1] - n) / PIXEL + 1e-6)
	c1 = math.ceil((e - ORIGIN[0]) / PIXEL - 1e-6)
	r1 = math.ceil((ORIGIN[1] - so) / PIXEL - 1e-6)
	c1, r1 = min(c1, SHAPE[0]), min(r1, SHAPE[1])
	return c0, r0, c1 - c0, r1 - r0


def check(path, bbox):
	"""Raise ValueError if the GeoTIFF at PATH is not the clip of the file of ISRIC to BBOX: its band (Int32, NoData
	-32768), CRS (EPSG:4326), pixel and corner."""
	from osgeo import gdal, osr
	try:
		ds = gdal.Open(path)
	except RuntimeError:  # with gdal.UseExceptions()
		ds = None
	if ds is None:
		raise ValueError(f'{path}: not a GeoTIFF')
	c0, r0, cols, rows = window(bbox)
	gt = ds.GetGeoTransform()
	band = ds.GetRasterBand(1)
	srs = osr.SpatialReference(wkt=ds.GetProjection())
	srs.AutoIdentifyEPSG()
	problems = []
	if (ds.RasterXSize, ds.RasterYSize) != (cols, rows):
		problems.append(f'{ds.RasterXSize} x {ds.RasterYSize} pixels, not {cols} x {rows}')
	if abs(gt[0] - (ORIGIN[0] + c0 * PIXEL)) > PIXEL / 100 or abs(gt[3] - (ORIGIN[1] - r0 * PIXEL)) > PIXEL / 100:
		problems.append(f'corner {gt[0]}, {gt[3]} not on the grid of ISRIC')
	if abs(gt[1] - PIXEL) > PIXEL / 1000 or abs(gt[5] + PIXEL) > PIXEL / 1000:
		problems.append(f'pixel {gt[1]}, {gt[5]}, not that of ISRIC ({PIXEL})')
	if srs.GetAuthorityCode(None) != '4326':
		problems.append('its CRS is not EPSG:4326')
	if gdal.GetDataTypeName(band.DataType) != 'Int32' or band.GetNoDataValue() != NODATA:
		problems.append(f'band {gdal.GetDataTypeName(band.DataType)} with NoData {band.GetNoDataValue()}, not Int32 '
		                f'with {NODATA}')
	if problems:
		raise ValueError(f"{path}: not the clip of {FILE} of ISRIC to {bbox}: {'; '.join(problems)}")


def clip_name(box):
	"""The file of the clip of the rectangle BOX (a name of BOXES)."""
	return FILE.replace('.tif', f'_{box}.tif')


def clip_all(folder):
	"""The clips of the rectangles BOXES in FOLDER (clip): their paths."""
	return [clip(folder, bbox, clip_name(box)) for box, bbox in BOXES.items()]


def box_of(path):
	"""The rectangle of BOXES of a clip made by clip_all, by its name, or None."""
	return next((b for k, b in BOXES.items() if os.path.basename(path) == clip_name(k)), None)


def clip(folder, bbox, name):
	"""The rectangle BBOX (west, south, east, north, degrees) of the GeoTIFF of ISRIC (SOURCE), on its grid and with its
	values, in FOLDER/NAME (GeoTIFF, deflate), checked. GDAL reads only the rows of BBOX over HTTP. Returns its path."""
	from osgeo import gdal
	os.makedirs(folder, exist_ok=True)
	path = os.path.join(folder, name)
	c0, r0, cols, rows = window(bbox)
	options = {'GDAL_HTTP_MERGE_CONSECUTIVE_RANGES': 'YES', 'GDAL_HTTP_MULTIRANGE': 'YES',
	           'GDAL_HTTP_MAX_RETRY': '8', 'GDAL_HTTP_RETRY_DELAY': '10', 'GDAL_DISABLE_READDIR_ON_OPEN': 'EMPTY_DIR',
	           'GDAL_HTTP_USERAGENT': USER_AGENT}
	before = {k: gdal.GetConfigOption(k) for k in options}  # gdal.config_options is not in GDAL 3.6
	for k, v in options.items():
		gdal.SetConfigOption(k, v)
	try:
		src = gdal.Open(f'/vsicurl/{SOURCE}')
		if src is None:
			raise RuntimeError(f'cannot read {SOURCE}')
		tmp = path + '.part'
		out = gdal.Translate(tmp, src, format='GTiff', srcWin=[c0, r0, cols, rows],
		                     creationOptions=['COMPRESS=DEFLATE', 'PREDICTOR=2', 'TILED=YES', 'BIGTIFF=IF_SAFER'])
		if out is None:
			raise RuntimeError(f'cannot clip {SOURCE}')
		out = None
	finally:
		for k, v in before.items():
			gdal.SetConfigOption(k, v)
	check(tmp, bbox)  # before it replaces a clip that was there
	os.replace(tmp, path)
	return path


def manifest(uris, asset=ASSET):
	"""The manifest of the ingestion of the GeoTIFFs at the URIS of Cloud Storage (gs://...) into the image ASSET: one
	tileset of all of them (the rectangles, on the same grid), mosaicked by Earth Engine; with the metadata of the image
	of Spain only if ASSET is it."""
	man = {'name': asset,
	        'tilesets': [{'id': 'bdticm', 'sources': [{'uris': [u]} for u in uris]}],
	        'bands': [{'id': BAND, 'tileset_id': 'bdticm', 'tileset_band_index': 0,
	                   'missing_data': {'values': [NODATA]}, 'pyramiding_policy': 'MEAN'}]}
	if asset == ASSET:
		man['properties'] = metadata()
	return man


def _request(session, method, url, retries=8, wait=10, **kw):
	"""A request of SESSION that is tried again after an error of the network, a 429 or a 5xx (as Cloud Storage
	asks), RETRIES times, waiting more each time; the last answer or error is that of the caller."""
	for attempt in range(retries + 1):
		try:
			r = session.request(method, url, timeout=600, allow_redirects=False, **kw)
		except Exception:  # noqa: BLE001 (the network)
			if attempt == retries:
				raise
			time.sleep(wait * (attempt + 1))
			continue
		if r.status_code in (429, 500, 502, 503, 504) and attempt < retries:
			time.sleep(wait * (attempt + 1))
			continue
		return r


def _stage(session, path, bucket, name, progress, wait=10):
	"""Upload the file at PATH to gs://BUCKET/NAME, a resumable upload of Cloud Storage in parts of CHUNK. The URI of
	the upload is kept in PATH.upload, so that an upload that stopped goes on from where it was (for a week, as Cloud
	Storage keeps it). Raises RuntimeError if the object is not of the size of the file."""
	size = os.path.getsize(path)
	keep = path + '.upload'
	where = None
	if os.path.exists(keep):
		with open(keep, encoding='utf-8') as f:
			where = f.read().strip() or None
	if where:  # where the upload that stopped is
		r = _request(session, 'PUT', where, wait=wait, headers={'Content-Range': f'bytes */{size}'})
		if r.status_code in (200, 201):
			sent = size
		elif r.status_code == 308:
			done = r.headers.get('Range')  # bytes=0-N
			sent = int(done.split('-')[1]) + 1 if done else 0
		else:  # expired (404, 410): a new one
			where = None
	if not where:
		url = (f'https://storage.googleapis.com/upload/storage/v1/b/{urllib.parse.quote(bucket, safe="")}/o?'
		       + urllib.parse.urlencode({'uploadType': 'resumable', 'name': name}))
		r = _request(session, 'POST', url, wait=wait,
		             headers={'X-Upload-Content-Type': 'image/tiff', 'X-Upload-Content-Length': str(size)})
		r.raise_for_status()
		where, sent = r.headers['Location'], 0
		with open(keep, 'w', encoding='utf-8') as f:
			f.write(where)
	with open(path, 'rb') as f:
		while sent < size:
			f.seek(sent)
			data = f.read(CHUNK)
			end = sent + len(data) - 1
			r = _request(session, 'PUT', where, wait=wait, data=data,
			             headers={'Content-Range': f'bytes {sent}-{end}/{size}'})
			if r.status_code in (200, 201):
				sent = size
			elif r.status_code == 308:
				done = r.headers.get('Range')  # bytes=0-N
				sent = int(done.split('-')[1]) + 1 if done else 0
			else:
				r.raise_for_status()
				raise RuntimeError(f'upload of {path}: answer {r.status_code}')
			if progress:
				progress(f'{sent / size:.0%} of {os.path.basename(path)} in gs://{bucket}/{name}')
	stored = r.json().get('size') if r.status_code in (200, 201) else None
	if stored is not None and int(stored) != size:
		raise RuntimeError(f'gs://{bucket}/{name} has {stored} bytes, not the {size} of {path}')
	os.remove(keep)


def _wait(ee, task, asset, progress, pause, retries=20):
	"""The final state of the task TASK of Earth Engine (COMPLETED, FAILED, CANCELLED), asking it every PAUSE seconds;
	an error of the network is asked again, up to RETRIES times in a row."""
	errors = 0
	while True:
		try:
			state = ee.data.getTaskStatus(task)[0]
			errors = 0
		except Exception:  # noqa: BLE001 (the network, during an ingestion of hours)
			errors += 1
			if errors > retries:
				raise
			time.sleep(pause)
			continue
		if state['state'] in ('COMPLETED', 'FAILED', 'CANCELLED'):
			return state
		if state['state'] == 'UNKNOWN':
			raise RuntimeError(f'ingestion of {asset}: Earth Engine does not know its task {task}')
		if progress:
			progress(f"ingestion of {asset}: {state['state']}")
		time.sleep(pause)


def upload(paths, project, bucket, asset=ASSET, credentials=None, progress=print, pause=30, bbox=None):
	"""Make the image ASSET of PROJECT from the clips of the GeoTIFF of ISRIC at PATHS (each checked first against
	its rectangle: BBOX for all of them, or by default that of BOXES of its name): staged in the BUCKET of Cloud Storage,
	ingested into Earth Engine, and removed from the bucket once the ingestion ended (completed or failed; an object
	that cannot be removed is said). Only the image of Spain of MonitorEO (ASSET, the default) gets its metadata and is
	made public; another image is left private and without properties (set them, and its access, yourself: an image
	made from the data of ISRIC must keep its attribution and licence). If ASSET is there, the objects of an upload
	that stopped are removed and, for the image of Spain, its metadata and its access are set; if its ingestion is
	running (an upload that stopped), it is waited for. CREDENTIALS: those of an owner of the project
	(default: those of earthengine authenticate, with the scope of Cloud Storage), given to ee.Initialize before.
	Returns the state of the ingestion, or None if the image was there."""
	import ee
	from google.auth.transport.requests import AuthorizedSession

	from . import tables

	def exists(p):
		try:
			ee.data.getAsset(p)
			return True
		except ee.EEException:
			return False

	import re

	ours = asset == ASSET
	say = progress or print  # what the user has to do, also without progress
	session = AuthorizedSession(credentials or ee.data.get_persistent_credentials())
	if isinstance(paths, str):
		paths = [paths]
	names = [f"{STAGE}/{asset.rsplit('/', 1)[1]}/{os.path.basename(p)}" for p in paths]

	def remove():
		left = []
		for name in names:
			try:
				r = _request(session, 'DELETE', f'https://storage.googleapis.com/storage/v1/b/'
				                                f'{urllib.parse.quote(bucket, safe="")}/o/{urllib.parse.quote(name, safe="")}')
				if r.status_code not in (200, 204, 404):
					left.append(f'{name} ({r.status_code})')
			except Exception as e:  # noqa: BLE001 - said below, the ingestion is what counts
				left.append(f'{name} ({e})')
		if left:
			say(f"not removed from gs://{bucket}, remove them yourself: {', '.join(left)}")

	if exists(asset):
		remove()
		if ours:
			tables.set_metadata(ee, asset, metadata())
		return None
	running = [t['id'] for t in ee.data.getTaskList()
	           if t.get('task_type') == 'INGEST_IMAGE' and t.get('state') in ('READY', 'RUNNING')
	           and re.search(re.escape(asset) + r'(?![\w./-])', t.get('description') or '')]
	if running:
		task = running[0]
	else:
		for p in paths:
			box = bbox or box_of(p)
			if box is None:
				raise ValueError(f'{p}: give its rectangle (bbox), or a clip of clip_all ({", ".join(BOXES)})')
			check(p, box)
		parent = asset.rsplit('/', 1)[0]
		if not exists(parent):
			ee.data.createAsset({'type': 'FOLDER'}, parent)
		for p, name in zip(paths, names):
			_stage(session, p, bucket, name, progress)
		task = ee.data.startIngestion(ee.data.newTaskId()[0],
		                              manifest([f'gs://{bucket}/{n}' for n in names], asset))['id']
	try:
		state = _wait(ee, task, asset, progress, pause)  # the objects are kept until the ingestion ends
	except Exception:
		say(f'the objects stay in gs://{bucket}/{STAGE} until the ingestion of {asset} ends: run upload again then, '
		    'and it removes them')
		raise
	remove()
	if state['state'] != 'COMPLETED':
		raise RuntimeError(f"ingestion of {asset}: {state['state']} {state.get('error_message', '')}")
	if ours:
		tables.set_metadata(ee, asset, metadata())
	return state


def main(argv=None):
	import argparse
	p = argparse.ArgumentParser(prog='python -m monitoreo.bedrock', description=__doc__.split('\n\n')[0])
	sub = p.add_subparsers(dest='cmd', required=True)
	s = sub.add_parser('clip', help='rectangles of the GeoTIFF of ISRIC to a folder, checked: BBOX, or the three of '
	                                 'Spain (BOXES)')
	s.add_argument('folder')
	s.add_argument('--bbox', type=float, nargs=4, metavar=('W', 'S', 'E', 'N'))
	s = sub.add_parser('upload', help='one image of Earth Engine from the clipped GeoTIFFs')
	s.add_argument('paths', nargs='+')
	s.add_argument('--bbox', type=float, nargs=4, metavar=('W', 'S', 'E', 'N'),
	               help='the rectangle of a clip of yours (default: those of BOXES, by the names of the files)')
	s.add_argument('--project', required=True)
	s.add_argument('--bucket', required=True, help='a bucket of Cloud Storage where the file is staged')
	s.add_argument('--asset', default=ASSET)
	s.add_argument('--account', help='the Google account of gcloud that uploads it (default: that of earthengine)')
	a = p.parse_args(argv)
	if a.cmd == 'clip':
		if a.bbox:
			print(clip(a.folder, tuple(a.bbox), FILE.replace('.tif', '_clip.tif')))
		else:
			print('\n'.join(clip_all(a.folder)))
	else:
		import ee

		from . import municipalities
		creds = municipalities.credentials(a.account) if a.account else None
		ee.Initialize(creds or 'persistent', project=a.project)
		print(upload(a.paths, a.project, a.bucket, a.asset, credentials=creds, bbox=tuple(a.bbox) if a.bbox else None))


if __name__ == '__main__':
	main()
