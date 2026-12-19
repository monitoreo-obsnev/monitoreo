"""The depth to bedrock of SoilGrids (monitoreo.bedrock): its citation and licence in the asset and in the results of
the tools (assets.cite), the manifest of its ingestion and the check of the clipped file, without Earth Engine."""

import numpy as np

import pytest

from monitoreo import assets, bedrock


def test_the_tools_cite_it_with_its_licence():
	refs, credits, methods = assets.cite(bedrock.ASSET)
	assert [r['doi'] for _, r in refs] == ['10.1002/2016MS000686', '10.1371/journal.pone.0169748']
	assert refs[0][1]['citation'].startswith('Shangguan, W., Hengl, T., Mendes de Jesus, J., Yuan, H., & Dai, Y. (2017)')
	assert credits == [bedrock.CREDIT] and 'ODbL 1.0' in credits[0] and bedrock.SOURCE in credits[0]
	assert methods == []


def test_the_asset_carries_its_licence_and_citation():
	m = bedrock.metadata()
	assert m['license'] == 'ODbL-1.0' and m['license_url'] == 'https://opendatacommons.org/licenses/odbl/1-0/'
	assert m['license_notice'].startswith('Open Data Commons Open Database License (ODbL).')
	assert 'Share-Alike' in m['license_notice'] and 'Keep open' in m['license_notice']
	assert m['doi'] == 'https://doi.org/10.1002/2016MS000686' and m['unit'] == 'cm'
	assert bedrock.SOURCE in m['description'] and bedrock.SHA256 in m['description']
	assert 'offered under the ODbL 1.0' in m['description'] and 'of Spain' in m['title']
	assert m['modifications'].startswith('modified by MonitorEO: clipped to three rectangles (west, south, east, north, '
	                                     'degrees): peninsula (-9.6, 35.9, 3.4, 43.9); balearics (1.1, 38.6, 4.4, 40.1); '
	                                     'canaries (-18.2, 27.6, -13.3, 29.5), none of the values changed')
	assert m['boxes'] == 'peninsula: -9.6,35.9,3.4,43.9; balearics: 1.1,38.6,4.4,40.1; canaries: -18.2,27.6,-13.3,29.5'
	assert bedrock.ASSET.endswith('_es')
	assert all(isinstance(v, str) for v in m.values())  # properties of an asset: texts


def test_the_manifest_of_the_ingestion():
	man = bedrock.manifest(['gs://b/x/a.tif', 'gs://b/x/b.tif'])
	assert man['name'] == bedrock.ASSET
	assert man['tilesets'] == [{'id': 'bdticm', 'sources': [{'uris': ['gs://b/x/a.tif']}, {'uris': ['gs://b/x/b.tif']}]}]
	band, = man['bands']
	assert band['id'] == 'BDTICM' and band['missing_data'] == {'values': [-32768]}
	assert band['pyramiding_policy'] == 'MEAN'
	assert man['properties'] == bedrock.metadata()


def test_the_window_of_the_peninsula():
	assert bedrock.box_of('/d/' + bedrock.clip_name('canaries')) == bedrock.BOXES['canaries']
	assert bedrock.box_of('/d/other.tif') is None
	c0, r0, cols, rows = bedrock.window(bedrock.BOXES['peninsula'])
	west, east = bedrock.ORIGIN[0] + c0 * bedrock.PIXEL, bedrock.ORIGIN[0] + (c0 + cols) * bedrock.PIXEL
	assert west <= -9.6 < west + bedrock.PIXEL and east - bedrock.PIXEL < 3.4 <= east  # the pixels that cover it
	assert bedrock.ORIGIN[1] - r0 * bedrock.PIXEL >= 43.9 > bedrock.ORIGIN[1] - (r0 + 1) * bedrock.PIXEL
	assert bedrock.ORIGIN[1] - (r0 + rows) * bedrock.PIXEL <= 35.9 < bedrock.ORIGIN[1] - (r0 + rows - 1) * bedrock.PIXEL
	with pytest.raises(ValueError, match='west < east'):
		bedrock.window((3.4, 35.9, -9.6, 43.9))


def test_a_file_that_is_not_the_clip_is_refused(tmp_path):
	gdal = pytest.importorskip('osgeo.gdal')
	from osgeo import osr
	bbox = (-3.5, 37.0, -3.0, 37.5)
	c0, r0, cols, rows = bedrock.window(bbox)
	srs = osr.SpatialReference()
	srs.ImportFromEPSG(4326)

	def write(path, dtype=gdal.GDT_Int32, nodata=-32768, shift=0.0):
		ds = gdal.GetDriverByName('GTiff').Create(str(path), cols, rows, 1, dtype)
		ds.SetGeoTransform((bedrock.ORIGIN[0] + c0 * bedrock.PIXEL + shift, bedrock.PIXEL, 0,
		                    bedrock.ORIGIN[1] - r0 * bedrock.PIXEL, 0, -bedrock.PIXEL))
		ds.SetProjection(srs.ExportToWkt())
		ds.GetRasterBand(1).SetNoDataValue(nodata)
		ds.GetRasterBand(1).WriteArray(np.zeros((rows, cols), 'int32'))
		ds = None
		return str(path)

	bedrock.check(write(tmp_path / 'ok.tif'), bbox)
	with pytest.raises(ValueError, match='not on the grid'):
		bedrock.check(write(tmp_path / 'shift.tif', shift=0.001), bbox)
	with pytest.raises(ValueError, match='band Int16'):
		bedrock.check(write(tmp_path / 'int16.tif', gdal.GDT_Int16), bbox)
	with pytest.raises(ValueError, match='pixels, not'):
		bedrock.check(write(tmp_path / 'ok2.tif'), bedrock.BOXES['peninsula'])
	(tmp_path / 'x.tif').write_bytes(b'not a geotiff')
	with pytest.raises(ValueError, match='not a GeoTIFF'):
		bedrock.check(str(tmp_path / 'x.tif'), bbox)


def test_the_command_line(capsys):
	with pytest.raises(SystemExit):
		bedrock.main(['--help'])
	assert 'clip' in capsys.readouterr().out


class FakeResponse:
	def __init__(self, status, headers=None, body=None):
		self.status_code, self.headers, self._body = status, headers or {}, body or {}

	def json(self):
		return self._body

	def raise_for_status(self):
		if self.status_code >= 400:
			raise RuntimeError(f'HTTP {self.status_code}')


class FakeStorage:
	"""A resumable upload of Cloud Storage that answers 503 once, loses the network once and keeps what it got."""

	def __init__(self):
		self.got, self.calls, self.failed = bytearray(), [], set()

	def request(self, method, url, timeout=None, allow_redirects=True, headers=None, data=None):
		assert timeout and allow_redirects is False
		self.calls.append(method)
		if method == 'POST':
			return FakeResponse(200, {'Location': 'https://upload/session'})
		rng = headers['Content-Range']
		if rng.startswith('bytes */'):  # where is it
			return FakeResponse(308, {'Range': f'bytes=0-{len(self.got) - 1}'} if self.got else {})
		if 'net' not in self.failed and self.got:
			self.failed.add('net')
			raise ConnectionError('the network')
		if '503' not in self.failed:
			self.failed.add('503')
			return FakeResponse(503)
		start, rest = rng[len('bytes '):].split('-')
		end, total = (int(x) for x in rest.split('/'))
		assert int(start) == len(self.got)
		self.got += data
		if len(self.got) == total:
			return FakeResponse(200, body={'size': str(total)})
		return FakeResponse(308, {'Range': f'bytes=0-{len(self.got) - 1}'})


def test_the_file_is_staged_in_parts_through_errors(tmp_path, monkeypatch):
	monkeypatch.setattr(bedrock, 'CHUNK', 256 * 1024)
	p = tmp_path / bedrock.FILE
	data = bytes(range(256)) * 4000  # 1 MB: 4 parts, the last one short
	p.write_bytes(data)
	storage = FakeStorage()
	bedrock._stage(storage, str(p), 'b', 'monitoreo-ingest/x.tif', progress=None, wait=0)
	assert bytes(storage.got) == data and not (tmp_path / (bedrock.FILE + '.upload')).exists()
	assert storage.failed == {'503', 'net'}


def test_a_stopped_upload_goes_on(tmp_path, monkeypatch):
	monkeypatch.setattr(bedrock, 'CHUNK', 256 * 1024)
	p = tmp_path / bedrock.FILE
	data = b'x' * (600 * 1024)
	p.write_bytes(data)
	storage = FakeStorage()
	storage.failed = {'503', 'net'}
	storage.got += data[:256 * 1024]  # what the upload that stopped had sent
	(tmp_path / (bedrock.FILE + '.upload')).write_text('https://upload/session', encoding='utf-8')
	bedrock._stage(storage, str(p), 'b', 'n', progress=None, wait=0)
	assert bytes(storage.got) == data and 'POST' not in storage.calls


def test_the_ingestion_is_waited_for_by_its_task(monkeypatch):
	states = iter([ConnectionError('the network'), 'READY', 'RUNNING', 'COMPLETED'])

	class Data:
		@staticmethod
		def getTaskStatus(task):
			assert task == 'OPERATION_ID'  # that of startIngestion, not the request
			s = next(states)
			if isinstance(s, Exception):
				raise s
			return [{'state': s}]

	class EE:
		data = Data

	assert bedrock._wait(EE, 'OPERATION_ID', bedrock.ASSET, None, 0)['state'] == 'COMPLETED'

	class Lost:
		@staticmethod
		def getTaskStatus(task):
			return [{'state': 'UNKNOWN'}]

	EE.data = Lost
	with pytest.raises(RuntimeError, match='does not know its task'):
		bedrock._wait(EE, 'X', bedrock.ASSET, None, 0)


def test_the_window_stays_within_the_file():
	east = bedrock.ORIGIN[0] + bedrock.SHAPE[0] * bedrock.PIXEL
	c0, r0, cols, rows = bedrock.window((179.0, 50.0, east, 60.0))
	assert c0 + cols == bedrock.SHAPE[0]  # not a column past the raster
	with pytest.raises(ValueError, match='within the file'):
		bedrock.window((179.0, 50.0, 180.0, 60.0))
	with pytest.raises(ValueError, match='within the file'):
		bedrock.window((0.0, -60.0, 1.0, -50.0))  # south of 56 S: not in the file


class FakeEE:
	"""Earth Engine for upload: ASSETS that exist, what was done."""

	def __init__(self, assets=(), states=('COMPLETED',), tasks=()):
		self.assets, self.done, states = set(assets), [], iter(states)
		ee = self

		class EEException(Exception):
			pass

		class Data:
			@staticmethod
			def getAsset(p):
				if p not in ee.assets:
					raise EEException(p)
				return {}

			@staticmethod
			def getTaskList():
				return list(tasks)

			@staticmethod
			def createAsset(spec, p):
				ee.done.append(('folder', p))

			@staticmethod
			def newTaskId():
				return ['T']

			@staticmethod
			def startIngestion(task, manifest):
				ee.done.append(('ingest', manifest))
				return {'id': 'OP'}

			@staticmethod
			def getTaskStatus(task):
				s = next(states)
				if isinstance(s, Exception):
					raise s
				return [{'state': s}]

			@staticmethod
			def updateAsset(*a):
				ee.done.append(('properties', a[0]))

			@staticmethod
			def setAssetAcl(asset, acl):
				ee.done.append(('public', asset))

		self.EEException, self.data = EEException, Data


def _fake_upload(monkeypatch, tmp_path, fake, deleted, status=204):
	import sys
	import types

	class Session:
		def __init__(self, creds):
			pass

	monkeypatch.setitem(sys.modules, 'ee', fake)
	auth = types.ModuleType('google.auth.transport.requests')
	auth.AuthorizedSession = Session
	monkeypatch.setitem(sys.modules, 'google.auth.transport.requests', auth)
	monkeypatch.setattr(bedrock, 'check', lambda p, b: None)
	monkeypatch.setattr(bedrock, '_stage', lambda s, p, b, n, progress: deleted.append(('staged', n)))
	monkeypatch.setattr(bedrock, '_request', lambda s, m, url, **k: deleted.append(('delete', url))
	                    or types.SimpleNamespace(status_code=status))
	path = tmp_path / bedrock.clip_name('canaries')
	path.write_bytes(b'x')
	return str(path)


def test_an_image_of_another_area_is_left_private(tmp_path, monkeypatch):
	fake, log, said = FakeEE(), [], []
	path = _fake_upload(monkeypatch, tmp_path, fake, log)
	other = 'projects/mine/assets/dtb_morocco'
	assert bedrock.upload([path], 'mine', 'bkt', other, credentials=object(), progress=said.append,
	                      pause=0)['state'] == 'COMPLETED'
	ingest = next(d[1] for d in fake.done if d[0] == 'ingest')
	assert 'properties' not in ingest and not any(d[0] in ('public', 'properties') for d in fake.done)
	assert [k for k, _ in log] == ['staged', 'delete'] and 'dtb_morocco' in log[0][1]  # staged under its own name


def test_the_staged_objects_are_removed_after_a_lost_wait(tmp_path, monkeypatch):
	fake, log, said = FakeEE(states=[ConnectionError('lost')] * 21), [], []  # more than _wait tries again
	path = _fake_upload(monkeypatch, tmp_path, fake, log)
	with pytest.raises(ConnectionError):
		bedrock.upload([path], 'p', 'bkt', credentials=object(), progress=said.append, pause=0)
	assert [k for k, _ in log] == ['staged'] and 'run upload again' in said[-1]
	# run again once the image is there: the objects go, and the image of Spain gets its metadata and goes public
	fake.assets.add(bedrock.ASSET)
	log.clear()
	assert bedrock.upload([path], 'p', 'bkt', credentials=object(), progress=said.append, pause=0) is None
	assert [k for k, _ in log] == ['delete'] and ('public', bedrock.ASSET) in fake.done


def test_an_object_that_cannot_be_removed_is_said(tmp_path, monkeypatch):
	fake, log, said = FakeEE(), [], []
	path = _fake_upload(monkeypatch, tmp_path, fake, log, status=403)
	bedrock.upload([path], 'p', 'bkt', credentials=object(), progress=said.append, pause=0)
	assert any('remove them yourself' in s and '403' in s for s in said)


def test_a_running_ingestion_of_another_name_is_not_this_one(tmp_path, monkeypatch):
	task = {'task_type': 'INGEST_IMAGE', 'state': 'RUNNING', 'id': 'OTHER',
	        'description': f'Ingest image: "{bedrock.ASSET}_v2"'}
	fake, log = FakeEE(tasks=[task]), []
	path = _fake_upload(monkeypatch, tmp_path, fake, log)
	bedrock.upload([path], 'p', 'bkt', credentials=object(), progress=None, pause=0)
	assert any(d[0] == 'ingest' for d in fake.done)  # a new ingestion, not that of _v2
