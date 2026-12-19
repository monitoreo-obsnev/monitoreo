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
	assert c0 == round((180 - 9.6) * 480) and cols == round(13.0 * 480)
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
