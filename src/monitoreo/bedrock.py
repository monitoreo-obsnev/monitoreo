"""The depth to bedrock of the world: the absolute depth to bedrock (BDTICM, in cm) of Shangguan et al. (2017),
SoilGrids250m of 2017-03-10 (ISRIC - World Soil Information, licence ODbL 1.0), in a public image of Earth Engine
(ASSET), so that every tool can compute with it: none of the Earth Engine catalogs has a global depth to bedrock (only
iSDAsoil, of Africa). Use it as any image of Earth Engine (monitoreo.assets):

    image='projects/ee-ugr-default-project/assets/monitoreo/depth_to_bedrock_soilgrids2017', band='BDTICM', unit='cm'

e.g. as the depth to the root restricting layer of the InVEST model Annual Water Yield (band_scale=10 for mm). Its
pixel is 1/480 degree (about 250 m at the equator), as the original GeoTIFF: the image is that file, with the same
values and grid, its pixels without data (-32768) masked.

The image is made by its maintainers, again if ISRIC publishes a new version of the file (its SHA-256 is SHA256):

    python -m monitoreo.bedrock download DIR                     # the GeoTIFF of ISRIC (8.5 GB), checked
    python -m monitoreo.bedrock upload DIR/BDTICM_M_250m_ll.tif --project ee-ugr-default-project --bucket BUCKET

upload stages the file in a bucket of Google Cloud Storage of the project (Earth Engine ingests only from there), and
removes it once the image is made.

Licence: the Open Data Commons Open Database License (ODbL) 1.0, as the metadata of the file says (NOTICE): whoever
uses the image, or a work produced from it, in public must attribute it as the ODbL asks, keep its licence clear, and
offer under the ODbL any adapted version that they use in public; the original file, without the restrictions of an
account of Earth Engine, is at SOURCE. Its asset carries the citation, the licence and that notice (metadata); the
Python package and the tools built on it (command line, MCP server, assistant, R package, QGIS plugin) give them with
every result that uses it (references and credits: assets.cite), and the Earth Engine app shows its title and links
the asset, whose description has them.

Citation: Shangguan, W., Hengl, T., Mendes de Jesus, J., Yuan, H., & Dai, Y. (2017). Mapping the global depth to
bedrock for land surface modeling. Journal of Advances in Modeling Earth Systems, 9(1), 65–88.
https://doi.org/10.1002/2016MS000686 (through ISRIC - WDC Soils)."""

import hashlib
import os
import time
import urllib.parse
import urllib.request

ASSET = 'projects/ee-ugr-default-project/assets/monitoreo/depth_to_bedrock_soilgrids2017'  # public: every account
BAND = 'BDTICM'
UNIT = 'cm'
NODATA = -32768
FILE = 'BDTICM_M_250m_ll.tif'
SOURCE = f'https://files.isric.org/soilgrids/former/2017-03-10/data/{FILE}'
SIZE = 8_480_439_859  # bytes, as the listing of ISRIC gives them
SHA256 = 'b099653ece2716693f6dbfa02ec5fdea38763a7f1a0a875bbe2e77526980e136'  # of checksum.sha256.txt of ISRIC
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
MODIFICATIONS = ('none of the values: the GeoTIFF of ISRIC ingested into Earth Engine with the same grid, its pixels '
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
	description = (f'Absolute depth to bedrock (cm), SoilGrids250m 2017 (BDTICM), of MonitorEO '
	               f'(https://github.com/monitoreo-obsnev/monitoreo). Citation: {CITATION} https://doi.org/{DOI} '
	               f'(through ISRIC - WDC Soils). Licence: ODbL 1.0 ({LICENSE_URL}). {NOTICE} Data policy of ISRIC: '
	               f'{DATA_POLICY}. Modified by MonitorEO: {MODIFICATIONS}. The original file, without restrictions '
	               f'(as the ODbL asks of a copy behind an account): {SOURCE} (SHA-256 {SHA256}).')
	return {'title': 'Absolute depth to bedrock (cm), SoilGrids250m 2017 (Shangguan et al. 2017)',
	        'provider': 'ISRIC - World Soil Information', 'source': SOURCE, 'citation': CITATION,
	        'doi': f'https://doi.org/{DOI}', 'license': LICENSE, 'license_url': LICENSE_URL, 'license_notice': NOTICE,
	        'modifications': f'modified by MonitorEO: {MODIFICATIONS}', 'unit': UNIT, 'sha256': SHA256,
	        'description': description}


def sha256(path, block=1 << 20):
	h = hashlib.sha256()
	with open(path, 'rb') as f:
		for chunk in iter(lambda: f.read(block), b''):
			h.update(chunk)
	return h.hexdigest()


def check(path):
	"""Raise ValueError if the file at PATH is not the GeoTIFF of ISRIC (its size and SHA-256)."""
	size = os.path.getsize(path)
	if size != SIZE:
		raise ValueError(f'{path}: {size} bytes, not the {SIZE} of {FILE} of ISRIC (run download again: it goes on '
		                 'from a download that stopped, and starts again from another file)')
	if sha256(path) != SHA256:
		raise ValueError(f'{path}: its SHA-256 is not that of {FILE} of ISRIC ({SHA256}): run download again')


def download(folder, progress=print):
	"""Download the GeoTIFF of ISRIC (SOURCE) to FOLDER, going on from what is there, and check it (a file that is not
	that of ISRIC is downloaded again). Returns its path."""
	os.makedirs(folder, exist_ok=True)
	path = os.path.join(folder, FILE)
	have = os.path.getsize(path) if os.path.exists(path) else 0
	if have > SIZE or (have == SIZE and sha256(path) != SHA256):
		os.remove(path)  # not the file of ISRIC: start again
		have = 0
	if have < SIZE:
		req = urllib.request.Request(SOURCE, headers={'User-Agent': USER_AGENT, 'Range': f'bytes={have}-'})
		with urllib.request.urlopen(req, timeout=60) as r, open(path, 'ab' if have else 'wb') as f:  # nosec B310
			if have and (r.status != 206 or not (r.headers.get('Content-Range') or '').startswith(f'bytes {have}-')):
				f.truncate(0)  # the server sent the whole file (or another part): start again
				if r.status == 206:
					raise RuntimeError(f'{SOURCE} sent another part of the file: run download again')
			while True:
				chunk = r.read(CHUNK)
				if not chunk:
					break
				f.write(chunk)
				if progress:
					progress(f'{f.tell() / SIZE:.0%} of {FILE}')
	check(path)
	return path


def manifest(uri, asset=ASSET):
	"""The manifest of the ingestion of the GeoTIFF at the URI of Cloud Storage (gs://...) into the image ASSET."""
	return {'name': asset,
	        'tilesets': [{'id': 'bdticm', 'sources': [{'uris': [uri]}]}],
	        'bands': [{'id': BAND, 'tileset_id': 'bdticm', 'tileset_band_index': 0,
	                   'missing_data': {'values': [NODATA]}, 'pyramiding_policy': 'MEAN'}],
	        'properties': metadata()}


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


def upload(path, project, bucket, asset=ASSET, credentials=None, progress=print, pause=30):
	"""Make the public image ASSET of PROJECT from the GeoTIFF of ISRIC at PATH (checked first): staged in the
	BUCKET of Cloud Storage, ingested into Earth Engine with its metadata, made public, and removed from the bucket once
	the ingestion ended (completed or failed). If ASSET is there, only its metadata and its access are set; if its
	ingestion is running (an upload that stopped), it is waited for. CREDENTIALS: those of an owner of the project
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

	if exists(asset):
		tables.set_metadata(ee, asset, metadata())
		return None
	session = AuthorizedSession(credentials or ee.data.get_persistent_credentials())
	name = f'{STAGE}/{FILE}'
	running = [t['id'] for t in ee.data.getTaskList()
	           if t.get('task_type') == 'INGEST_IMAGE' and t.get('state') in ('READY', 'RUNNING')
	           and asset.rsplit('/', 1)[1] in (t.get('description') or '')]
	if running:
		task = running[0]
	else:
		check(path)
		parent = asset.rsplit('/', 1)[0]
		if not exists(parent):
			ee.data.createAsset({'type': 'FOLDER'}, parent)
		_stage(session, path, bucket, name, progress)
		task = ee.data.startIngestion(ee.data.newTaskId()[0], manifest(f'gs://{bucket}/{name}', asset))['id']
	state = _wait(ee, task, asset, progress, pause)  # the object is kept until the ingestion ends
	_request(session, 'DELETE', f'https://storage.googleapis.com/storage/v1/b/{urllib.parse.quote(bucket, safe="")}/o/'
	                            f'{urllib.parse.quote(name, safe="")}')
	if state['state'] != 'COMPLETED':
		raise RuntimeError(f"ingestion of {asset}: {state['state']} {state.get('error_message', '')}")
	tables.set_metadata(ee, asset, metadata())
	return state


def main(argv=None):
	import argparse
	p = argparse.ArgumentParser(prog='python -m monitoreo.bedrock', description=__doc__.split('\n\n')[0])
	sub = p.add_subparsers(dest='cmd', required=True)
	s = sub.add_parser('download', help=f'the GeoTIFF of ISRIC ({SIZE / 1e9:.1f} GB) to a folder, checked')
	s.add_argument('folder')
	s = sub.add_parser('upload', help='the public image of Earth Engine, from the GeoTIFF')
	s.add_argument('path')
	s.add_argument('--project', required=True)
	s.add_argument('--bucket', required=True, help='a bucket of Cloud Storage where the file is staged')
	s.add_argument('--asset', default=ASSET)
	s.add_argument('--account', help='the Google account of gcloud that uploads it (default: that of earthengine)')
	a = p.parse_args(argv)
	if a.cmd == 'download':
		print(download(a.folder))
	else:
		import ee

		from . import municipalities
		creds = municipalities.credentials(a.account) if a.account else None
		ee.Initialize(creds or 'persistent', project=a.project)
		print(upload(a.path, a.project, a.bucket, a.asset, credentials=creds))


if __name__ == '__main__':
	main()
